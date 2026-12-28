# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Gerbang owner: perintah milik owner yang dijalankan Dalang pada kejadian tertentu. Arti exit code sama dengan
hook agent team Claude Code: 0 = lolos, 2 = ditolak dan stderr menjadi umpan balik untuk agent, selain itu =
error gerbang (bawaan: tidak memblokir; `"on_error": "block"` membuatnya memblokir).

policy.json -> "gates": {"task_created" | "task_completed" | "wayang_idle": {"cmd": "...", "timeout": 60}}
Gerbang hanya menambah syarat. Gerbang bawaan Dalang (acceptance, cek diff, scope) tetap jalan lebih dulu."""
from __future__ import annotations

import json
import subprocess

from . import policy as pol_mod, store

NAMES = ("task_created", "task_completed", "wayang_idle")


def run(con, name: str, payload: dict) -> dict:
    g = (pol_mod.load_policy().get("gates") or {}).get(name)
    if not isinstance(g, dict) or not str(g.get("cmd") or "").strip():
        return {"ok": True, "ran": False}
    try:
        p = subprocess.run(["bash", "-lc", g["cmd"]], input=json.dumps(payload, default=str), capture_output=True,
                           text=True, timeout=int(g.get("timeout") or 60), cwd=payload.get("worktree") or None)
        code, fb = p.returncode, (p.stderr or p.stdout or "").strip()[-800:]
    except subprocess.TimeoutExpired:
        code, fb = 124, f"gerbang {name} timeout"
    except Exception as e:
        code, fb = 127, repr(e)
    blocked = code == 2 or (code != 0 and str(g.get("on_error") or "allow") == "block")
    store.add_event(con, "info", "gate", name, "logged", detail={"code": code, "blocked": blocked, "feedback": fb[:300],
                                                               "task": payload.get("task")})
    return {"ok": not blocked, "ran": True, "code": code, "feedback": fb}
