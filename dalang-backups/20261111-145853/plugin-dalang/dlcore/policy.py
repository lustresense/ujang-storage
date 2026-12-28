# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Kebijakan dan konfigurasi dalang.

policy.json berisi mode tiap aturan dan ambang. config.json berisi hal lingkungan
(target notifikasi, runner SSH ke WSL). Keduanya JSON supaya tidak butuh PyYAML.
Berkas yang hilang atau rusak -> default (dicatat), tidak pernah crash.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from . import paths

MODES = ("off", "shadow", "enforce")

# Aturan dan mode awalnya.
# - hard_limits & revoked_lease & hold_dispatch: enforce sejak awal (batas keras PO, benar/salahnya jelas).
# - sisanya shadow dulu, naik ke enforce lewat promosi otomatis (tick) atau `dalang policy set-mode`.
DEFAULT_RULES: dict[str, dict[str, Any]] = {
    "hard_limits": {"mode": "enforce", "promotable": False,
                    "desc": "force push, reset --hard, rewrite history, pkill/killall, baca secret, restart jaringan/WSL"},
    "revoked_lease": {"mode": "enforce", "promotable": False,
                      "desc": "worker dengan lease dicabut/selesai tidak boleh memanggil tool lagi (zombie)"},
    "hold_dispatch": {"mode": "enforce", "promotable": False,
                      "desc": "saat HOLD_FOR_PO, tidak ada delegate_task atau cron baru"},
    "lease_deps": {"mode": "enforce", "promotable": False,
                   "desc": "worker untuk lease dengan --after tidak boleh di-dispatch sebelum lease itu RELEASED"},
    "second_orch": {"mode": "shadow", "promotable": True,
                    "desc": "hanya satu sesi orchestrator yang boleh delegate_task"},
    "push_block": {"mode": "shadow", "promotable": True,
                   "desc": "worker tidak boleh git push kecuali lease allow_push"},
    "scope_write": {"mode": "shadow", "promotable": True,
                    "desc": "worker hanya menulis file di dalam scope lease"},
    "protected_write": {"mode": "shadow", "promotable": True,
                        "desc": "worker tidak boleh mengubah file terlindung (tes acceptance, gate, config)"},
    "loop_block": {"mode": "shadow", "promotable": True,
                   "desc": "panggilan tool identik berulang (loop)"},
    "risky_cmd": {"mode": "shadow", "promotable": True,
                  "desc": "perintah berisiko: rm -rf di luar scope, chmod -R, curl|sh, sudo"},
    "exec_code_scan": {"mode": "shadow", "promotable": True,
                       "desc": "execute_code yang menjalankan perintah terlarang"},
    "lead_takeover": {"mode": "shadow", "promotable": True,
                      "desc": "dalang menulis sendiri di wilayah wayang yang masih bergerak (harusnya steer)"},
    "unleased_worker": {"mode": "shadow", "promotable": True,
                        "desc": "worker tanpa lease yang menulis file atau push"},
}

DEFAULT_POLICY: dict[str, Any] = {
    "version": 1,
    "rules": {k: {"mode": v["mode"]} for k, v in DEFAULT_RULES.items()},
    "thresholds": {
        "loop_window": 12,          # jumlah panggilan terakhir per worker yang diperiksa
        "loop_repeat": 6,           # panggilan identik dalam window = loop
        "error_streak": 5,          # error beruntun pada tool yang sama = insiden
        "stall_seconds": 900,       # worker aktif tanpa aktivitas tool = macet
        "max_runtime_seconds": 5400,
        "orch_fresh_seconds": 1800, # orchestrator dianggap masih hidup selama ini sejak aktivitas terakhir
        "hook_budget_ms": 250,      # batas waktu internal evaluasi pre_tool_call
    },
    "promotion": {
        "enabled": True,
        "min_hours": 72,
        "min_calls": 50,
        "max_false_positive": 0,
    },
    "wake": {
        "inject_enabled": True,     # bangunkan orchestrator lewat ctx.inject_message bila ada insiden
        "min_interval_seconds": 600,
        "idle_seconds": 120,        # hanya inject bila orchestrator idle selama ini
        "mandate_interval_seconds": 300,  # jeda minimal antar bangunan mandat
        "mandate_stuck_after": 3,         # dibangunkan N kali tanpa bukti progress -> diagnosis (incident A)
        "mandate_hold_after": 6,          # tetap tanpa bukti progress -> HOLD mandate_stuck + lapor owner
        "mandate_max_continues": 0,       # 0 = tanpa batas jumlah bangun (rem kemajuan yang berlaku)
        "turn_quiet_seconds": 15,         # trigger kejadian: tunggu giliran dalang tenang selama ini, bukan menit
        "loop_seconds": 10,               # seberapa sering wake dicek
    },
    "retention_days": 14,
}

DEFAULT_CONFIG: dict[str, Any] = {
    "notify": {
        # target `hermes send --to` untuk dead-man (di luar Hermes). Tick memakai --deliver cron.
        "po_target": "telegram",
    },
    "remote": {
        # Runner untuk perintah git/verify di repo. Kosong = lokal.
        # Contoh WSL: ["ssh","-i","~/.ssh/id_ed25519_wsl","-o","BatchMode=yes",
        #              "-o","ConnectTimeout=8","-p","2222","user@wsl-host"]
        "ssh": [],
        "timeout_seconds": 120,
    },
    "secret_patterns": [".env", "id_rsa", "id_ed25519", ".ssh/", "credentials", ".netrc", "auth.json", "secrets"],
}


def _deep_merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except Exception:
        return {"__error__": f"cannot parse {path}"}


def load_policy() -> dict:
    raw = _read_json(paths.policy_path())
    w = raw.get("wake") if isinstance(raw.get("wake"), dict) else None
    if w and w.get("mandate_max_continues") == 60:   # default lama 0.0.10-0.0.12 -> tanpa batas (0.0.13)
        w["mandate_max_continues"] = 0
    pol = _deep_merge(DEFAULT_POLICY, {k: v for k, v in raw.items() if k != "__error__"})
    for name, rule in list(pol["rules"].items()):
        if rule.get("mode") not in MODES:
            rule["mode"] = DEFAULT_RULES.get(name, {}).get("mode", "shadow")
    if "__error__" in raw:
        pol["__error__"] = raw["__error__"]
    return pol


def save_policy(pol: dict) -> None:
    pol = {k: v for k, v in pol.items() if not k.startswith("__")}
    p = paths.policy_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(pol, indent=2, sort_keys=True), encoding="utf-8")
    tmp.replace(p)


def load_config() -> dict:
    raw = _read_json(paths.config_path())
    return _deep_merge(DEFAULT_CONFIG, {k: v for k, v in raw.items() if k != "__error__"})


def save_config(cfg: dict) -> None:
    p = paths.config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=2, sort_keys=True), encoding="utf-8")
    tmp.replace(p)


def rule_mode(pol: dict, rule: str) -> str:
    return (pol.get("rules", {}).get(rule) or {}).get("mode", DEFAULT_RULES.get(rule, {}).get("mode", "shadow"))
