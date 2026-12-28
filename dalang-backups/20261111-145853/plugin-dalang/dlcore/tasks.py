# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Task mandat (0.0.13): daftar tugas yang disusun dalang, disimpan di DB supaya tahan compaction.

Satu task = satu lease (id sama). Dependency memakai `leases.after_json`. Wayang yang mengerjakan task dikenali dari
binding lease (token `[dalang-lease:ID gen:N]` di brief + hook subagent_start). Tidak ada scheduler kedua: dalang yang
menurunkan wayang lewat `delegate_task` native; modul ini hanya menghitung siapa siap, menyimpan status, dan
menegakkan bukti sebelum task dianggap selesai.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import time
from typing import Optional

from . import runner, store

TERMINAL = {"DONE", "CANCELLED"}

# perintah acceptance yang selalu lolos = bukan bukti
_TRIVIAL = re.compile(r"^\s*(true|:|exit\s+0|echo\b.*|printf\b.*|/bin/true|test\s+1\s*(-eq|=)\s*1|\[\s*1\s*(-eq|=)\s*1\s*\])"
                      r"\s*(;?\s*(true|:|exit\s+0))?\s*;?\s*$", re.I)


def trivial_acceptance(cmd: str) -> bool:
    c = (cmd or "").strip()
    if not c:
        return True
    if _TRIVIAL.match(c):
        return True
    # `cmd || true` dan `cmd; true` membuat apa pun lolos
    if re.search(r"(\|\|\s*(true|:|exit\s+0)\s*$)|(;\s*(true|:|exit\s+0)\s*$)", c):
        return True
    return False


def _con():
    return store.shared_conn()


def _mandate(con) -> dict:
    return store.meta_get(con, "mandate") or {}


def _note(row) -> dict:
    try:
        return json.loads(row["note"] or "{}")
    except Exception:
        return {}


def add(tid: str, title: str, repo: str, scope: list, worktree: str = "", acceptance: str = "",
        after: Optional[list] = None, protected: Optional[list] = None, allow_push: bool = False,
        no_git: bool = False, base_sha: str = "") -> dict:
    from . import commands
    if trivial_acceptance(acceptance):
        return {"ok": False, "error": "acceptance wajib berupa perintah yang benar-benar membuktikan hasil "
                                      "(mis. `pytest tests/x`, `test -s out/laporan.md`). `true`, `echo`, `|| true` "
                                      "tidak diterima karena selalu lolos."}
    con = _con()
    m = _mandate(con)
    r = commands.lease_create(tid, repo, scope, worktree=worktree, protected=protected, allow_push=allow_push,
                              acceptance=acceptance, goal=title, base_sha=base_sha, after=after)
    if not r.get("ok"):
        return r
    t = time.time()
    n = (con.execute("SELECT COALESCE(MAX(nomor),0) FROM tasks WHERE mandate_id=?",
                     (m.get("id", ""),)).fetchone()[0] or 0) + 1
    con.execute("INSERT INTO tasks(id,mandate_id,nomor,title,status,created_at,updated_at,note) VALUES(?,?,?,?,?,?,?,?)",
                (tid, m.get("id", "") if m.get("status") == "active" else "", n, title[:300], "WAITING", t, t,
                 json.dumps({"no_git": bool(no_git)})))
    refresh(con)
    store.add_event(con, "info", "task_add", "", "logged", detail={"task": tid, "nomor": n, "after": after or []})
    row = get(tid)
    return {"ok": True, "task": row, "brief": r.get("brief", ""),
            "next": "Turunkan wayang untuk task yang READY, SATU task per panggilan delegate_task, dengan brief di "
                    "atas di dalam goal/context (token [dalang-lease:...] wajib ikut)."}


def get(tid: str) -> Optional[dict]:
    con = _con()
    refresh(con)
    r = con.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
    if not r:
        return None
    d = dict(r)
    d["note"] = _note(r)
    return d


