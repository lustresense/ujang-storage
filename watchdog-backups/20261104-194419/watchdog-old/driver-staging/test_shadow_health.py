"""Test suite for shadow_health.py in isolated driver-staging."""

import sqlite3
import tempfile
import time
from pathlib import Path

from shadow_health import (
    evaluate_subsystem_health,
    sync_health_table,
    generate_brief_status,
    DEFAULT_DEADMAN_MAX_AGE_SEC
)

def init_mock_db(db_path):
    with sqlite3.connect(db_path) as conn:
        conn.executescript("""
            CREATE TABLE health(name TEXT PRIMARY KEY, ok INTEGER, detail TEXT, ts REAL);
            CREATE TABLE incidents(
              incident_key TEXT PRIMARY KEY, lease_id TEXT, class TEXT NOT NULL,
              rule TEXT NOT NULL, state TEXT NOT NULL,
              first_seen REAL, last_seen REAL, count INTEGER DEFAULT 1, packet_json TEXT,
              notified_at REAL, injected_at REAL, inject_ok INTEGER, acked_at REAL
            );
            CREATE TABLE probes(
              id INTEGER PRIMARY KEY, lease_id TEXT, ts REAL, ok INTEGER,
              cpu_ticks REAL, mtime_max REAL, processes_running INTEGER,
              diff_hash TEXT, error TEXT
            );
        """)

def test_health_evaluation_healthy():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_watchdog.db"
        hb_path = Path(tmpdir) / "heartbeat"
        state_path = Path(tmpdir) / "state.db"
        init_mock_db(db_path)

        # Write fresh heartbeat
        now = 1000.0
        with open(hb_path, 'w') as f:
            f.write(f"{now}\n")
        import os
        os.utime(hb_path, (now - 10, now - 10)) # 10s old

        # Init mock state db
        with sqlite3.connect(state_path) as conn:
            conn.execute("CREATE TABLE async_delegations (id TEXT);")

        # Insert fresh healthy probe
        with sqlite3.connect(db_path) as conn:
            conn.execute("INSERT INTO probes(lease_id, ts, ok, error) VALUES ('lease-1', 990.0, 1, NULL)")

        res = evaluate_subsystem_health(
            db_path=db_path,
            heartbeat_path=hb_path,
            state_db_path=state_path,
            now=now
        )

        assert res['db']['ok'] is True
        assert res['heartbeat']['ok'] is True
        assert res['circuit_breaker']['ok'] is True
        assert res['state_db']['ok'] is True
        assert res['wsl_probe']['ok'] is True

        brief = generate_brief_status(res)
        assert "HEALTHY" in brief
        assert "db: OK" in brief

        # Sync to health table
        sync_health_table(db_path, res)
        with sqlite3.connect(db_path) as conn:
            rows = conn.execute("SELECT name, ok FROM health").fetchall()
            assert len(rows) == 5
            for name, ok in rows:
                assert ok == 1

def test_health_evaluation_degraded_circuit_breaker():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_watchdog.db"
        init_mock_db(db_path)
        now = 2000.0

        # Insert 3 escalated incidents
        with sqlite3.connect(db_path) as conn:
            for i in range(3):
                conn.execute("""
                    INSERT INTO incidents(incident_key, lease_id, class, rule, state, last_seen)
                    VALUES (?, 'lease-1', 'A', 'loop_detector', 'ESCALATED', ?)
                """, (f"inc-{i}", now - 100))

        res = evaluate_subsystem_health(db_path=db_path, now=now)
        assert res['circuit_breaker']['ok'] is False
        assert "tripped" in res['circuit_breaker']['detail']

        brief = generate_brief_status(res)
        assert "DEGRADED" in brief
        assert "circuit_breaker: FAIL" in brief

def test_health_evaluation_expired_heartbeat():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_watchdog.db"
        hb_path = Path(tmpdir) / "heartbeat"
        init_mock_db(db_path)
        now = 5000.0

        with open(hb_path, 'w') as f:
            f.write("test")
        import os
        os.utime(hb_path, (now - 300, now - 300)) # 300s old > 240s

        res = evaluate_subsystem_health(db_path=db_path, heartbeat_path=hb_path, now=now)
        assert res['heartbeat']['ok'] is False
        assert "expired" in res['heartbeat']['detail']

if __name__ == '__main__':
    test_health_evaluation_healthy()
    test_health_evaluation_degraded_circuit_breaker()
    test_health_evaluation_expired_heartbeat()
    print("ALL TESTS PASSED")
