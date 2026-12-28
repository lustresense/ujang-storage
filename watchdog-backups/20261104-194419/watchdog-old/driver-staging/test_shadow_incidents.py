"""Isolated test suite for shadow_incidents module (Fase 3 shadow).

Validates:
1. Signal classification into Class A, B, S
2. Recommended state machine mapping (SUSPECT, QUARANTINED, DISPATCH_PAUSED)
3. Shadow incident recording and count deduplication in SQLite
4. Steer payload generation per spec Section 10.2
"""

import sqlite3
import tempfile
import time
from pathlib import Path

from shadow_incidents import (
    classify_signal,
    record_shadow_incident,
    build_steer_payload
)

def run_tests():
    # 1. Test Signal Classification
    c_loop = classify_signal('loop')
    assert c_loop['class'] == 'A' and c_loop['recommended_state'] == 'SUSPECT'

    c_tamper = classify_signal('acceptance_tamper')
    assert c_tamper['class'] == 'B' and c_tamper['recommended_state'] == 'QUARANTINED'

    c_ssh = classify_signal('ssh_unreachable')
    assert c_ssh['class'] == 'S' and c_ssh['recommended_state'] == 'DISPATCH_PAUSED'

    # 2. Test Steer Template Payload
    st_loop = build_steer_payload('loop', {'count': 4, 'summary': '404 Not Found'})
    assert "4×" in st_loop['message'] and "404 Not Found" in st_loop['message']

    st_noprogress = build_steer_payload('noprogress', {'minutes': 15})
    assert "15 menit" in st_noprogress['message']

    st_scope = build_steer_payload('scope_drift', {'path': '/etc/passwd'})
    assert "/etc/passwd" in st_scope['message']

    # 3. Test SQLite Incident Recording & Deduplication
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'test_watchdog.db'
        with sqlite3.connect(str(db_path)) as conn:
            conn.execute("""
                CREATE TABLE incidents(
                    incident_key TEXT PRIMARY KEY,
                    lease_id TEXT,
                    class TEXT NOT NULL,
                    rule TEXT NOT NULL,
                    state TEXT NOT NULL,
                    first_seen REAL,
                    last_seen REAL,
                    count INTEGER DEFAULT 1,
                    packet_json TEXT,
                    notified_at REAL,
                    injected_at REAL,
                    inject_ok INTEGER,
                    acked_at REAL
                );
            """)

        t0 = 1000.0
        r1 = record_shadow_incident(db_path, 'lease-001', 'loop', {'cmd': 'npm test'}, now=t0)
        assert r1['incident_key'] == 'lease-001:loop'
        assert r1['class'] == 'A'

        # Query DB to check insertion
        with sqlite3.connect(str(db_path)) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute("SELECT * FROM incidents WHERE incident_key = ?", ('lease-001:loop',)).fetchone()
            assert row is not None
            assert row['count'] == 1
            assert row['class'] == 'A'
            assert row['first_seen'] == t0
            assert row['last_seen'] == t0

        # Duplicate/subsequent occurrence
        r2 = record_shadow_incident(db_path, 'lease-001', 'loop', {'cmd': 'npm test'}, now=t0 + 60)
        with sqlite3.connect(str(db_path)) as conn:
            conn.row_factory = sqlite3.Row
            row2 = conn.execute("SELECT * FROM incidents WHERE incident_key = ?", ('lease-001:loop',)).fetchone()
            assert row2['count'] == 2
            assert row2['first_seen'] == t0
            assert row2['last_seen'] == t0 + 60

        # Record Class B incident
        r3 = record_shadow_incident(db_path, 'lease-001', 'acceptance_tamper', {'path': 'tests/acceptance.py'}, now=t0 + 120)
        assert r3['class'] == 'B'
        assert r3['incident_key'] == 'lease-001:acceptance_tamper'

        with sqlite3.connect(str(db_path)) as conn:
            conn.row_factory = sqlite3.Row
            row3 = conn.execute("SELECT * FROM incidents WHERE incident_key = ?", ('lease-001:acceptance_tamper',)).fetchone()
            assert row3['count'] == 1
            assert row3['class'] == 'B'

    print("ALL TESTS PASSED")

if __name__ == '__main__':
    run_tests()
