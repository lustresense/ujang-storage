"""Unit tests for shadow_cron_gate.py according to Spec v3.4 Section 18.1."""

import unittest
import time
from shadow_cron_gate import evaluate_cron_gate


class TestShadowCronGate(unittest.TestCase):

    def test_hold_for_po_suppresses_wake(self):
        res = evaluate_cron_gate(
            hold=True,
            ready_set_count=5,
            recent_tool_events=[],
            lock_held=False
        )
        self.assertFalse(res["wakeAgent"])
        self.assertTrue(res["suppressed"])
        self.assertEqual(res["matched_condition"], "HOLD_FOR_PO")

    def test_empty_ready_set_suppresses_wake(self):
        res = evaluate_cron_gate(
            hold=False,
            ready_set_count=0,
            recent_tool_events=[],
            lock_held=False
        )
        self.assertFalse(res["wakeAgent"])
        self.assertTrue(res["suppressed"])
        self.assertEqual(res["matched_condition"], "EMPTY_READY_SET")

    def test_lock_held_suppresses_wake(self):
        res = evaluate_cron_gate(
            hold=False,
            ready_set_count=3,
            recent_tool_events=[],
            lock_held=True
        )
        self.assertFalse(res["wakeAgent"])
        self.assertTrue(res["suppressed"])
        self.assertEqual(res["matched_condition"], "LOCK_HELD")

    def test_active_other_orchestrator_suppresses_wake(self):
        now = time.time()
        events = [
            {"session_id": "session_ujang_main", "is_child": False, "timestamp": now - 60}
        ]
        res = evaluate_cron_gate(
            hold=False,
            ready_set_count=2,
            recent_tool_events=events,
            current_session_id="session_cron_new",
            now_ts=now
        )
        self.assertFalse(res["wakeAgent"])
        self.assertTrue(res["suppressed"])
        self.assertEqual(res["matched_condition"], "ACTIVE_OTHER_ORCHESTRATOR")

    def test_child_events_do_not_suppress_wake(self):
        now = time.time()
        # Event from a child worker within 5 min window should NOT trigger active other orchestrator
        events = [
            {"session_id": "session_worker_child_1", "is_child": True, "timestamp": now - 30}
        ]
        res = evaluate_cron_gate(
            hold=False,
            ready_set_count=2,
            recent_tool_events=events,
            current_session_id="session_cron_new",
            now_ts=now
        )
        self.assertTrue(res["wakeAgent"])
        self.assertFalse(res["suppressed"])
        self.assertIsNone(res["matched_condition"])

    def test_all_conditions_clear_allows_wake(self):
        now = time.time()
        # Events older than 300s window
        events = [
            {"session_id": "session_ujang_main", "is_child": False, "timestamp": now - 400}
        ]
        res = evaluate_cron_gate(
            hold=False,
            ready_set_count=1,
            recent_tool_events=events,
            current_session_id="session_cron_new",
            now_ts=now
        )
        self.assertTrue(res["wakeAgent"])
        self.assertFalse(res["suppressed"])
        self.assertIsNone(res["matched_condition"])


if __name__ == "__main__":
    unittest.main()
