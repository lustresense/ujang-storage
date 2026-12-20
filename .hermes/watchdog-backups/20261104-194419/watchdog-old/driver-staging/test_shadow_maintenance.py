"""Isolated test suite for shadow_maintenance staging module (Fase 3 shadow).

Validates:
1. Circuit breaker evaluation (under threshold vs tripped)
2. Retention purge planner (dry run count)
3. Retention purge execution in isolated sandbox DB
"""

import sqlite3
import tempfile
import time
from pathlib import Path

from shadow_maintenance import (
    evaluate_circuit_breaker,
    plan_retention_purge,
    execute_retention_purge
)

def run_tests():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        db_path = tmp / 'watchdog.db'

        # Initialize schema for incidents, events, probes, journal
        with sqlite3.connect(str(db_path)) as conn:
            conn.executescript("""
                CREATE TABLE incidents(
                    incident_key TEXT PRIMARY KEY,
                    lease_id TEXT,
                    class TEXT,
                    rule TEXT,
                    state TEXT,
                    last_seen REAL
                );
                CREATE TABLE events(
                    id INTEGER PRIMARY KEY,
                    ts REAL,
                    kind TEXT
                );
                CREATE TABLE probes(
                    id INTEGER PRIMARY KEY,
                    ts REAL,
                    ok INTEGER
                );
                CREATE TABLE journal(
                    id INTEGER PRIMARY KEY,
                    ts REAL,
                    key TEXT
                );
            """)

        t0 = 1_000_000.0

        # --- Test 1: Circuit Breaker ---
        # Empty DB -> not tripped
        res1 = evaluate_circuit_breaker(db_path, tier3_threshold=3, window_minutes=30, now=t0)
        assert res1['tripped'] is False, f"Expected not tripped: {res1}"
        assert res1['tripped_count'] == 0

        # Insert 2 escalated incidents inside window (30 min = 1800s)
        with sqlite3.connect(str(db_path)) as conn:
            conn.execute("INSERT INTO incidents VALUES ('k1', 'l1', 'A', 'loop', 'ESCALATED', ?)", (t0 - 300,))
            conn.execute("INSERT INTO incidents VALUES ('k2', 'l2', 'S', 'ssh_down', 'OPEN', ?)", (t0 - 600,))
        
        res2 = evaluate_circuit_breaker(db_path, tier3_threshold=3, window_minutes=30, now=t0)
        assert res2['tripped'] is False, f"Expected 2 < 3: {res2}"
        assert res2['tripped_count'] == 2

        # Insert 3rd escalated incident inside window
        with sqlite3.connect(str(db_path)) as conn:
            conn.execute("INSERT INTO incidents VALUES ('k3', 'l3', 'A', 'hang', 'ESCALATED', ?)", (t0 - 100,))
        
        res3 = evaluate_circuit_breaker(db_path, tier3_threshold=3, window_minutes=30, now=t0)
        assert res3['tripped'] is True, f"Expected tripped: {res3}"
        assert res3['tripped_count'] == 3
        assert res3['recommended_action'] == 'PAUSE_DISPATCH'

        # Incident outside window (e.g. 2000s ago)
        res_future = evaluate_circuit_breaker(db_path, tier3_threshold=3, window_minutes=30, now=t0 + 2500)
        assert res_future['tripped'] is False, f"Expected aged out of window: {res_future}"

        # --- Test 2: Retention Planning & Execution ---
        # Insert records of various ages
        day = 86400.0
        with sqlite3.connect(str(db_path)) as conn:
            # events: default cutoff 14 days
            conn.execute("INSERT INTO events VALUES (1, ?, 'tool')", (t0 - (15 * day),)) # old
            conn.execute("INSERT INTO events VALUES (2, ?, 'tool')", (t0 - (5 * day),))  # fresh

            # probes: default cutoff 3 days
            conn.execute("INSERT INTO probes VALUES (1, ?, 1)", (t0 - (4 * day),)) # old
            conn.execute("INSERT INTO probes VALUES (2, ?, 1)", (t0 - (1 * day),)) # fresh

            # journal: default cutoff 90 days
            conn.execute("INSERT INTO journal VALUES (1, ?, 'j1')", (t0 - (100 * day),)) # old
            conn.execute("INSERT INTO journal VALUES (2, ?, 'j2')", (t0 - (10 * day),))  # fresh

            # incidents: default cutoff 90 days
            conn.execute("INSERT INTO incidents VALUES ('k_old', 'l0', 'A', 'loop', 'RESOLVED', ?)", (t0 - (95 * day),)) # old

        # Plan purge (dry run)
        plan = plan_retention_purge(db_path, now=t0)
        assert plan['events']['count'] == 1, f"Expected 1 old event, got {plan['events']}"
        assert plan['probes']['count'] == 1, f"Expected 1 old probe, got {plan['probes']}"
        assert plan['journal']['count'] == 1, f"Expected 1 old journal, got {plan['journal']}"
        assert plan['incidents']['count'] == 1, f"Expected 1 old incident, got {plan['incidents']}"

        # Execute purge
        purged = execute_retention_purge(db_path, now=t0)
        assert purged['events'] == 1
        assert purged['probes'] == 1
        assert purged['journal'] == 1
        assert purged['incidents'] == 1

        # Verify remaining count in DB
        with sqlite3.connect(str(db_path)) as conn:
            rem_events = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            rem_probes = conn.execute("SELECT COUNT(*) FROM probes").fetchone()[0]
            rem_journal = conn.execute("SELECT COUNT(*) FROM journal").fetchone()[0]
            rem_incidents = conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]
            assert rem_events == 1
            assert rem_probes == 1
            assert rem_journal == 1
            assert rem_incidents == 3  # k1, k2, k3 remain

        print("ALL TESTS PASSED [MOCK/SYNTHETIC ISOLATED SANDBOX]")

if __name__ == '__main__':
    run_tests()
