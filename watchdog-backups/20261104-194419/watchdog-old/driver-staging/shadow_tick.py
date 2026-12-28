"""Fase 3 shadow tick, outbox runner, and deadman monitor (staging/isolated).

Pure shadow implementation:
- Reads ~/.hermes/state.db (async_delegations) read-only
- Evaluates leases and probes in watchdog.db (or isolated DB)
- Evaluates heartbeat age for deadman monitor
- Schedules / processes outbox entries with exponential backoff (5s to 300s)
- Does NOT enforce, does NOT modify production configs, does NOT activate cron/systemd.
"""

import json
import os
import sqlite3
import time
from pathlib import Path

def get_wd_home():
    return Path(os.environ.get('WD_HOME', str(Path.home() / '.hermes/watchdog')))

def check_deadman(heartbeat_path, max_age_sec=240, now=None):
    """Check if watchdog tick heartbeat is stale."""
    now = time.time() if now is None else now
    p = Path(heartbeat_path)
    if not p.exists():
        return {
            'alive': False,
            'age_sec': None,
            'reason': 'heartbeat_missing',
            'action_needed': True
        }
    mtime = p.stat().st_mtime
    age = now - mtime
    if age < 0:
        return {'alive': False, 'age_sec': age, 'reason': 'heartbeat_in_future', 'action_needed': True}
    if age > max_age_sec:
        return {
            'alive': False,
            'age_sec': age,
            'reason': 'heartbeat_expired',
            'action_needed': True
        }
    return {
        'alive': True,
        'age_sec': age,
        'reason': 'ok',
        'action_needed': False
    }

def update_heartbeat(heartbeat_path):
    """Touch or write current timestamp to heartbeat file."""
    p = Path(heartbeat_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    now = time.time()
    with open(p, 'w') as f:
        f.write(f"{now}\n")
    return now

def queue_outbox(db_path, kind, dedupe_key, payload, now=None):
    """Insert or update outbox queue in shadow mode."""
    now = time.time() if now is None else now
    payload_str = json.dumps(payload) if isinstance(payload, (dict, list)) else str(payload)
    with sqlite3.connect(str(db_path), timeout=0.5) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO outbox(kind, dedupe_key, payload_json, attempts, next_at, status)
            VALUES (?, ?, ?, 0, ?, 'pending')
            ON CONFLICT(dedupe_key) DO NOTHING
            """,
            (kind, dedupe_key, payload_str, now)
        )
        conn.commit()
        return cur.lastrowid

def calculate_next_backoff(attempts, base_sec=5, max_sec=300):
    """Exponential backoff starting at base_sec: 5s, 10s, 20s, 40s... capped at max_sec."""
    if attempts <= 1:
        return base_sec
    delay = base_sec * (2 ** (attempts - 1))
    return min(delay, max_sec)

def fetch_due_outbox(db_path, now=None, limit=10):
    """Fetch due pending/failed outbox rows ready for processing."""
    now = time.time() if now is None else now
    with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=0.5) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        rows = cur.execute(
            """
            SELECT id, kind, dedupe_key, payload_json, attempts, next_at, status
            FROM outbox
            WHERE status IN ('pending', 'retry') AND next_at <= ?
            ORDER BY next_at ASC
            LIMIT ?
            """,
            (now, limit)
        ).fetchall()
        return [dict(r) for r in rows]

def record_outbox_result(db_path, outbox_id, success, error_msg=None, now=None):
    """Record outbox attempt result with backoff update."""
    now = time.time() if now is None else now
    with sqlite3.connect(str(db_path), timeout=0.5) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        row = cur.execute("SELECT attempts FROM outbox WHERE id = ?", (outbox_id,)).fetchone()
        if not row:
            return False
        attempts = row['attempts'] + 1
        if success:
            cur.execute(
                "UPDATE outbox SET status = 'sent', attempts = ?, last_error = NULL WHERE id = ?",
                (attempts, outbox_id)
            )
        else:
            delay = calculate_next_backoff(attempts)
            next_at = now + delay
            cur.execute(
                "UPDATE outbox SET status = 'retry', attempts = ?, next_at = ?, last_error = ? WHERE id = ?",
                (attempts, next_at, str(error_msg or 'unknown error'), outbox_id)
            )
        conn.commit()
        return True

def inspect_async_delegations(state_db_path):
    """Read-only scan of Hermes native state.db async_delegations table."""
    p = Path(state_db_path)
    if not p.exists():
        return {'available': False, 'delegations': [], 'error': 'state.db not found'}
    try:
        with sqlite3.connect(f"file:{p}?mode=ro", uri=True, timeout=0.5) as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            rows = cur.execute(
                """
                SELECT delegation_id, state, dispatched_at, completed_at, updated_at
                FROM async_delegations
                ORDER BY updated_at DESC
                LIMIT 50
                """
            ).fetchall()
            return {'available': True, 'delegations': [dict(r) for r in rows], 'error': None}
    except Exception as e:
        return {'available': False, 'delegations': [], 'error': str(e)}

def run_shadow_tick_cycle(wd_home, state_db_path=None, now=None):
    """Run single shadow tick cycle: update heartbeat, check outbox due, health status."""
    now = time.time() if now is None else now
    wd_home = Path(wd_home)
    heartbeat_path = wd_home / 'heartbeat'
    db_path = wd_home / 'watchdog.db'

    # 1. Update heartbeat
    ts = update_heartbeat(heartbeat_path)

    # 2. Check delegations read-only if state_db_path provided
    delegations_info = {'available': False, 'delegations': []}
    if state_db_path:
        delegations_info = inspect_async_delegations(state_db_path)

    # 3. Check due outbox
    due_items = []
    if db_path.exists():
        try:
            due_items = fetch_due_outbox(db_path, now=now)
        except Exception:
            due_items = []

    return {
        'timestamp': ts,
        'heartbeat_updated': True,
        'delegations_count': len(delegations_info.get('delegations', [])),
        'due_outbox_count': len(due_items),
        'mode': 'shadow'
    }