def refresh(con=None) -> None:
    """Hitung ulang status task yang belum selesai dari lease, dependency, dan wayang yang berjalan."""
    from . import commands
    con = con or _con()
    for r in store.rows(con, "SELECT id,status FROM tasks WHERE status NOT IN ('DONE','CANCELLED','FAILED')"):
        lease = con.execute("SELECT status FROM leases WHERE id=?", (r["id"],)).fetchone()
        running = con.execute("SELECT COUNT(*) FROM children WHERE lease_id=? AND stopped_at IS NULL",
                              (r["id"],)).fetchone()[0]
        if lease and lease["status"] == "QUARANTINED":
            new = "QUARANTINED"
        elif running:
            new = "RUNNING"
        elif r["status"] in ("RESULT",):
            new = "RESULT"
        elif commands.lease_waiting_on(r["id"]):
            new = "WAITING"
        else:
            new = "READY"
        if new != r["status"]:
            con.execute("UPDATE tasks SET status=?, updated_at=? WHERE id=?", (new, time.time(), r["id"]))


def mark_result(lease_id: str) -> Optional[dict]:
    """Wayang untuk task ini berhenti: hasilnya menunggu dicek dalang (`dalang task done`)."""
    con = _con()
    r = con.execute("SELECT * FROM tasks WHERE id=?", (lease_id,)).fetchone()
    if not r or r["status"] in TERMINAL:
        return None
    still = con.execute("SELECT COUNT(*) FROM children WHERE lease_id=? AND stopped_at IS NULL",
                        (lease_id,)).fetchone()[0]
    if still:
        return None
    con.execute("UPDATE tasks SET status='RESULT', updated_at=? WHERE id=?", (time.time(), lease_id))
    return dict(r)


def plan(con=None) -> list:
    con = con or _con()
    refresh(con)
    m = _mandate(con)
    mid = m.get("id", "")
    out = []
    q = "SELECT * FROM tasks WHERE mandate_id=? ORDER BY nomor" if mid else \
        "SELECT * FROM tasks WHERE status NOT IN ('DONE','CANCELLED') ORDER BY created_at"
    for r in store.rows(con, q, (mid,) if mid else ()):
        lease = con.execute("SELECT after_json, gen FROM leases WHERE id=?", (r["id"],)).fetchone()
        wayang = [w["subagent_id"] for w in store.rows(
            con, "SELECT subagent_id FROM children WHERE lease_id=? AND stopped_at IS NULL", (r["id"],))]
        out.append({"id": r["id"], "nomor": r["nomor"], "title": r["title"], "status": r["status"],
                    "after": json.loads(lease["after_json"] or "[]") if lease else [],
                    "gen": lease["gen"] if lease else None, "wayang": wayang})
    return out


def counts(con=None) -> dict:
    p = plan(con)
    c = {}
    for t in p:
        c[t["status"]] = c.get(t["status"], 0) + 1
    c["total"] = len(p)
    return c


