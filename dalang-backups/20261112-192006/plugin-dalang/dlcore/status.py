# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Kontrak status: laporan wayang BUKAN bukti kerja. Status dihitung dari kejadian runtime dan bukti mesin,
bukan dari kalimat wayang.

PLANNED belum diturunkan · RUNNING ada aktivitas tool terbaru · BLOCKED wayang melaporkan hambatan ·
STALE lama tanpa aktivitas (tidak diklaim masih bekerja) · STOPPED wayang berhenti tanpa laporan ·
RETURNED wayang berhenti dengan laporan (belum dibuktikan) · ERROR bukti dijalankan dan gagal ·
VERIFIED bukti mesin lulus · ACCEPTED owner sudah menerima (melepas HOLD review mandat)."""
from __future__ import annotations

import json
import time
from typing import Optional

from . import policy as pol_mod, scope, store

EMOJI = {"PLANNED": "📋", "RUNNING": "▶️", "BLOCKED": "🛑", "STOPPED": "⏹️", "RETURNED": "📤", "VERIFIED": "✅",
         "ACCEPTED": "✅🔒", "STALE": "⏳", "ERROR": "❌", "QUARANTINED": "🚧", "CANCELLED": "🚫"}


def _iso(ts) -> Optional[str]:
    try:
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(float(ts))) if ts else None
    except Exception:
        return None


def _child(con, tid: str) -> Optional[dict]:
    r = con.execute("SELECT * FROM children WHERE lease_id=? ORDER BY started_at DESC LIMIT 1", (tid,)).fetchone()
    return dict(r) if r else None


def task_state(con, t: dict, now: Optional[float] = None, stall: Optional[float] = None) -> str:
    now = now or time.time()
    if stall is None:
        stall = float(pol_mod.load_policy()["thresholds"].get("stall_seconds", 900))
    st = t["status"]
    if st == "DONE":
        m = scope.mandate_by_id(con, t.get("mandate_id", "")) or {}
        return "ACCEPTED" if m.get("accepted_at") else "VERIFIED"
    if st in ("CANCELLED", "QUARANTINED"):
        return st
    if st == "RUNNING":
        if t.get("blocker"):
            return "BLOCKED"
        c = _child(con, t["id"])
        if c and now - float(c.get("last_activity") or 0) > stall:
            return "STALE"
        return "RUNNING"
    if st == "RESULT":
        if t.get("verify_state") == "failed":
            return "ERROR"
        c = _child(con, t["id"])
        return "RETURNED" if c and (c.get("summary") or "").strip() else "STOPPED"
    return "PLANNED"


def worker_status(tid: str) -> dict:
    """Status satu task dalam skema dalang.worker_status.v1 (bisa dibaca mesin)."""
    con = store.shared_conn()
    from . import tasks as _t
    _t.refresh(con)
    r = con.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
    if not r:
        return {"ok": False, "error": f"task {tid} tidak ada"}
    t = dict(r)
    c = _child(con, tid) or {}
    state = task_state(con, t)
    ev = store.rows(con, "SELECT ts,kind,ok,exit_code,output_tail,detail FROM evidence WHERE lease_id=? ORDER BY id DESC "
                         "LIMIT 4", (tid,))
    ver = next((e for e in ev if e["kind"] == "verify"), None)
    ic = next((e for e in ev if e["kind"] == "integrate_check"), None)
    lease = con.execute("SELECT acceptance, scope_json, worktree, repo, gen FROM leases WHERE id=?", (tid,)).fetchone()
    m = scope.mandate_by_id(con, t.get("mandate_id", "")) or {}
    met, pending = [], []
    (met if ver and ver["ok"] else pending).append("acceptance_pass")
    try:
        no_git = json.loads(t.get("note") or "{}").get("no_git")
    except Exception:
        no_git = False
    if not no_git:
        (met if ic and ic["ok"] else pending).append("diff_matches_scope")
    (met if m.get("accepted_at") else pending).append("owner_review")
    alive = bool(c) and c.get("stopped_at") is None
    return {
        "ok": True, "schema": "dalang.worker_status.v1", "task_id": tid, "worker_id": c.get("subagent_id", ""),
        "wayang": f"Wayang {t['nomor']}" + (f" ({t['peran']})" if t.get("peran") else ""),
        "state": state, "timestamp": _iso(t.get("updated_at")),
        "activity_evidence": {
            "type": ("tool_call" if c.get("tool_calls") else "subagent_start") if c else "none",
            "last_seen": _iso(c.get("last_activity")), "alive": alive,
            "details": (f"tool={c.get('last_tool') or '-'} calls={c.get('tool_calls', 0)}" if c else "activity_unknown"),
        },
        "artifact": {"scope": json.loads(lease["scope_json"] or "[]") if lease else [],
                     "worktree": (lease["worktree"] or lease["repo"]) if lease else ""},
        "verification": ({"command": lease["acceptance"] if lease else "", "exit_code": ver["exit_code"],
                          "stdout_tail": (ver["output_tail"] or "")[-400:], "passed": bool(ver["ok"]),
                          "at": _iso(ver["ts"])} if ver else None),
        "acceptance": {"criteria_met": met, "criteria_pending": pending,
                       "accepted_by": m.get("accepted_by"), "accepted_at": _iso(m.get("accepted_at"))},
        "blocker": t.get("blocker") or None,
        "strikes": c.get("strikes", 0), "frozen": bool(c.get("frozen")),
        "notes": (c.get("summary") or "")[:400],
    }


def panel(con, mandate_id) -> list:
    """Satu baris per task/wayang untuk owner: label status dari bukti, bukan dari laporan."""
    from . import tasks as _t
    now = time.time()
    stall = float(pol_mod.load_policy()["thresholds"].get("stall_seconds", 900))
    out = []
    for x in _t.plan(con, mandate_id):
        r = dict(con.execute("SELECT * FROM tasks WHERE id=?", (x["id"],)).fetchone())
        st = task_state(con, r, now, stall)
        c = _child(con, x["id"]) or {}
        bits = [f"{EMOJI.get(st, '')} [{st}] {x['id']} Wayang {x['nomor']}" + (f" ({x['peran']})" if x.get("peran") else "")]
        if st in ("RUNNING", "STALE", "BLOCKED") and c:
            bits.append(f"{int((now - float(c['started_at'])) // 60)}m · {c.get('tool_calls', 0)} call · "
                        f"{c.get('last_tool') or '-'} · terakhir {int(now - float(c['last_activity']))}s lalu")
            if c.get("strikes"):
                bits.append(f"pelanggaran {c['strikes']}" + (" · DIBEKUKAN" if c.get("frozen") else ""))
        if st == "BLOCKED":
            bits.append("hambatan: " + str(r.get("blocker"))[:80])
        if st in ("STOPPED", "RETURNED"):
            bits.append("belum dibuktikan")
        if st == "ERROR":
            bits.append("bukti gagal")
        if x["after"] and st == "PLANNED" and x["status"] == "WAITING":
            bits.append("⛓ setelah " + ", ".join(x["after"]))
        n = con.execute("SELECT COUNT(*) FROM messages WHERE ke=? AND delivered_at IS NULL", (x["id"],)).fetchone()[0]
        if n:
            bits.append(f"{n} pesan belum sampai")
        out.append(" · ".join(bits) + f" — {x['title'][:50]}")
    return out
