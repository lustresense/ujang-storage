"""Fase 3 shadow probe parser and probe evaluator for watchdog leases (staging/isolated).

Spec Sections:
- 5.4: CREATE TABLE probes(
         id INTEGER PRIMARY KEY, ts REAL NOT NULL, lease_id TEXT NOT NULL, ok INTEGER NOT NULL, err TEXT,
         procs INTEGER, cpu_ticks INTEGER, newest_mtime REAL, diff_hash TEXT, index_lock INTEGER, progress_hash TEXT);
- 7.5: Healthy = active process in worktree AND (cpu_ticks increasing OR newest_mtime advancing) AND within duration budget.
- 7.5: Watchdog hang = active process, cpu_ticks zero delta, newest_mtime zero delta over consecutive_ticks (3).
- 7.5: Dependency failure (SSH down, probe ok=0) is Class S, NOT worker stall.
- 7.5: Startup grace period (startup_grace_sec) does not convict hang immediately.

Pure isolated shadow logic:
- Parse raw probe JSON/output from probe probe collector into structured metrics.
- Record probe entry into isolated/shadow SQLite DB probes table.
- Evaluate probe series against healthy vs hang vs dependency failure rules.
- Does NOT run SSH, does NOT touch production DB or files.
"""

import json
import sqlite3
import time
from typing import Any, Dict, List, Optional, Tuple

def parse_probe_output(raw_str: str) -> Dict[str, Any]:
    """Parse raw probe output (JSON format expected from probe.sh).

    Handles corrupted or partial output safely by marking ok=0 and err string.
    """
    if not raw_str or not raw_str.strip():
        return {
            "ok": 0,
            "err": "empty_output",
            "procs": 0,
            "cpu_ticks": 0,
            "newest_mtime": 0.0,
            "diff_hash": "",
            "index_lock": 0,
            "progress_hash": "",
        }
    try:
        data = json.loads(raw_str.strip())
        return {
            "ok": 1 if data.get("ok", 1) else 0,
            "err": str(data.get("err", "")),
            "procs": int(data.get("procs", 0)),
            "cpu_ticks": int(data.get("cpu_ticks", 0)),
            "newest_mtime": float(data.get("newest_mtime", 0.0)),
            "diff_hash": str(data.get("diff_hash", "")),
            "index_lock": 1 if data.get("index_lock") else 0,
            "progress_hash": str(data.get("progress_hash", "")),
        }
    except Exception as e:
        return {
            "ok": 0,
            "err": f"json_decode_error: {e}",
            "procs": 0,
            "cpu_ticks": 0,
            "newest_mtime": 0.0,
            "diff_hash": "",
            "index_lock": 0,
            "progress_hash": "",
        }

def record_probe_shadow(
    db_path: str,
    lease_id: str,
    probe_data: Dict[str, Any],
    ts: Optional[float] = None,
) -> int:
    """Record a probe reading into the probes table (Section 5.4 schema)."""
    now = time.time() if ts is None else ts
    with sqlite3.connect(db_path, timeout=1.0) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO probes (ts, lease_id, ok, err, procs, cpu_ticks, newest_mtime, diff_hash, index_lock, progress_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                now,
                lease_id,
                probe_data.get("ok", 0),
                probe_data.get("err", ""),
                probe_data.get("procs", 0),
                probe_data.get("cpu_ticks", 0),
                probe_data.get("newest_mtime", 0.0),
                probe_data.get("diff_hash", ""),
                probe_data.get("index_lock", 0),
                probe_data.get("progress_hash", ""),
            ),
        )
        conn.commit()
        return cur.lastrowid

def get_recent_probes(
    db_path: str,
    lease_id: str,
    limit: int = 5,
) -> List[Dict[str, Any]]:
    """Retrieve the most recent probe readings for a given lease."""
    with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=1.0) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        rows = cur.execute(
            """
            SELECT id, ts, lease_id, ok, err, procs, cpu_ticks, newest_mtime, diff_hash, index_lock, progress_hash
            FROM probes
            WHERE lease_id = ?
            ORDER BY ts DESC
            LIMIT ?
            """,
            (lease_id, limit),
        ).fetchall()
        # Return chronological order (oldest to newest)
        return [dict(r) for r in reversed(rows)]

