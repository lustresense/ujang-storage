"""Unit tests for shadow_reconcile (isolated / staging)."""

import sqlite3
import tempfile
import time
from pathlib import Path
import unittest

from shadow_reconcile import ShadowReconciler, StaleEpochError

class TestShadowReconcile(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "test_watchdog.db"
        self.reconciler = ShadowReconciler(self.db_path)
        self.reconciler.init_schema()

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_epoch_increment_and_registration(self):
        res1 = self.reconciler.reconcile_start("session_1")
        self.assertEqual(res1['epoch'], 2)
        self.assertEqual(res1['orchestrator_session'], "session_1")

        res2 = self.reconciler.reconcile_start("session_2")
        self.assertEqual(res2['epoch'], 3)
        self.assertEqual(res2['orchestrator_session'], "session_2")

    def test_reconcile_active_leases(self):
        # Insert test leases
        with sqlite3.connect(str(self.db_path)) as conn:
            cur = conn.cursor()
            cur.execute("INSERT INTO leases VALUES ('l1', 't1', 'w1', 'ACTIVE', 1, '/tmp/w1', ?)", (time.time(),))
            cur.execute("INSERT INTO leases VALUES ('l2', 't2', 'w2', 'RUNNING', 1, '/tmp/w2', ?)", (time.time(),))
            cur.execute("INSERT INTO leases VALUES ('l3', 't3', 'w3', 'DONE_VERIFIED', 1, '/tmp/w3', ?)", (time.time(),))
            conn.commit()

        summary = self.reconciler.reconcile_start("session_main")
        self.assertEqual(summary['reconciled_leases_count'], 2)

        with sqlite3.connect(str(self.db_path)) as conn:
            cur = conn.cursor()
            cur.execute("SELECT lease_id, status FROM leases ORDER BY lease_id")
            rows = dict(cur.fetchall())
            self.assertEqual(rows['l1'], 'UNKNOWN')
            self.assertEqual(rows['l2'], 'UNKNOWN')
            self.assertEqual(rows['l3'], 'DONE_VERIFIED')

    def test_validate_epoch(self):
        res = self.reconciler.reconcile_start("session_1")
        active_epoch = res['epoch']

        # Valid epoch passes
        self.assertTrue(self.reconciler.validate_epoch(active_epoch))

        # Stale epoch raises error
        with self.assertRaises(StaleEpochError):
            self.reconciler.validate_epoch(active_epoch - 1)

    def test_multiple_orchestrators_detection(self):
        fake_state_db = Path(self.tmpdir.name) / "fake_state.db"
        with sqlite3.connect(str(fake_state_db)) as conn:
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE sessions (
                    id TEXT PRIMARY KEY,
                    source TEXT,
                    updated_at REAL
                )
            """)
            now = time.time()
            # Session 1 (current)
            cur.execute("INSERT INTO sessions VALUES ('sess_main', 'cli', ?)", (now,))
            # Session 2 (rogue non-child, non-cron session)
            cur.execute("INSERT INTO sessions VALUES ('sess_second', 'telegram', ?)", (now - 60,))
            # Session 3 (cron, ignored)
            cur.execute("INSERT INTO sessions VALUES ('cron_run_1', 'cron', ?)", (now - 30,))
            # Session 4 (child, ignored)
            cur.execute("INSERT INTO sessions VALUES ('subagent_child_1', 'leaf', ?)", (now - 10,))
            conn.commit()

        is_mult, active_sess = self.reconciler.check_multiple_orchestrators(
            fake_state_db, current_session="sess_main", now=now
        )
        self.assertTrue(is_mult)
        self.assertIn("sess_second", active_sess)
        self.assertNotIn("cron_run_1", active_sess)
        self.assertNotIn("subagent_child_1", active_sess)

if __name__ == '__main__':
    unittest.main()
