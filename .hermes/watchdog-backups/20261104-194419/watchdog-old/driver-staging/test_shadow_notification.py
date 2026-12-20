"""Isolated test suite for shadow_notification module (Fase 3 shadow).

Validates:
1. Urgent trigger detection vs non-urgent triggers (Section 17)
2. Gejala/Sebab/Runbook PO notification format
3. Rate limiter window enforcement (max_per_hour, Test 20 storm mitigation)
4. Digest consolidation for throttled/secondary notifications
"""

import time
from shadow_notification import (
    is_urgent_trigger,
    format_po_notification,
    ShadowNotificationRateLimiter,
    build_digest
)

def run_tests():
    # 1. Trigger urgency checks
    assert is_urgent_trigger('approval_sla_exceeded') is True
    assert is_urgent_trigger('circuit_breaker_active') is True
    assert is_urgent_trigger('routine_probe_heartbeat') is False

    # 2. Format checking
    msg = format_po_notification(
        symptom="Child worker loop terdeteksi pada 'npm test'",
        duration_sec=135.0,
        cause="Exit code 1 berulang 4 kali",
        runbook_action="Kirim steer template 10.2",
        incident_key="lease-99:loop"
    )
    assert "[WATCHDOG PO ALERT]" in msg
    assert "Gejala: Child worker loop terdeteksi pada 'npm test' (durasi: 2m 15s)" in msg
    assert "Sebab: Exit code 1 berulang 4 kali" in msg
    assert "Runbook: Kirim steer template 10.2" in msg
    assert "Kunci: lease-99:loop" in msg

    # 3. Rate limiter sliding window
    t0 = 1000.0
    limiter = ShadowNotificationRateLimiter(max_per_hour=3, window_sec=3600.0)
    ok1, c1 = limiter.check_and_record(now=t0)
    assert ok1 is True and c1 == 1

    ok2, c2 = limiter.check_and_record(now=t0 + 100)
    assert ok2 is True and c2 == 2

    ok3, c3 = limiter.check_and_record(now=t0 + 200)
    assert ok3 is True and c3 == 3

    # 4th in same hour must be throttled
    ok4, c4 = limiter.check_and_record(now=t0 + 300)
    assert ok4 is False and c4 == 3

    # Event storm: 50 calls in rapid succession must all be throttled
    throttled = 0
    for i in range(50):
        ok, _ = limiter.check_and_record(now=t0 + 400 + i)
        if not ok:
            throttled += 1
    assert throttled == 50, f"Expected 50 throttled, got {throttled}"

    # After 1 hour window passes, capacity frees up
    ok_future, _ = limiter.check_and_record(now=t0 + 3601.0)
    assert ok_future is True

    # 4. Digest consolidation
    items = [
        {'incident_key': 'lease-1:loop', 'symptom': 'looping test'},
        {'incident_key': 'lease-2:scope', 'symptom': 'writing outside lease'},
    ]
    digest = build_digest(items, title="TEST DIGEST")
    assert "[TEST DIGEST] Total: 2" in digest
    assert "1. [lease-1:loop] looping test" in digest
    assert "2. [lease-2:scope] writing outside lease" in digest

    print("ALL TESTS PASSED [MOCK/SYNTHETIC ISOLATED SANDBOX]")

if __name__ == '__main__':
    run_tests()
