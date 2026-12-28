"""Isolated unit test for shadow_outbox.py."""
import json
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path

from shadow_outbox import (
    fetch_due_target_outbox,
    format_outbox_message,
    run_shadow_outbox_cycle,
)

class TestShadowOutbox(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        self.db_path = Path(self.tmp.name)
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute("""
                CREATE TABLE outbox (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL,
                    dedupe_key TEXT UNIQUE,
                    payload_json TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    next_at REAL NOT NULL,
                    status TEXT NOT NULL,
                    last_error TEXT
                )
            """)
            conn.commit()

    def tearDown(self):
        try:
            self.db_path.unlink()
        except Exception:
            pass

    def test_fetch_and_format(self):
        now = time.time()
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                "INSERT INTO outbox(kind, dedupe_key, payload_json, attempts, next_at, status) "
                "VALUES ('po', 'k1', ?, 0, ?, 'pending')",
                (json.dumps({'gejala': 'G1', 'sebab': 'S1', 'runbook': 'R1'}), now - 10)
            )
            conn.commit()

        items = fetch_due_target_outbox(self.db_path, target='po', now=now)
        self.assertEqual(len(items), 1)
        fmt = format_outbox_message(items[0])
        self.assertIn("Gejala : G1", fmt)
        self.assertIn("Sebab  : S1", fmt)
        self.assertIn("Runbook: R1", fmt)

    def test_run_cycle_success_and_retry(self):
        now = time.time()
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                "INSERT INTO outbox(kind, dedupe_key, payload_json, attempts, next_at, status) "
                "VALUES ('po', 'k_ok', ?, 0, ?, 'pending')",
                (json.dumps({'message': 'All good'}), now - 10)
            )
            conn.execute(
                "INSERT INTO outbox(kind, dedupe_key, payload_json, attempts, next_at, status) "
                "VALUES ('po', 'k_fail', ?, 0, ?, 'pending')",
                (json.dumps({'message': 'Will fail'}), now - 10)
            )
            conn.commit()

        def mock_sender(item, text):
            if 'Will fail' in text:
                return False, 'Simulated network drop'
            return True, None

        res = run_shadow_outbox_cycle(self.db_path, target='po', now=now, sender_fn=mock_sender)
        self.assertEqual(res['items_processed'], 2)
        self.assertEqual(res['sent'], 1)
        self.assertEqual(res['retried'], 1)

        with sqlite3.connect(str(self.db_path)) as conn:
            cur = conn.cursor()
            ok_row = cur.execute("SELECT status, attempts FROM outbox WHERE dedupe_key='k_ok'").fetchone()
            self.assertEqual(ok_row[0], 'sent')
            self.assertEqual(ok_row[1], 1)

            fail_row = cur.execute("SELECT status, attempts, next_at, last_error FROM outbox WHERE dedupe_key='k_fail'").fetchone()
            self.assertEqual(fail_row[0], 'retry')
            self.assertEqual(fail_row[1], 1)
            self.assertGreaterEqual(fail_row[2], now + 5)
            self.assertIn('Simulated network drop', fail_row[3])

if __name__ == '__main__':
    unittest.main()
