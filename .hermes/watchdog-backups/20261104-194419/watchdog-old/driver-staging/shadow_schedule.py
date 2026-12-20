"""Shadow ready-set, anti-idle slot calculator, and HOLD_FOR_PO state evaluator.

Spec v3.4 Section 18:
- Ready-set (wdctl ready-set): tasks where dependencies are DONE_VERIFIED,
  resources are unlocked, and concurrency slots are available.
- Concurrency slots = min(max_concurrent - active_delegations, ready_set_size, free_ram // ram_per_worker).
- Dispatch cap: never exceed free_slots in one turn.
- HOLD_FOR_PO (Section 18.2): auto-enter when all mandate tasks are terminal (DONE_VERIFIED/CANCELLED),
  ready-set is empty, no active leases, no quarantine, and no open incidents.
"""

from typing import Dict, List, Optional, Any, Set


def calculate_free_slots(
    max_concurrent: int,
    active_delegations_count: int,
    free_ram_mb: Optional[int] = None,
    ram_per_worker_mb: int = 512
) -> int:
    """Calculate available concurrency slots according to Section 18."""
    base_slots = max(0, max_concurrent - max(0, active_delegations_count))
    if free_ram_mb is not None and ram_per_worker_mb > 0:
        ram_slots = max(0, free_ram_mb // ram_per_worker_mb)
        return min(base_slots, ram_slots)
    return base_slots


def evaluate_ready_set(
    tasks: List[Dict[str, Any]],
    active_leases: List[Dict[str, Any]],
    max_concurrent: int = 8,
    active_delegations_count: int = 0,
    free_ram_mb: Optional[int] = None,
    ram_per_worker_mb: int = 512
) -> Dict[str, Any]:
    """Compute the ready-set of tasks that can be dispatched immediately.

    A task is ready if:
    - Its status is PENDING / TODO.
    - All prerequisite tasks listed in dependencies are DONE_VERIFIED.
    - Its required resources/locks are not held by active leases.
    """
    done_verified_ids: Set[str] = {
        t["task_id"] for t in tasks if t.get("status") in ("DONE_VERIFIED", "COMPLETED_VERIFIED")
    }

    # Resource locks held by active/unquiesced leases
    locked_resources: Set[str] = set()
    for lease in active_leases:
        if lease.get("state") not in ("RELEASED", "QUIESCED"):
            for res in lease.get("locked_resources", []):
                locked_resources.add(res)

    ready_tasks = []
    for task in tasks:
        if task.get("status") not in ("PENDING", "TODO", "READY"):
            continue

        deps = task.get("dependencies", [])
        if not all(d in done_verified_ids for d in deps):
            continue

        req_resources = task.get("required_resources", [])
        if any(r in locked_resources for r in req_resources):
            continue

        ready_tasks.append(task)

    free_slots = calculate_free_slots(
        max_concurrent=max_concurrent,
        active_delegations_count=active_delegations_count,
        free_ram_mb=free_ram_mb,
        ram_per_worker_mb=ram_per_worker_mb
    )

    dispatchable_tasks = ready_tasks[:free_slots]

    return {
        "ready_count": len(ready_tasks),
        "free_slots": free_slots,
        "dispatchable_count": len(dispatchable_tasks),
        "ready_tasks": ready_tasks,
        "dispatchable_tasks": dispatchable_tasks,
    }


def evaluate_hold_for_po(
    tasks: List[Dict[str, Any]],
    active_leases: List[Dict[str, Any]],
    open_incidents_count: int = 0,
    current_hold: bool = False
) -> Dict[str, Any]:
    """Evaluate whether system should enter or maintain HOLD_FOR_PO state (Section 18.2).

    Auto-enter HOLD if:
    - All mandate tasks are terminal (DONE_VERIFIED or CANCELLED).
    - No tasks are pending/in_progress.
    - No active or quarantined leases exist.
    - No open incidents.
    """
    if not tasks:
        return {
            "should_hold": current_hold,
            "hold_reason": "NO_TASKS" if current_hold else None,
            "can_auto_hold": False
        }

    terminal_statuses = {"DONE_VERIFIED", "COMPLETED_VERIFIED", "CANCELLED"}
    all_terminal = all(t.get("status") in terminal_statuses for t in tasks)

    active_or_quarantined_leases = [
        l for l in active_leases
        if l.get("state") not in ("RELEASED", "TERMINATED")
    ]

    can_auto_hold = (
        all_terminal
        and len(active_or_quarantined_leases) == 0
        and open_incidents_count == 0
    )

    if can_auto_hold:
        return {
            "should_hold": True,
            "hold_reason": "ALL_MANDATES_COMPLETED",
            "can_auto_hold": True,
            "terminal_tasks": len(tasks),
        }

    return {
        "should_hold": current_hold,
        "hold_reason": "EXISTING_HOLD" if current_hold else None,
        "can_auto_hold": False,
        "remaining_tasks": sum(1 for t in tasks if t.get("status") not in terminal_statuses),
        "active_leases": len(active_or_quarantined_leases),
        "open_incidents": open_incidents_count,
    }
