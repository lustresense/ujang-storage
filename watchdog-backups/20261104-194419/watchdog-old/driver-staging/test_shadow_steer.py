"""Unit tests for shadow_steer.py (Spec 10, Test 21)."""

import unittest
from shadow_steer import evaluate_steer_state, DEFAULT_STEER_CONFIG


class TestShadowSteer(unittest.TestCase):
    def test_can_steer_first_incident(self):
        res = evaluate_steer_state(
            task_id="task-1",
            incident_type="loop",
            steer_history=[],
            current_iter=10,
            current_ts=1000.0
        )
        self.assertEqual(res["action"], "CAN_STEER")
        self.assertEqual(res["steer_kind"], "template")
        self.assertFalse(res["missed_steer"])
        self.assertFalse(res["steer_budget_exhausted"])

    def test_wait_ack_within_window(self):
        steer_history = [
            {"iter": 10, "ts": 1000.0, "incident_type": "loop", "kind": "template"}
        ]
        res = evaluate_steer_state(
            task_id="task-1",
            incident_type="loop",
            steer_history=steer_history,
            current_iter=12,      # elapsed 2 iters < 6
            current_ts=1100.0     # elapsed 100s < 600s
        )
        self.assertEqual(res["action"], "WAIT_ACK")
        self.assertEqual(res["reason"], "IN_STEER_ACK_WINDOW")
        self.assertFalse(res["missed_steer"])

    def test_missed_steer_when_ack_window_expires(self):
        # Test 21: Steer tak ditanggapi -> eskalasi sesuai anggaran; missed_steer tercatat
        steer_history = [
            {"iter": 10, "ts": 1000.0, "incident_type": "loop", "kind": "template"}
        ]
        res = evaluate_steer_state(
            task_id="task-1",
            incident_type="loop",
            steer_history=steer_history,
            current_iter=17,      # elapsed 7 iters >= 6
            current_ts=1100.0,
            last_checkpoint_ts=None,
            last_progress_iter=None
        )
        self.assertEqual(res["action"], "ESCALATE_TIER3")
        self.assertEqual(res["reason"], "MISSED_STEER_ACK_EXPIRED")
        self.assertTrue(res["missed_steer"])

    def test_steer_budget_exhausted(self):
        # After ack has been recognized, total steers reached budget limit (1 template + 2 specific = 3)
        steer_history = [
            {"iter": 5, "ts": 500.0, "incident_type": "loop", "kind": "template"},
            {"iter": 12, "ts": 1200.0, "incident_type": "loop", "kind": "specific"},
            {"iter": 20, "ts": 2000.0, "incident_type": "loop", "kind": "specific"}
        ]
        res = evaluate_steer_state(
            task_id="task-1",
            incident_type="loop",
            steer_history=steer_history,
            current_iter=25,
            current_ts=2500.0,
            last_progress_iter=22,  # ack occurred after last steer
            last_checkpoint_ts=2100.0
        )
        self.assertEqual(res["action"], "ESCALATE_TIER3")
        self.assertEqual(res["reason"], "STEER_BUDGET_EXHAUSTED")
        self.assertTrue(res["steer_budget_exhausted"])


if __name__ == "__main__":
    unittest.main()
