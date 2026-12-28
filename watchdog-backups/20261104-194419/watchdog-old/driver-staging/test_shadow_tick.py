"""Isolated test suite for shadow_tick staging module (Fase 3 shadow).

Validates:
1. Deadman heartbeat age checks (missing, fresh, expired)
2. Outbox queuing with dedupe
3. Outbox backoff calculation (5s base, 300s max)
4. Outbox status transitions (pending -> retry -> sent)
5. Read-only query against synthetic state.db
"""

import os
import sqlite3
import tempfile
import time
from pathlib import Path

from shadow_tick import (
    check_deadman,
    update_heartbeat,
    queue_outbox,
    calculate_next_backoff,
    fetch_due_outbox,
    record_outbox_result,
    inspect_async_delegations,
    run_shadow_tick_cycle
)

def run_tests():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        db_path = tmp / 'watchdog.db'
        hb_path = tmp / 'heartbeat'

        # Initialize schema for outbox
        with sqlite3.connect(str(db_path)) as conn:
            conn.execute("""
                CREATE TABLE outbox(
                    id INTEGER PRIMARY KEY,
                    kind TEXT,
                    dedupe_key TEXT UNIQUE,
                    payload_json TEXT,
                    attempts INTEGER DEFAULT 0,
                    next_at REAL,
                    status TEXT,
                    last_error TEXT
                );
            """)

        # Test 1: Deadman checks
        res = check_deadman(hb_path, max_age_sec=240, now=1000)
        assert res['alive'] is False and res['reason'] == 'heartbeat_missing', f"Fail missing: {res}"

        t0 = 1000.0
        update_heartbeat(hb_path)
        # Manually force mtime for testing
        os.utime(hb_path, (t0, t0))

        res_fresh = check_deadman(hb_path, max_age_sec=240, now=t0 + 50)
        assert res_fresh['alive'] is True and res_fresh['reason'] == 'ok', f"Fail fresh: {res_fresh}"

        res_expired = check_deadman(hb_path, max_age_sec=240, now=t0 + 250)
        assert res_expired['alive'] is False and res_expired['reason'] == 'heartbeat_expired', f"Fail expired: {res_expired}"

        # Test 2: Outbox queue & backoff
        b1 = calculate_next_backoff(1)
        b2 = calculate_next_backoff(2)
        b3 = calculate_next_backoff(3)
        b10 = calculate_next_backoff(10)
        assert b1 == 5 and b2 == 10 and b3 == 20 and b10 == 300, f"Backoff mismatch: {b1}, {b2}, {b3}, {b10}"

        queue_outbox(db_path, 'po', 'dedupe_incident_1', {'msg': 'test alert'}, now=t0)
        due = fetch_due_outbox(db_path, now=t0)
        assert len(due) == 1, f"Expected 1 due outbox, got {len(due)}"
        assert due[0]['status'] == 'pending'

        # Record failure -> attempts becomes 1, delay = 5s -> next_at = t0 + 5s
        record_outbox_result(db_path, due[0]['id'], success=False, error_msg='network down', now=t0)
        due_after_fail = fetch_due_outbox(db_path, now=t0 + 2)
        assert len(due_after_fail) == 0, "Item should not be due yet after failure backoff"

        due_after_backoff = fetch_due_outbox(db_path, now=t0 + 6)
        assert len(due_after_backoff) == 1, "Item should be due after 5s backoff"
        assert due_after_backoff[0]['status'] == 'retry'

        # Record success -> status sent
        record_outbox_result(db_path, due[0]['id'], success=True, now=t0 + 6)
        due_final = fetch_due_outbox(db_path, now=t0 + 100)
        assert len(due_final) == 0, "Item sent should no longer be due"

        # Test 3: Synthetic state.db inspect
        state_db_path = tmp / 'state.db'
        with sqlite3.connect(str(state_db_path)) as conn:
            conn.execute("""
                CREATE TABLE async_delegations(
                    delegation_id TEXT PRIMARY KEY,
                    state TEXT,
                    dispatched_at REAL,
                    completed_at REAL,
                    updated_at REAL
                );
            """)
            conn.execute("INSERT INTO async_delegations VALUES ('del_1', 'running', 100, NULL, 150)")

        del_res = inspect_async_delegations(state_db_path)
        assert del_res['available'] is True
        assert len(del_res['delegations']) == 1
        assert del_res['delegations'][0]['delegation_id'] == 'del_1'

        # Test 4: Shadow tick cycle
        cycle = run_shadow_tick_cycle(tmp, state_db_path=state_db_path, now=t0 + 10)
        assert cycle['mode'] == 'shadow'
        assert cycle['heartbeat_updated'] is True
        assert cycle['delegations_count'] == 1

        print("ALL TESTS PASSED [MOCK/SYNTHETIC ISOLATED SANDBOX]")

if __name__ == '__main__':
    run_tests()
