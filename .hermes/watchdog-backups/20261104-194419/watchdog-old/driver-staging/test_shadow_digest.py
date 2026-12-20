"""Isolated unit tests for shadow_digest.py.

Verifies:
1. summarize_incidents_for_digest aggregates incidents within time window by class and signature.
2. format_digest_report outputs structured digest per Section 17.
3. Test 20 event storm (50 similar events): groups recurring signatures into top counts and suppresses spam.
4. enqueue_digest_outbox creates or idempotently updates outbox records.
"""

import os
import sqlite3
import tempfile
import unittest

from shadow_digest import (
    summarize_incidents_for_digest,
    format_digest_report,
    enqueue_digest_outbox
)

class TestShadowDigest(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp_dir.name, "test_watchdog.db")
        self._init_db()

    def tearDown(self):
        self.tmp_dir.cleanup()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript(
                """
                CREATE TABLE incidents (
                    id INTEGER PRIMARY KEY,
                    ts REAL,
                    lease_id TEXT,
                    task_id TEXT,
                    class TEXT,
                    signature TEXT,
                    state TEXT,
                    detail_json TEXT
                );
                CREATE TABLE outbox (
                    id INTEGER PRIMARY KEY,
                    kind TEXT,
                    dedupe_key TEXT UNIQUE,
                    payload_json TEXT,
                    attempts INTEGER DEFAULT 0,
                    next_at REAL,
                    status TEXT,
                    last_error TEXT
                );
                """
            )

    def test_empty_incidents(self):
        summary = summarize_incidents_for_digest(self.db_path, window_sec=3600.0, now=1000.0)
        self.assertEqual(summary["total"], 0)
        report = format_digest_report(summary)
        self.assertIn("Semua sistem terpantau normal", report)

    def test_event_storm_aggregation_test20(self):
        # Spec Test 20: Badai event (50 kejadian serupa)
        now = 5000.0
        with sqlite3.connect(self.db_path) as conn:
            for i in range(50):
                conn.execute(
                    """
                    INSERT INTO incidents (ts, lease_id, task_id, class, signature, state, detail_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (now - (50 - i), "lease_1", "task_alpha", "A", "loop_signature_abc", "open", "{}")
                )
            # Add a class B event
            conn.execute(
                """
                INSERT INTO incidents (ts, lease_id, task_id, class, signature, state, detail_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (now - 10, "lease_2", "task_beta", "B", "scope_violation_xyz", "open", "{}")
            )

        summary = summarize_incidents_for_digest(self.db_path, window_sec=3600.0, now=now)
        self.assertEqual(summary["total"], 51)
        self.assertEqual(summary["by_class"]["A"], 50)
        self.assertEqual(summary["by_class"]["B"], 1)
        self.assertEqual(summary["by_signature"]["loop_signature_abc"], 50)

        report = format_digest_report(summary)
        self.assertIn("Total   : 51 insiden", report)
        self.assertIn("[50x] loop_signature_abc", report)
        self.assertIn("Tindakan: Kejadian non-kritis telah diagregasi", report)

    def test_outbox_enqueue_idempotency(self):
        now = 1000.0
        summary = {
            "total": 5,
            "by_class": {"A": 5},
            "by_signature": {"err_repeat": 5},
            "window_sec": 3600.0
        }
        key = "digest_hour_2026110418"
        enqueue_digest_outbox(self.db_path, summary, dedupe_key=key, now=now)

        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            rows = cur.execute("SELECT kind, dedupe_key, status FROM outbox").fetchall()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0][0], "po")
            self.assertEqual(rows[0][1], key)
            self.assertEqual(rows[0][2], "pending")

        # Re-enqueue with updated count; should update without duplicating row
        summary["total"] = 6
        enqueue_digest_outbox(self.db_path, summary, dedupe_key=key, now=now + 60)
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            rows = cur.execute("SELECT COUNT(*) FROM outbox").fetchone()
            self.assertEqual(rows[0], 1)

if __name__ == "__main__":
    unittest.main()
