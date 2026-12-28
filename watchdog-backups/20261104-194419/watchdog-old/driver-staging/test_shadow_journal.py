"""Unit tests for shadow_journal.py (isolated staging)."""

import os
import tempfile
import unittest
from pathlib import Path

from shadow_journal import (
    init_journal_db,
    record_journal_entry,
    check_transaction_status,
    verify_idempotent_execution,
)


class TestShadowJournal(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp_dir.name) / "test_watchdog.db")
        init_journal_db(self.db_path)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_intent_then_confirm_lifecycle(self):
        key = "task1_step2_gen1"
        # 1. Record intent
        ok, msg = record_journal_entry(
            self.db_path, epoch=1, actor="Ujang", key=key, phase="intent",
            entry_type="git_commit", lease_id="L-001", payload={"trailer": "WD-1"}
        )
        self.assertTrue(ok)
        tx = check_transaction_status(self.db_path, key)
        self.assertEqual(tx["status"], "in_flight")

        # 2. Record confirm
        ok, msg = record_journal_entry(
            self.db_path, epoch=1, actor="Ujang", key=key, phase="confirm",
            entry_type="git_commit", lease_id="L-001"
        )
        self.assertTrue(ok)
        tx = check_transaction_status(self.db_path, key)
        self.assertEqual(tx["status"], "confirmed")

        # 3. Idempotent replay of confirm
        ok, msg = record_journal_entry(
            self.db_path, epoch=1, actor="Ujang", key=key, phase="confirm",
            entry_type="git_commit", lease_id="L-001"
        )
        self.assertTrue(ok)
        self.assertIn("Idempotent", msg)

    def test_cannot_confirm_without_intent(self):
        key = "unplanned_tx"
        ok, msg = record_journal_entry(
            self.db_path, epoch=1, actor="Ujang", key=key, phase="confirm",
            entry_type="push"
        )
        self.assertFalse(ok)
        self.assertIn("prior intent", msg)

    def test_abort_transition_and_conflict(self):
        key = "failing_tx"
        record_journal_entry(self.db_path, epoch=1, actor="Ujang", key=key, phase="intent", entry_type="push")
        ok, msg = record_journal_entry(self.db_path, epoch=1, actor="Ujang", key=key, phase="abort", entry_type="push")
        self.assertTrue(ok)

        tx = check_transaction_status(self.db_path, key)
        self.assertEqual(tx["status"], "aborted")

        # Cannot confirm after abort
        ok, msg = record_journal_entry(self.db_path, epoch=1, actor="Ujang", key=key, phase="confirm", entry_type="push")
        self.assertFalse(ok)

    def test_verify_idempotent_execution_skip(self):
        key = "task_done"
        record_journal_entry(self.db_path, epoch=1, actor="Ujang", key=key, phase="intent", entry_type="commit")
        record_journal_entry(self.db_path, epoch=1, actor="Ujang", key=key, phase="confirm", entry_type="commit")

        ver = verify_idempotent_execution(self.db_path, key)
        self.assertEqual(ver["recommendation"], "skip_confirmed")

    def test_verify_idempotent_crash_recovery_detected_effect(self):
        key = "crashed_during_commit"
        record_journal_entry(self.db_path, epoch=1, actor="Ujang", key=key, phase="intent", entry_type="commit")

        # Simulate git log trailer inspection showing commit was actually applied before crash
        def mock_git_verifier():
            return True

        ver = verify_idempotent_execution(self.db_path, key, effect_verifier_fn=mock_git_verifier)
        self.assertEqual(ver["recommendation"], "confirm_and_skip")
        self.assertEqual(ver["status"], "external_effect_detected")


if __name__ == "__main__":
    unittest.main()
