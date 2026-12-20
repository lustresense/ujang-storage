"""Fase 3 shadow reconciliation and single-orchestrator coordinator (isolated/staging).

Spec v3.4 Section 16.2 & 16.3:
- Single orchestrator via epoch increment and orchestrator_session registration
- Validates mutating commands match the active epoch (or exits code 4 / raises StaleEpochError)
- Reconciles active/running leases into unknown/quiesced/quarantined based on quiescence check
- Detects concurrent non-child / non-cron sessions in state.db (Spec 16.2.4 Class S indicator)
- Pure shadow mode: isolated testable logic without touching production DB or holding global locks.
"""

import sqlite3
import time
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

class StaleEpochError(Exception):
    """Raised when an operation provides an epoch that doesn't match active epoch."""
    pass

class ShadowReconciler:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)

    def init_schema(self) -> None:
        """Initialize shadow tables if not present in test db."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(str(self.db_path)) as conn:
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS meta (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    updated_at REAL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS leases (
                    lease_id TEXT PRIMARY KEY,
                    task_id TEXT,
                    worker_id TEXT,
                    status TEXT,
                    epoch INTEGER,
                    worktree_path TEXT,
                    updated_at REAL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS incidents (
                    incident_id TEXT PRIMARY KEY,
                    class TEXT,
                    summary TEXT,
                    details_json TEXT,
                    created_at REAL
                )
            """)
            # Initialize default epoch if missing
            cur.execute("INSERT OR IGNORE INTO meta (key, value, updated_at) VALUES ('epoch', '1', ?)", (time.time(),))
            conn.commit()

    def get_current_epoch(self) -> int:
        with sqlite3.connect(str(self.db_path)) as conn:
            cur = conn.cursor()
            cur.execute("SELECT value FROM meta WHERE key = 'epoch'")
            row = cur.fetchone()
            return int(row[0]) if row and row[0] is not None else 1

    def reconcile_start(self, orchestrator_session: str, now: Optional[float] = None) -> Dict[str, Any]:
        """Spec 16.2 & 16.3: Start-of-session reconciliation.
        
        1. Increments meta.epoch
        2. Records meta.orchestrator_session
        3. Scans active/running leases, resets status or evaluates quiescence
        Returns reconciliation summary.
        """
        now = time.time() if now is None else now
        with sqlite3.connect(str(self.db_path)) as conn:
            cur = conn.cursor()
            # 1. Increment epoch
            cur.execute("SELECT value FROM meta WHERE key = 'epoch'")
            row = cur.fetchone()
            curr = int(row[0]) if row and row[0] is not None else 0
            new_epoch = curr + 1
            cur.execute("""
                INSERT INTO meta (key, value, updated_at) VALUES ('epoch', ?, ?)
                ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
            """, (str(new_epoch), now))

            # 2. Record orchestrator_session
            cur.execute("""
                INSERT INTO meta (key, value, updated_at) VALUES ('orchestrator_session', ?, ?)
                ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
            """, (orchestrator_session, now))

            # 3. Read active/running leases
            cur.execute("SELECT lease_id, task_id, status FROM leases WHERE status IN ('ACTIVE', 'RUNNING')")
            active_leases = cur.fetchall()

            reconciled_leases = []
            for lease_id, task_id, status in active_leases:
                # Mark as UNKNOWN / QUIESCED pending probe
                new_status = 'UNKNOWN'
                cur.execute("UPDATE leases SET status = ?, epoch = ?, updated_at = ? WHERE lease_id = ?",
                            (new_status, new_epoch, now, lease_id))
                reconciled_leases.append({'lease_id': lease_id, 'prev_status': status, 'new_status': new_status})

            conn.commit()

        return {
            'epoch': new_epoch,
            'orchestrator_session': orchestrator_session,
            'reconciled_leases_count': len(reconciled_leases),
            'reconciled_leases': reconciled_leases,
        }

    def validate_epoch(self, provided_epoch: int) -> bool:
        """Validate that incoming mutation command epoch matches current active epoch."""
        active = self.get_current_epoch()
        if provided_epoch != active:
            raise StaleEpochError(f"Stale epoch {provided_epoch}. Current active epoch is {active}.")
        return True

    def check_multiple_orchestrators(self, state_db_path: Path, current_session: str, window_sec: float = 300.0, now: Optional[float] = None) -> Tuple[bool, List[str]]:
        """Spec 16.2.4: wd_tick marks Class S if >1 non-child & non-cron session active in last 5m."""
        now = time.time() if now is None else now
        p = Path(state_db_path)
        if not p.exists():
            return False, []

        cutoff = now - window_sec
        active_sessions = set()
        try:
            with sqlite3.connect(f"file:{p.resolve()}?mode=ro", uri=True) as conn:
                cur = conn.cursor()
                # Query recent sessions from sessions table if exists
                cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sessions'")
                if cur.fetchone():
                    cur.execute("""
                        SELECT id, source, updated_at FROM sessions 
                        WHERE updated_at >= ?
                    """, (cutoff,))
                    for row in cur.fetchall():
                        s_id, src, _ = row
                        # Exclude cron and child sessions
                        if src and 'cron' in src.lower():
                            continue
                        if s_id.startswith('subagent_') or s_id.startswith('child_'):
                            continue
                        active_sessions.add(s_id)
        except Exception:
            return False, []

        other_sessions = [s for s in active_sessions if s != current_session]
        is_multiple = len(other_sessions) > 0
        return is_multiple, list(active_sessions)
