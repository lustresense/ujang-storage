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
    "delegation_integrity": {"mode": "enforce", "promotable": False,
                             "desc": "brief bertoken lease harus utuh/sealed sebelum worker diturunkan"},
    "classification_soft": {"mode": "shadow", "promotable": True,
                            "desc": "aksi berisiko konteks: saat enforce perlu persetujuan owner sekali pakai"},
    "classification_hard": {"mode": "enforce", "promotable": False,
                            "desc": "pola jelas pencurian credential atau data exfiltration"},
    "hard_limits": {"mode": "enforce", "promotable": False,
                    "desc": "force push, reset --hard, rewrite history, pkill/killall, baca secret, restart jaringan/WSL"},
    "revoked_lease": {"mode": "enforce", "promotable": False,
                      "desc": "worker dengan lease dicabut/selesai tidak boleh memanggil tool lagi (zombie)"},
    "hold_dispatch": {"mode": "enforce", "promotable": False,
                      "desc": "saat HOLD_FOR_PO, tidak ada wayang atau cron baru"},
    "lease_deps": {"mode": "enforce", "promotable": False,
                   "desc": "worker untuk lease dengan --after tidak boleh di-dispatch sebelum lease itu RELEASED"},
    "second_orch": {"mode": "shadow", "promotable": True,
                    "desc": "hanya satu sesi orchestrator yang boleh menurunkan wayang"},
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
    # ---- 0.0.14
    "foreign_scope": {"mode": "enforce", "promotable": False,
                      "desc": "wayang menulis di wilayah lease aktif milik wayang lain"},
    "test_tamper": {"mode": "enforce", "promotable": False,
                    "desc": "wayang mengubah berkas yang dipakai perintah acceptance task-nya (di luar scope)"},
    "ngawur_freeze": {"mode": "enforce", "promotable": False,
                      "desc": "wayang yang sudah 3x diarahkan dan tetap melanggar: semua tulis diblokir"},
    "plan_pending": {"mode": "enforce", "promotable": False,
                     "desc": "task dengan persetujuan rencana: tulis diblokir sampai rencana disetujui"},
    "heavy_cmd": {"mode": "enforce", "promotable": False,
                  "desc": "wayang menjalankan build / dev server / docker build sendiri (yang build hanya dalang)"},
    "push_protected_branch": {"mode": "shadow", "promotable": True,
                              "desc": "git push ke branch terlindung (main/master/prod); bisa diizinkan owner sekali pakai"},
}

# Tingkat keputusan (dipakai untuk izin sekali pakai dari owner):
# hard = tidak bisa diizinkan dari chat; soft = owner bisa memberi izin sekali pakai untuk aksi persis itu.
SOFT_RULES = {"push_protected_branch"}          # + pola hard_limits yang bukan rahasia/perlindungan diri (lihat rules)

