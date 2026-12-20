"""Isolated unit tests for shadow_loop_detector (Spec 7.2 & 7.4)."""

import unittest
from shadow_loop_detector import (
    normalize_string,
    compute_signature,
    evaluate_event_stream,
    evaluate_consecutive_ticks,
)


class TestShadowLoopDetector(unittest.TestCase):

    def test_normalize_string(self):
        s = "2026-11-04T12:00:00Z error at /tmp/foo123 pid: 9942 with hash 1234abcd5678ef01"
        norm = normalize_string(s)
        self.assertNotIn("2026-11-04", norm)
        self.assertNotIn("/tmp/foo123", norm)
        self.assertIn("PID", norm)
        self.assertIn("HEX", norm)
        self.assertIn("/tmp/TEMPFILE", norm)

    def test_signature_deterministic(self):
        sig1 = compute_signature(
            tool="terminal",
            command="cargo build",
            cwd="/home/user_06/repo",
            error_class="exit_1",
            output="error: could not compile `foo`",
        )
        sig2 = compute_signature(
            tool="terminal",
            command="cargo build",
            cwd="/home/user_06/repo",
            error_class="exit_1",
            output="error: could not compile `foo`",
        )
        self.assertEqual(sig1, sig2)

    def test_signature_ignores_timestamps_and_pids(self):
        sig1 = compute_signature(
            tool="terminal",
            command="npm test",
            cwd="/app",
            error_class="exit_1",
            output="2026-11-04T10:00:00Z Process PID 1011 failed with code 1",
        )
        sig2 = compute_signature(
            tool="terminal",
            command="npm test",
            cwd="/app",
            error_class="exit_1",
            output="2026-11-04T10:05:00Z Process PID 2022 failed with code 1",
        )
        self.assertEqual(sig1, sig2)

    def test_loop_identical_action_error(self):
        sig = compute_signature("terminal", "false", "/tmp", "exit_1", "failed")
        events = [
            {"tool": "terminal", "sig": sig, "ok": 0},
            {"tool": "terminal", "sig": sig, "ok": 0},
            {"tool": "terminal", "sig": sig, "ok": 0},
        ]
        res = evaluate_event_stream(events, loop_error_threshold=3)
        self.assertTrue(res["loop_detected"])
        self.assertEqual(res["pattern"], "identical_action_error")
        self.assertTrue(res["steer_needed"])

    def test_loop_allow_polling_exemption(self):
        events = [
            {"tool": "process", "sig": "sig_poll", "ok": 1},
            {"tool": "process", "sig": "sig_poll", "ok": 1},
            {"tool": "process", "sig": "sig_poll", "ok": 1},
            {"tool": "process", "sig": "sig_poll", "ok": 1},
            {"tool": "process", "sig": "sig_poll", "ok": 1},
        ]
        res = evaluate_event_stream(events, allow_polling_tools={"process"})
        self.assertFalse(res["loop_detected"])

    def test_ping_pong_oscillation(self):
        sig_a = "sigA"
        sig_b = "sigB"
        events = [
            {"tool": "t1", "sig": sig_a, "ok": 1},
            {"tool": "t2", "sig": sig_b, "ok": 1},
            {"tool": "t1", "sig": sig_a, "ok": 1},
            {"tool": "t2", "sig": sig_b, "ok": 1},
            {"tool": "t1", "sig": sig_a, "ok": 1},
            {"tool": "t2", "sig": sig_b, "ok": 1},
        ]
        res = evaluate_event_stream(events, ping_pong_threshold=6)
        self.assertTrue(res["loop_detected"])
        self.assertEqual(res["pattern"], "ping_pong_oscillation")

    def test_edit_revert_cycle(self):
        events = [
            {"tool": "patch", "sig": "p1", "diff_hash": "hash_A", "ok": 1},
            {"tool": "patch", "sig": "p2", "diff_hash": "hash_B", "ok": 1},
            {"tool": "patch", "sig": "p3", "diff_hash": "hash_A", "ok": 1},
            {"tool": "patch", "sig": "p4", "diff_hash": "hash_B", "ok": 1},
        ]
        res = evaluate_event_stream(events)
        self.assertTrue(res["loop_detected"])
        self.assertEqual(res["pattern"], "edit_revert_cycle")

    def test_consecutive_ticks(self):
        self.assertFalse(evaluate_consecutive_ticks([True, True], failure_threshold=3))
        self.assertFalse(evaluate_consecutive_ticks([True, False, True], failure_threshold=3))
        self.assertTrue(evaluate_consecutive_ticks([False, True, True, True], failure_threshold=3))


if __name__ == "__main__":
    unittest.main()
