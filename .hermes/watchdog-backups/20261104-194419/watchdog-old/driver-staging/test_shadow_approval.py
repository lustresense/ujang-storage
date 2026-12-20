"""Isolated test suite for shadow_approval module (Fase 3 shadow).

Validates:
1. State transitions: WAITING_APPROVAL, EXPIRED_UNANSWERED, BLOCKED_DENIED, NOTIFY_FAILED, APPROVED
2. Unanswered timeout = EXPIRED_UNANSWERED (eligible for retry, not counted as denial)
3. Explicit human denial = BLOCKED_DENIED (no retry/resend)
4. SLA and renotify intervals [300, 900, 3600] per Section 13 & 25
5. notify_failed triggers direct resend flag
"""

from shadow_approval import (
    evaluate_approval_status,
    get_next_renotify_interval,
    check_approval_sla,
    DEFAULT_RENOTIFY_SEC
)

def run_tests():
    t0 = 1000.0

    # 1. Pending within timeout
    res = evaluate_approval_status(opened_at=t0, timeout_sec=300.0, choice=None, now=t0 + 150)
    assert res["state"] == "WAITING_APPROVAL"
    assert res["is_expired"] is False
    assert res["requires_po_resend"] is False

    # 2. Timeout reached without choice -> EXPIRED_UNANSWERED
    res_exp = evaluate_approval_status(opened_at=t0, timeout_sec=300.0, choice=None, now=t0 + 301)
    assert res_exp["state"] == "EXPIRED_UNANSWERED"
    assert res_exp["is_expired"] is True
    assert res_exp["requires_po_resend"] is True
    assert res_exp["is_blocked_denied"] is False

    # 3. Explicit human denial -> BLOCKED_DENIED
    res_den = evaluate_approval_status(opened_at=t0, timeout_sec=300.0, choice="denied", now=t0 + 50)
    assert res_den["state"] == "BLOCKED_DENIED"
    assert res_den["is_blocked_denied"] is True
    assert res_den["requires_po_resend"] is False

    # 4. Notify failed -> NOTIFY_FAILED
    res_fail = evaluate_approval_status(opened_at=t0, timeout_sec=300.0, choice="notify_failed", now=t0 + 10)
    assert res_fail["state"] == "NOTIFY_FAILED"
    assert res_fail["requires_po_resend"] is True

    # 5. Approved choice
    res_app = evaluate_approval_status(opened_at=t0, timeout_sec=300.0, choice="once", now=t0 + 20)
    assert res_app["state"] == "APPROVED"

    # 6. Renotify intervals schedule
    assert get_next_renotify_interval(0) == 300
    assert get_next_renotify_interval(1) == 900
    assert get_next_renotify_interval(2) == 3600
    assert get_next_renotify_interval(3) is None

    # 7. SLA breach detection
    sla1 = check_approval_sla(opened_at=t0, attempt_count=0, now=t0 + 100)
    assert sla1["sla_breached"] is False
    assert sla1["next_renotify_delay_sec"] == 300

    sla_exhausted = check_approval_sla(opened_at=t0, attempt_count=3, now=t0 + 4000)
    assert sla_exhausted["sla_breached"] is True
    assert sla_exhausted["should_escalate_po"] is True

    print("ALL SHADOW APPROVAL TESTS PASSED")

if __name__ == "__main__":
    run_tests()