def done(tid: str) -> dict:
    """Tutup task HANYA dengan bukti mesin: acceptance lulus + (bila git) diff sesuai scope, commit bertrailer."""
    from . import commands
    con = _con()
    r = get(tid)
    if not r:
        return {"ok": False, "error": f"task {tid} tidak ada"}
    if r["status"] in TERMINAL:
        return {"ok": True, "task": r, "note": "sudah selesai"}
    running = con.execute("SELECT COUNT(*) FROM children WHERE lease_id=? AND stopped_at IS NULL", (tid,)).fetchone()[0]
    if running:
        return {"ok": False, "error": f"wayang untuk {tid} masih bergerak; tunggu selesai atau stop dulu"}
    reasons = []
    v = commands.verify(tid)
    if not v.get("ok"):
        reasons.append(f"acceptance gagal (exit {v.get('exit_code')}): {str(v.get('error') or v.get('tail') or '')[-300:]}")
    ic = None
    if not r["note"].get("no_git"):
        ic = commands.integrate_check(tid)
        if not ic.get("ok"):
            reasons += ic.get("reasons") or ["integrate-check gagal"]
    if reasons:
        con.execute("UPDATE tasks SET status='RESULT', updated_at=? WHERE id=?", (time.time(), tid))
        store.open_incident(con, f"task_reject:{tid}", "B", "task_reject", tid, "; ".join(reasons)[:500])
        return {"ok": False, "task": tid, "reasons": reasons,
                "next": "Steer/turunkan ulang wayang untuk memperbaiki, lalu `dalang task done` lagi."}
    commands.lease_release(tid, "task selesai dengan bukti")
    t = time.time()
    con.execute("UPDATE tasks SET status='DONE', updated_at=?, done_at=? WHERE id=?", (t, t, tid))
    refresh(con)
    m = _mandate(con)
    if m.get("status") == "active":
        m["progress"] = int(m.get("progress", 0)) + 1
        m["last_progress"] = t
        m["continues_since_progress"] = 0
        m["last_note"] = f"task {tid} selesai (terbukti)"
        m["last_evidence_ts"] = t
        store.meta_set(con, "mandate", m)
    store.add_event(con, "info", "task_done", "", "logged", detail={"task": tid, "verify_sha": v.get("sha256")})
    ready = [x["id"] for x in plan(con) if x["status"] == "READY"]
    return {"ok": True, "task": tid, "verify_exit": v.get("exit_code"), "ready_now": ready}


def cancel(tid: str, reason: str = "") -> dict:
    from . import commands
    con = _con()
    if not get(tid):
        return {"ok": False, "error": f"task {tid} tidak ada"}
    con.execute("UPDATE tasks SET status='CANCELLED', updated_at=? WHERE id=?", (time.time(), tid))
    commands.lease_set_status(tid, "RELEASED", "task dibatalkan: " + reason)
    return {"ok": True}


def run_evidence(cmd: str, cwd: str = "") -> dict:
    """Bukti progress mandat tanpa task: perintah yang dijalankan Dalang sendiri (bukan klaim agent)."""
    if trivial_acceptance(cmd):
        return {"ok": False, "error": "bukti harus perintah yang membuktikan sesuatu, bukan `true`/`echo`."}
    res = runner.run(cmd, cwd=cwd)
    con = _con()
    con.execute("INSERT INTO evidence(ts,lease_id,gen,kind,ok,exit_code,output_sha256,output_tail,detail) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (time.time(), "_mandat", 0, "progress", int(res.ok), res.code, res.sha(), (res.out + res.err)[-1500:],
                 json.dumps({"cmd": cmd})))
    return {"ok": res.ok, "exit_code": res.code, "tail": (res.out + res.err)[-400:]}


def remote_processes(worktree: str) -> list:
    """Proses yang masih memakai worktree (lokal atau lewat SSH sesuai config remote).

    Path dicocokkan sebagai path utuh (diikuti `/`, spasi, kutip, atau akhir), bukan substring: `pgrep -f /wt`
    dulu ikut menangkap thread kernel `[napi/wt0-0]` (ketahuan saat install 0.0.13 di VM owner)."""
    wt = (worktree or "").rstrip("/")
    if not wt or wt in ("/", "~"):
        return []
    res = runner.run("ps -eo pid=,args=", timeout=30)
    rx = re.compile(r"(^|[\s='\"])" + re.escape(wt) + r"(/|[\s'\"]|$)")
    me = str(os.getpid())
    out = []
    for line in res.out.splitlines():
        s = line.strip()
        if not s:
            continue
        pid, _, args = s.partition(" ")
        args = args.strip()
        if pid == me or args.startswith("[") or "ps -eo" in args or "dalang" in args:
            continue
        if rx.search(args):
            out.append(s[:200])
    return out