def evaluate_probe_health(
    probes: List[Dict[str, Any]],
    lease_created_at: float,
    now: Optional[float] = None,
    startup_grace_sec: float = 60.0,
    consecutive_ticks: int = 3,
) -> Dict[str, Any]:
    """Evaluate probe history for a lease according to Spec 7.5.

    Rules:
    - If latest probe has ok=0: Class S dependency failure (SSH/host unreachable). NOT a worker stall.
    - If age since lease creation < startup_grace_sec: GRACE_STARTUP (not convicted as hang).
    - If procs == 0: IDLE_OR_FINISHED (no active process holding lease worktree).
    - If procs > 0:
        - Check delta of cpu_ticks and newest_mtime across consecutive probes.
        - If cpu_ticks increased OR newest_mtime advanced: HEALTHY.
        - If both cpu_ticks and newest_mtime are flat over >= consecutive_ticks: CLASS_A_HANG.
    """
    now = time.time() if now is None else now

    if not probes:
        return {
            "status": "NO_PROBES",
            "verdict": "UNKNOWN",
            "reason": "no probe history recorded",
            "consecutive_hangs": 0,
        }

    latest = probes[-1]

    # 1. Dependency check (Spec 7.5, 8)
    if latest.get("ok", 0) == 0:
        return {
            "status": "DEPENDENCY_FAILURE",
            "verdict": "CLASS_S",
            "reason": f"probe failed: {latest.get('err', 'unknown_probe_error')}",
            "consecutive_hangs": 0,
        }

    # 2. Startup grace period (Spec 7.5)
    lease_age = now - lease_created_at
    if lease_age < startup_grace_sec:
        return {
            "status": "GRACE_STARTUP",
            "verdict": "HEALTHY",
            "reason": f"within startup grace period ({lease_age:.1f}s < {startup_grace_sec}s)",
            "consecutive_hangs": 0,
        }

    procs = latest.get("procs", 0)
    if procs == 0:
        return {
            "status": "QUIET_OR_IDLE",
            "verdict": "IDLE",
            "reason": "zero active processes in worktree",
            "consecutive_hangs": 0,
        }

    # 3. Process is active: evaluate progress delta across consecutive probes
    if len(probes) < 2:
        return {
            "status": "INSUFFICIENT_HISTORY",
            "verdict": "HEALTHY",
            "reason": "only 1 probe reading available",
            "consecutive_hangs": 0,
        }

    # Count consecutive flat ticks from the latest backward
    flat_ticks = 0
    for i in range(len(probes) - 1, 0, -1):
        curr = probes[i]
        prev = probes[i - 1]

        # If previous probe failed, break delta chain
        if prev.get("ok", 0) == 0 or curr.get("ok", 0) == 0:
            break

        cpu_delta = curr.get("cpu_ticks", 0) - prev.get("cpu_ticks", 0)
        mtime_delta = curr.get("newest_mtime", 0.0) - prev.get("newest_mtime", 0.0)

        # Flat condition: no cpu growth and no file mtime advancement
        if cpu_delta <= 0 and mtime_delta <= 0.0:
            flat_ticks += 1
        else:
            break

    if flat_ticks >= (consecutive_ticks - 1):
        return {
            "status": "PROCESS_HANG",
            "verdict": "CLASS_A_HANG",
            "reason": f"active process with flat cpu_ticks and mtime for {flat_ticks + 1} consecutive probes",
            "consecutive_hangs": flat_ticks + 1,
        }

    return {
        "status": "ACTIVE_HEALTHY",
        "verdict": "HEALTHY",
        "reason": "active process with advancing cpu_ticks or mtime",
        "consecutive_hangs": 0,
    }
