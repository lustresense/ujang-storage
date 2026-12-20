"""Unit tests for Fase 3 shadow_quiesce module (isolated)."""

import unittest
from shadow_quiesce import evaluate_quiescence_levels


class TestShadowQuiesce(unittest.TestCase):
    def test_clean_quiescence_all_pass(self):
        res = evaluate_quiescence_levels(
            lease_id="L-001",
            stop_intent_recorded=True,
            active_in_delegations=False,
            recent_events_count=0,
            open_pids_in_worktree=[],
            listening_ports=[],
            probe_failed=False,
            diff_hash_stable=True,
            index_lock_present=False,
            mtime_advancing=False,
            unconfirmed_intents=0,
            git_trailers_match=True,
            untracked_pushes=0,
        )
        self.assertEqual(res["state"], "QUIESCED")
        self.assertTrue(res["gate_passed"])
        self.assertTrue(res["levels"]["l3_no_processes"])
        self.assertTrue(res["levels"]["l4_fs_quiet"])
        self.assertTrue(res["levels"]["l5_side_effects_known"])

    def test_quiescence_probe_failure_quarantined(self):
        res = evaluate_quiescence_levels(
            lease_id="L-002",
            stop_intent_recorded=True,
            probe_failed=True,
        )
        self.assertEqual(res["state"], "QUARANTINED")
        self.assertFalse(res["gate_passed"])
        self.assertFalse(res["levels"]["l3_no_processes"])

    def test_active_pids_quarantined(self):
        res = evaluate_quiescence_levels(
            lease_id="L-003",
            stop_intent_recorded=True,
            open_pids_in_worktree=[12345],
            diff_hash_stable=True,
        )
        self.assertEqual(res["state"], "QUARANTINED")
        self.assertFalse(res["gate_passed"])
        self.assertFalse(res["levels"]["l3_no_processes"])

    def test_fs_dirty_index_lock_quarantined(self):
        res = evaluate_quiescence_levels(
            lease_id="L-004",
            stop_intent_recorded=True,
            open_pids_in_worktree=[],
            diff_hash_stable=True,
            index_lock_present=True,
        )
        self.assertEqual(res["state"], "QUARANTINED")
        self.assertFalse(res["gate_passed"])
        self.assertFalse(res["levels"]["l4_fs_quiet"])

    def test_unconfirmed_intent_quarantined(self):
        res = evaluate_quiescence_levels(
            lease_id="L-005",
            stop_intent_recorded=True,
            open_pids_in_worktree=[],
            diff_hash_stable=True,
            unconfirmed_intents=1,
        )
        self.assertEqual(res["state"], "QUARANTINED")
        self.assertFalse(res["gate_passed"])
        self.assertFalse(res["levels"]["l5_side_effects_known"])


if __name__ == "__main__":
    unittest.main()
