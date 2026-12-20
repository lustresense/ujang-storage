# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Tick dalang: dijalankan penjadwal harness (tanpa agent) tiap menit.

Stdout = pesan untuk PO (dikirim cron apa adanya). Kosong = diam.
Tugas: heartbeat, deteksi worker macet/terlalu lama/yatim, promosi/rollback aturan, retensi.
Tidak pernah memanggil LLM, tidak pernah mengubah state harness.
"""
from __future__ import annotations

import os
import sqlite3
import time
from typing import Optional

from . import commands, paths, policy as pol_mod, scope, store


def _pid_alive(pid: Optional[int]) -> bool:
    if not pid:
        return True
    try:
        os.kill(int(pid), 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except Exception:
        return True


def _harness_delegations() -> list[dict]:
    p = paths.state_db_path()
    if not p.exists():
        return []
    try:
        con = sqlite3.connect(f"file:{p}?mode=ro", uri=True, timeout=2)
        con.row_factory = sqlite3.Row
        cols = {r[1] for r in con.execute("PRAGMA table_info(async_delegations)")}
        if not cols:
            return []
        want = [c for c in ("delegation_id", "state", "dispatched_at", "updated_at", "completed_at", "owner_pid",
                            "origin_session_id", "parent_session_id") if c in cols]
        rows = [dict(r) for r in con.execute(
            f"SELECT {', '.join(want)} FROM async_delegations WHERE completed_at IS NULL "
            "AND dispatched_at > ?", (time.time() - 3 * 86400,))]
        con.close()
        return rows
    except Exception:
        return []


def _auto_arm() -> str:
    """Selama install menunggu restart gateway: begitu gateway yang menjalankan tick ini memuat plugin,
    arm + lapor ke PO sekali. Bila 30 menit belum, ingatkan PO sekali untuk /restart."""
    con = store.shared_conn()
    aw = store.meta_get(con, "await_arm")
    if not aw:
        return ""
    loaded, _, _ = commands.gateway_loaded(con, commands.arm_since(con))
    if loaded:
        msg, ok = commands.postcheck()
        if ok:
            return msg
        if aw.get("fail_reported"):
            return ""
        aw["fail_reported"] = True
        store.meta_set(con, "await_arm", aw)
        return msg
    if not aw.get("reminded") and time.time() - float(aw.get("since") or 0) > 1800:
        aw["reminded"] = True
        store.meta_set(con, "await_arm", aw)
        return commands.postcheck()[0]
    return ""


def run() -> str:
    try:
        armed_msg = _auto_arm()
    except Exception as e:  # tick tidak boleh mati karena cek ini
        armed_msg = ""
        store.heartbeat(store.shared_conn(), "auto_arm_error", repr(e)[:200])
    if paths.disabled_flag().exists():
        con = store.shared_conn()
        store.heartbeat(con, "tick", "disabled")
        return armed_msg
    con = store.shared_conn()
    commands.seed_rules(con)
    pol = pol_mod.load_policy()
    th = pol["thresholds"]
    now = time.time()
    store.heartbeat(con, "tick")
    hold = bool(scope.hold_all(con))

    # 1. worker macet / terlalu lama
    for c in store.rows(con, "SELECT * FROM children WHERE stopped_at IS NULL"):
        idle = now - float(c["last_activity"])
        age = now - float(c["started_at"])
        sid = c["subagent_id"]
        if age > 2 * 86400:  # sisa lama dari restart; tutup
            con.execute("UPDATE children SET stopped_at=?, status='stale' WHERE subagent_id=?", (now, sid))
            continue
        if idle > float(th["stall_seconds"]):
            store.open_incident(con, f"stall:{sid}", "A", "stall", sid,
                                f"Wayang {sid} tanpa aktivitas tool {int(idle // 60)} menit (lease {c['lease_id'] or '-'}). "
                                f"Tool terakhir: {c['last_tool'] or '-'}.", c.get("conv") or "")
            try:
                from .engine import Engine
                Engine(None)._suggest_steer(sid, "stall", f"tanpa aktivitas {int(idle // 60)} menit",
                                            conv=c.get("conv") or "")
            except Exception:
                pass
        if age > float(th["max_runtime_seconds"]):
            store.open_incident(con, f"long:{sid}", "A", "long_runtime", sid,
                                f"Wayang {sid} sudah jalan {int(age // 60)} menit (batas {int(th['max_runtime_seconds'] // 60)}).",
                                c.get("conv") or "")

    # 2. delegasi harness yang pemiliknya mati (yatim)
    for d in _harness_delegations():
        if str(d.get("state", "")).lower() in ("running", "pending", "dispatched", "queued") and \
                not _pid_alive(d.get("owner_pid")):
            did = d.get("delegation_id", "?")
            store.open_incident(con, f"orphan:{did}", "S", "orphan_delegation", str(did),
                                f"Delegasi {did} berstatus {d.get('state')} tapi proses pemilik (pid {d.get('owner_pid')}) mati.")

    # 2b. bukti untuk wayang yang sudah berhenti (jaring pengaman bila thread wake tidak jalan)
    try:
        if (pol.get("mandate") or {}).get("auto_verify", True):
            from . import tasks as _t
            for r in _t.auto_verify(con, limit=2):
                m = scope.mandate_of_task(con, r.get("task", "")) or {}
                if m.get("status") == "active":
                    store.meta_set(con, "wake_pending:" + m["id"],
                                   {"ts": now, "reason": "bukti_lulus" if r.get("ok") else "bukti_gagal",
                                    "task": r.get("task"), "reasons": (r.get("reasons") or [])[:3],
                                    "ready": r.get("ready_now") or []})
    except Exception as e:
        store.heartbeat(con, "auto_verify_error", repr(e)[:200])

    # 3. promosi / rollback aturan (sekali per jam)
    last_pr = float(store.meta_get(con, "last_promotion_check", 0) or 0)
    changes = []
    if now - last_pr > 3600:
        for r in commands.promotion_check(apply=True):
            if r["action"]:
                changes.append(f"{r['rule']}: {r['action']} ({r['calls']} call, {r['hours']} jam, fp {r['fp']})")
        store.meta_set(con, "last_promotion_check", now)

    # 4. retensi (sekali sehari)
    last_ret = float(store.meta_get(con, "last_retention", 0) or 0)
    if now - last_ret > 86400:
        cut = now - 86400 * int(pol.get("retention_days", 14))
        con.execute("DELETE FROM events WHERE ts < ? AND fp=0", (cut,))
        con.execute("DELETE FROM incidents WHERE status!='open' AND updated_at < ?", (cut,))
        con.execute("DELETE FROM children WHERE stopped_at IS NOT NULL AND stopped_at < ?", (cut,))
        store.meta_set(con, "last_retention", now)

    # 5. pesan untuk PO: insiden kelas S selalu; A/B hanya bila orchestrator belum menindak dalam 30 menit
    #    (atau saat HOLD, karena orchestrator sedang tidak bekerja).
    out = []
    for r in store.rows(con, "SELECT * FROM incidents WHERE status='open' AND told_owner IS NULL ORDER BY ts"):
        urgent = r["klass"] == "S"
        stale = now - float(r["ts"]) > 1800
        if urgent or stale or hold:
            out.append(f"#{r['id']} [{r['klass']}] {r['kind']}: {r['detail'][:180]}")
            con.execute("UPDATE incidents SET told_owner=? WHERE id=?", (now, r["id"]))
    if changes:
        out.append("Perubahan aturan: " + "; ".join(changes))
    if not out:
        return armed_msg
    head = "⚠️ Dalang"
    if hold:
        head += " (HOLD aktif)"
    lines = [head] + out[:10]
    if len(out) > 10:
        lines.append(f"... +{len(out) - 10} lagi (`/dalang incidents`)")
    return "\n\n".join(x for x in (armed_msg, "\n".join(lines)) if x)


def deadman() -> tuple[str, bool]:
    """Dipanggil dari luar harness (crontab/systemd). Return (pesan, perlu_kirim)."""
    con = store.shared_conn()
    store.heartbeat(con, "deadman")
    row = con.execute("SELECT ts FROM heartbeat WHERE name='tick'").fetchone()
    now = time.time()
    if paths.disabled_flag().exists():
        return ("", False)
    age = now - row["ts"] if row else None
    if age is not None and age < 600:
        if store.meta_get(con, "deadman_alerted"):
            store.meta_del(con, "deadman_alerted")
            return ("✅ Dalang tick jalan lagi.", True)
        return ("", False)
    last = float(store.meta_get(con, "deadman_alerted", 0) or 0)
    if now - last < 3600:
        return ("", False)
    store.meta_set(con, "deadman_alerted", now)
    msg = ("🛑 Dead-man dalang: tick tidak jalan " + (f"{int(age // 60)} menit" if age else "sama sekali")
           + ". Kemungkinan gateway/penjadwal harness mati. Cek penjadwal dan gateway.")
    return (msg, True)