DEFAULT_POLICY: dict[str, Any] = {
    "version": 2,
    "delegation": {
        "full_fidelity": True, "max_brief_chars": 16000,
        "unknown_spawn": "shadow", "enforce_tagged_brief": True,
        "token_saver_exclusions": ["caveman"],
    },
    "supervision": {
        "steer_first": True, "max_quality_steers": 3,
        "auto_stop_quality_errors": False,
    },
    "classification": {"enabled": True, "soft_mode": "shadow"},
    "rules": {k: {"mode": v["mode"]} for k, v in DEFAULT_RULES.items()},
    "thresholds": {
        "loop_window": 12,          # jumlah panggilan terakhir per worker yang diperiksa
        "loop_repeat": 6,           # panggilan identik dalam window = loop
        "error_streak": 5,          # error beruntun pada tool yang sama = insiden
        "stall_seconds": 900,       # worker aktif tanpa aktivitas tool = macet
        "max_runtime_seconds": 5400,
        "orch_fresh_seconds": 1800, # orchestrator dianggap masih hidup selama ini sejak aktivitas terakhir
        "hook_budget_ms": 250,      # batas waktu internal evaluasi pre_tool_call
        "wander_reads": 15,         # baca berturut-turut di luar scope tanpa menyentuh scope = melantur
        "stall_write_calls": 20,    # tool call tanpa satu pun tulis di scope (task git) = tidak maju
        "anchor_every": 8,          # jangkar tugas disisipkan tiap N tool call wayang
        "strike_freeze": 3,         # pelanggaran ke-N pada satu wayang = tulis dibekukan
        "msg_per_minute": 10,       # batas pesan per pengirim
    },
    "drift": {                      # anti-ngawur untuk model lemah
        "enabled": True,
        "auto_steer": True,         # plugin mengarahkan wayang sendiri, tanpa menunggu dalang
        "budget_calls": 40,         # anggaran bawaan per task (0 = tanpa batas)
        "budget_minutes": 20,
    },
    "mandate": {
        "require_lead_review": True,
        "auto_verify": True,        # wayang berhenti -> Dalang menjalankan bukti sendiri; lulus = DONE
    },
    "task": {
        "max_scope_globs": 2,       # task dipaksa kecil; lewati dengan --force-big
        "max_scope_files": 10,
    },
    "build": {                      # hanya dalang yang build; wayang lapor bila butuh build
        "heavy_patterns": [
            r"\b(npm|pnpm|yarn|bun)\s+(run\s+)?(build|dev|start|preview|serve|watch)\b",
            r"\b(npx\s+|bunx\s+)?(next|vite|nuxt|astro|remix|svelte-kit|ng|vue-cli-service|react-scripts|webpack|"
            r"webpack-dev-server|parcel|turbo|nx)\s+(build|dev|start|serve|preview|run\s+build)\b",
            r"\bwebpack(\s|$)", r"\bnodemon\b", r"\bnext-server\b",
            r"\bcargo\s+(build|run|install)\b", r"\bgo\s+(build|install)\b",
            r"\b(docker|podman)\s+(build|compose\s+(up|build)|buildx)\b", r"\bdocker-compose\s+(up|build)\b",
            r"\b(gradle|gradlew|\./gradlew)\s+\S*(build|assemble\w*|bootRun)\b", r"\bmvn\s+[^\n;|&]*\b(package|install|spring-boot:run)\b",
            r"\bflutter\s+(build|run)\b", r"\bexpo\s+(start|export|build)\b",
        ],
        "dev_server_hint": "",      # mis. "Dev server sudah jalan di port 5555 (HMR): cukup simpan berkas."
    },
    "board": {                      # papan pendalangan di chat: disematkan selama ada pekerjaan
        "enabled": True,
        "pin": True,
        "edit_min_seconds": 10,
        "api_base": "",             # kosong = bawaan platform (khusus tes)
    },
    "gates": {},                    # {"task_created"|"task_completed"|"wayang_idle": {"cmd": "...", "timeout": 60, "on_error": "allow|block"}}
    "environment": {
        "trusted_repo": "", "trusted_remotes": ["origin", "upstream"],
        "internal_domains": [], "prod_targets": ["prod-*", "*-production"],
        "pii_locations": [],
        "protected_branches": ["main", "master", "prod-*", "*-production", "release/*"],
        "pii_credential_paths": ["**/.env", "**/.env.*", "**/id_rsa*", "**/id_ed25519*", "**/secrets/**"],
    },
    "promotion": {
        "enabled": False,           # 0.0.14: naik ke enforce hanya atas keputusan owner
        "min_hours": 72,
        "min_calls": 50,
        "max_false_positive": 0,
    },
    "wake": {
        "inject_enabled": True,     # bangunkan orchestrator lewat injeksi pesan harness bila ada insiden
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
        # target kirim pesan untuk dead-man (di luar harness); bawaan diisi adapter.
        "po_target": "",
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


def migrate_policy() -> list:
    """policy.json v1 -> v2 (sekali): promosi otomatis dimatikan; pilihan mode aturan milik owner tidak diubah."""
    raw = _read_json(paths.policy_path())
    if not raw or "__error__" in raw or int(raw.get("version") or 1) >= 2:
        return []
    notes = []
    pr = raw.setdefault("promotion", {})
    if pr.get("enabled", True):
        pr["enabled"] = False
        notes.append("promotion.enabled: true -> false (naik ke enforce sekarang keputusan owner)")
    raw["version"] = 2
    save_policy(_deep_merge(DEFAULT_POLICY, raw))
    return notes or ["policy v2"]


def save_policy(pol: dict) -> None:
    pol = {k: v for k, v in pol.items() if not k.startswith("__")}
    p = paths.policy_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(pol, indent=2, sort_keys=True), encoding="utf-8")
    tmp.replace(p)


def load_config() -> dict:
    raw = _read_json(paths.config_path())
    try:
        from . import adapter as _ad
        base = _deep_merge(DEFAULT_CONFIG, _ad.get().default_config())
    except Exception:
        base = DEFAULT_CONFIG
    return _deep_merge(base, {k: v for k, v in raw.items() if k != "__error__"})


def save_config(cfg: dict) -> None:
    p = paths.config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=2, sort_keys=True), encoding="utf-8")
    tmp.replace(p)


def rule_mode(pol: dict, rule: str) -> str:
    return (pol.get("rules", {}).get(rule) or {}).get("mode", DEFAULT_RULES.get(rule, {}).get("mode", "shadow"))
