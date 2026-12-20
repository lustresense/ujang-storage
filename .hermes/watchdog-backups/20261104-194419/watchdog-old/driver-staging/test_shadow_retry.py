"""Isolated unit tests for shadow_retry.py (Spec Section 8, Section 24 Test 26)."""

import unittest
from shadow_retry import is_transient_provider_error, handle_provider_retry

class TestShadowRetry(unittest.TestCase):
    def test_transient_pattern_detection(self):
        self.assertTrue(is_transient_provider_error("HTTP 429 Too Many Requests"))
        self.assertTrue(is_transient_provider_error("502 Bad Gateway: Upstream failure"))
        self.assertTrue(is_transient_provider_error("504 Gateway Time-out"))
        self.assertTrue(is_transient_provider_error("Connection reset by peer (ECONNRESET)"))
        self.assertFalse(is_transient_provider_error("SyntaxError: invalid syntax"))
        self.assertFalse(is_transient_provider_error("FileNotFoundError: /path/to/missing"))

    def test_retry_attempts_and_backoff(self):
        # Attempt 1 (retry_count=0)
        res1 = handle_provider_retry(
            task_id="task_test_01",
            lease_id="lease_test_01",
            error_str="HTTP 429 Too Many Requests",
            retry_count=0,
            worker_steer_budget_used=1,
            now=1000.0
        )
        self.assertTrue(res1["is_transient"])
        self.assertEqual(res1["class"], "S")
        self.assertEqual(res1["action"], "RETRY_WITH_BACKOFF")
        self.assertEqual(res1["retry_count"], 1)
        self.assertEqual(res1["backoff_sec"], 2.0)
        self.assertEqual(res1["worker_budget_deducted"], 0)
        self.assertEqual(res1["recommended_state"], "RUNNING")

        # Attempt 2 (retry_count=1)
        res2 = handle_provider_retry(
            task_id="task_test_01",
            lease_id="lease_test_01",
            error_str="503 Service Unavailable",
            retry_count=1,
            worker_steer_budget_used=1,
            now=1002.0
        )
        self.assertEqual(res2["retry_count"], 2)
        self.assertEqual(res2["backoff_sec"], 4.0)
        self.assertEqual(res2["worker_budget_deducted"], 0)

        # Attempt 3 (retry_count=2)
        res3 = handle_provider_retry(
            task_id="task_test_01",
            lease_id="lease_test_01",
            error_str="503 Service Unavailable",
            retry_count=2,
            worker_steer_budget_used=1,
            now=1006.0
        )
        self.assertEqual(res3["retry_count"], 3)
        self.assertEqual(res3["backoff_sec"], 8.0)
        self.assertEqual(res3["worker_budget_deducted"], 0)

    def test_retries_exhausted_escalation_to_class_s(self):
        # When retry_count reaches max_retries (3)
        res = handle_provider_retry(
            task_id="task_test_01",
            lease_id="lease_test_01",
            error_str="500 Internal Server Error",
            retry_count=3,
            worker_steer_budget_used=1,
            now=1014.0
        )
        self.assertTrue(res["is_transient"])
        self.assertEqual(res["class"], "S")
        self.assertEqual(res["action"], "PAUSE_DISPATCH")
        self.assertEqual(res["recommended_state"], "DISPATCH_PAUSED")
        self.assertFalse(res["can_retry"])
        # Invariant check: worker budget remains completely untouched
        self.assertEqual(res["worker_budget_deducted"], 0)
        self.assertEqual(res["worker_steer_budget_remaining"], 1)

    def test_non_provider_error_handling(self):
        res = handle_provider_retry(
            task_id="task_test_01",
            lease_id="lease_test_01",
            error_str="AssertionError: Expected 200 got 404",
            retry_count=0,
            worker_steer_budget_used=1
        )
        self.assertFalse(res["is_transient"])
        self.assertEqual(res["action"], "NON_PROVIDER_ERROR")
        self.assertEqual(res["class"], "A")
        self.assertFalse(res["can_retry"])

if __name__ == "__main__":
    unittest.main()
