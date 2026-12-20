"""Fase 3 shadow approval tracking, SLA monitoring, and re-notify scheduler (staging/isolated).

Pure shadow implementation per spec Section 13, Section 17, and Section 24 (Test 6, 7):
- Evaluates approval lifecycle: OPEN -> ANSWERED | EXPIRED_UNANSWERED | NOTIFY_FAILED
- Respects approvals.timeout: 300s fail-closed (unanswered = expired, not human rejection)
- Exponential backoff re-notify schedule: approval.renotify_sec = [300, 900, 3600] (5m, 15m, 60m)
- Detects notify_failed (choice='notify_failed' -> direct re-notify required)
- Handles BLOCKED_DENIED on human denial without auto-approval or command reformulation
- Pure functional / isolated DB operations; does NOT modify production configs or invoke Hermes network.
"""

import time
from typing import Dict, List, Optional, Any

DEFAULT_RENOTIFY_SEC = [300, 900, 3600]

def evaluate_approval_status(
    opened_at: float,
    timeout_sec: float = 300.0,
    choice: Optional[str] = None,
    now: Optional[float] = None
) -> Dict[str, Any]:
    """
    Evaluate approval record per Section 13.
    """
    now = time.time() if now is None else now
    elapsed = max(0.0, now - opened_at)

    if choice == "notify_failed":
        return {
            "state": "NOTIFY_FAILED",
            "elapsed_sec": elapsed,
            "requires_po_resend": True,
            "is_blocked_denied": False,
            "is_expired": False,
            "reason": "Delivery to PO failed at platform level"
        }

    if choice in ("deny", "denied", "cancelled"):
        return {
            "state": "BLOCKED_DENIED",
            "elapsed_sec": elapsed,
            "requires_po_resend": False,
            "is_blocked_denied": True,
            "is_expired": False,
            "reason": f"Approval explicitly denied/cancelled by human ({choice})"
        }

    if choice in ("once", "always", "session"):
        return {
            "state": "APPROVED",
            "elapsed_sec": elapsed,
            "requires_po_resend": False,
            "is_blocked_denied": False,
            "is_expired": False,
            "reason": f"Approval granted ({choice})"
        }

    # No choice made yet
    if elapsed >= timeout_sec:
        return {
            "state": "EXPIRED_UNANSWERED",
            "elapsed_sec": elapsed,
            "requires_po_resend": True,
            "is_blocked_denied": False,
            "is_expired": True,
            "reason": "Timeout reached without answer (not a human refusal; eligible for retry/renotify)"
        }

    return {
        "state": "WAITING_APPROVAL",
        "elapsed_sec": elapsed,
        "requires_po_resend": False,
        "is_blocked_denied": False,
        "is_expired": False,
        "reason": "Pending user response within SLA"
    }

def get_next_renotify_interval(
    attempt_count: int,
    intervals: Optional[List[int]] = None
) -> Optional[int]:
    """
    Return re-notification delay from interval schedule [300, 900, 3600].
    Returns None if all retry intervals exhausted (escalate to PO alert / SLA exceeded).
    """
    intervals = intervals or DEFAULT_RENOTIFY_SEC
    if attempt_count < len(intervals):
        return intervals[attempt_count]
    return None

def check_approval_sla(
    opened_at: float,
    attempt_count: int,
    intervals: Optional[List[int]] = None,
    now: Optional[float] = None
) -> Dict[str, Any]:
    """
    Check if an unanswered approval has breached SLA and determine next action.
    """
    now = time.time() if now is None else now
    intervals = intervals or DEFAULT_RENOTIFY_SEC
    total_sla = sum(intervals)
    elapsed = max(0.0, now - opened_at)

    next_delay = get_next_renotify_interval(attempt_count, intervals)
    sla_breached = elapsed > total_sla or next_delay is None

    return {
        "elapsed_sec": elapsed,
        "total_sla_sec": total_sla,
        "sla_breached": sla_breached,
        "attempt_count": attempt_count,
        "next_renotify_delay_sec": next_delay,
        "should_escalate_po": sla_breached
    }
