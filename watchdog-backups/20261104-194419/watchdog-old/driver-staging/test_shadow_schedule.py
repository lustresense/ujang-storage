"""Isolated unit tests for shadow_schedule.py (Spec v3.4 Section 18)."""

import unittest
from shadow_schedule import (
    calculate_free_slots,
    evaluate_ready_set,
    evaluate_hold_for_po,
)


class TestShadowSchedule(unittest.TestCase):

    def test_calculate_free_slots_basic(self):
        # 8 max, 2 running -> 6 free
        slots = calculate_free_slots(max_concurrent=8, active_delegations_count=2)
        self.assertEqual(slots, 6)

        # 8 max, 8 running -> 0 free
        slots = calculate_free_slots(max_concurrent=8, active_delegations_count=8)
        self.assertEqual(slots, 0)

        # 8 max, 10 running -> 0 free (no negative)
        slots = calculate_free_slots(max_concurrent=8, active_delegations_count=10)
        self.assertEqual(slots, 0)

    def test_calculate_free_slots_ram_constraint(self):
        # 8 slots from concurrency, but free RAM is 1024MB (2 workers @ 512MB)
        slots = calculate_free_slots(
            max_concurrent=8,
            active_delegations_count=0,
            free_ram_mb=1024,
            ram_per_worker_mb=512
        )
        self.assertEqual(slots, 2)

    def test_evaluate_ready_set(self):
        tasks = [
            {"task_id": "T1", "status": "DONE_VERIFIED"},
            {"task_id": "T2", "status": "PENDING", "dependencies": ["T1"], "required_resources": ["repo1"]},
            {"task_id": "T3", "status": "PENDING", "dependencies": ["T4"], "required_resources": []},
            {"task_id": "T4", "status": "PENDING", "dependencies": []},
            {"task_id": "T5", "status": "PENDING", "dependencies": ["T1"], "required_resources": ["repo1"]},
        ]
        # Active lease locks repo1
        active_leases = [
            {"lease_id": "L1", "state": "ACTIVE", "locked_resources": ["repo1"]}
        ]

        result = evaluate_ready_set(
            tasks=tasks,
            active_leases=active_leases,
            max_concurrent=4,
            active_delegations_count=0
        )

        # T2 and T5 blocked by repo1 lock
        # T3 blocked by T4 not DONE_VERIFIED
        # T4 is ready (no deps, no locks)
        ready_ids = [t["task_id"] for t in result["ready_tasks"]]
        self.assertEqual(ready_ids, ["T4"])
        self.assertEqual(result["dispatchable_count"], 1)

    def test_evaluate_ready_set_dispatch_cap(self):
        tasks = [
            {"task_id": f"T{i}", "status": "PENDING", "dependencies": []}
            for i in range(10)
        ]
        result = evaluate_ready_set(
            tasks=tasks,
            active_leases=[],
            max_concurrent=4,
            active_delegations_count=1  # 3 slots free
        )
        self.assertEqual(result["ready_count"], 10)
        self.assertEqual(result["free_slots"], 3)
        self.assertEqual(result["dispatchable_count"], 3)
        dispatchable_ids = [t["task_id"] for t in result["dispatchable_tasks"]]
        self.assertEqual(dispatchable_ids, ["T0", "T1", "T2"])

    def test_evaluate_hold_for_po_conditions(self):
        tasks_in_progress = [
            {"task_id": "T1", "status": "DONE_VERIFIED"},
            {"task_id": "T2", "status": "PENDING"},
        ]
        # In progress tasks -> cannot hold
        res = evaluate_hold_for_po(tasks_in_progress, active_leases=[], open_incidents_count=0)
        self.assertFalse(res["can_auto_hold"])
        self.assertFalse(res["should_hold"])

        tasks_done = [
            {"task_id": "T1", "status": "DONE_VERIFIED"},
            {"task_id": "T2", "status": "CANCELLED"},
        ]
        # All done, but active lease -> cannot hold
        res = evaluate_hold_for_po(
            tasks_done,
            active_leases=[{"lease_id": "L1", "state": "ACTIVE"}],
            open_incidents_count=0
        )
        self.assertFalse(res["can_auto_hold"])

        # All done, but open incident -> cannot hold
        res = evaluate_hold_for_po(
            tasks_done,
            active_leases=[],
            open_incidents_count=1
        )
        self.assertFalse(res["can_auto_hold"])

        # All done, no leases, no incidents -> auto hold
        res = evaluate_hold_for_po(
            tasks_done,
            active_leases=[],
            open_incidents_count=0
        )
        self.assertTrue(res["can_auto_hold"])
        self.assertTrue(res["should_hold"])
        self.assertEqual(res["hold_reason"], "ALL_MANDATES_COMPLETED")


if __name__ == "__main__":
    unittest.main()
