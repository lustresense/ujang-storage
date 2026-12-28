"""Unit test for shadow_injector (isolated staging).
MOCK / SYNTHETIC DATA ONLY.
"""

import os
import sqlite3
import tempfile
import unittest

from shadow_injector import (
    format_incident_brief,
    get_pending_wake_incidents,
    mark_incident_injected,
    run_shadow_wake_cycle,
)

class TestShadowInjector(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(delete=False)
        self.db_path = self.tmp.name
        self._init_db()

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE leases (
                    lease_id TEXT PRIMARY KEY,
                    status TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE incidents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    incident_class TEXT,
                    rule TEXT,
                    lease_id TEXT,
                    state TEXT,
                    detail_json TEXT,
                    injected_at REAL,
                    inject_error_at REAL,
                    created_at REAL
                )
            """)
            conn.commit()

    def test_format_incident_brief_empty(self):
        brief = format_incident_brief(self.db_path, first_turn=False)
        self.assertIsNone(brief)

    def test_format_incident_brief_first_turn_active_leases(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("INSERT INTO leases (lease_id, status) VALUES ('L-1', 'ACTIVE')")
            conn.commit()
        brief = format_incident_brief(self.db_path, first_turn=True)
        self.assertIsNotNone(brief)
        self.assertIn("PERINGATAN: Ada 1 lease aktif", brief)
        self.assertIn("wdctl reconcile", brief)

    def test_format_incident_brief_open_incidents(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO incidents (incident_class, rule, lease_id, state, detail_json, created_at)
                VALUES ('A', 'scope_write', 'L-TEST', 'OPEN', '{"gejala": "Coba tulis luar repo"}', 100.0)
            """)
            conn.commit()
        brief = format_incident_brief(self.db_path, first_turn=False)
        self.assertIsNotNone(brief)
        self.assertIn("Insiden #1 [A] scope_write", brief)
        self.assertIn("Coba tulis luar repo", brief)

    def test_wake_cycle_and_marking(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO incidents (incident_class, rule, lease_id, state, created_at)
                VALUES ('B', 'loop_detector', 'L-LOOP', 'PENDING_DECISION', 200.0)
            """)
            conn.commit()

        pending = get_pending_wake_incidents(self.db_path)
        self.assertEqual(len(pending), 1)

        dispatched = []
        def mock_inject(msg, session_key):
            dispatched.append((msg, session_key))
            return True

        res = run_shadow_wake_cycle(self.db_path, session_key="sess-test", inject_fn=mock_inject)
        self.assertEqual(res['injected'], 1)
        self.assertEqual(len(dispatched), 1)
        self.assertIn("[WATCHDOG WAKE]", dispatched[0][0])
        self.assertEqual(dispatched[0][1], "sess-test")

        # Verify marked as injected
        pending_after = get_pending_wake_incidents(self.db_path)
        self.assertEqual(len(pending_after), 0)

if __name__ == "__main__":
    unittest.main()
