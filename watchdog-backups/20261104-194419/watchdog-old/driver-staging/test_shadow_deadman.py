"""Tests for shadow_deadman.py in isolated driver-staging."""

import tempfile
import time
from pathlib import Path
from shadow_deadman import (
    evaluate_deadman_state,
    run_shadow_deadman_cycle,
    DEFAULT_MAX_HEARTBEAT_AGE_SEC
)

def test_heartbeat_healthy():
    now = 1000.0
    # Heartbeat 30 seconds ago (age 30s <= 240s)
    res = evaluate_deadman_state(970.0, max_heartbeat_age_sec=240.0, now=now)
    assert res['status'] == 'HEALTHY'
    assert res['alert_needed'] is False
    assert res['degraded_mode'] is False
    assert res['age_sec'] == 30.0
    assert res['notification'] is None

def test_heartbeat_stale():
    now = 1000.0
    # Heartbeat 250s ago (> 240s)
    res = evaluate_deadman_state(750.0, max_heartbeat_age_sec=240.0, now=now)
    assert res['status'] == 'STALE'
    assert res['alert_needed'] is True
    assert res['degraded_mode'] is True
    assert res['age_sec'] == 250.0
    assert res['notification'] is not None
    assert res['notification']['subject'] == "[WATCHDOG MATI]"
    assert "umur 250.0s > 240.0s" in res['notification']['gejala']
    assert "wdctl status --brief" in res['notification']['runbook']

def test_heartbeat_file_source():
    with tempfile.TemporaryDirectory() as tmpdir:
        hb_file = Path(tmpdir) / "heartbeat"
        hb_file.touch()
        # Set mtime to 100s ago
        now = time.time()
        past = now - 100.0
        import os
        os.utime(hb_file, (past, past))

        res = evaluate_deadman_state(hb_file, max_heartbeat_age_sec=240.0, now=now)
        assert res['status'] == 'HEALTHY'
        assert abs(res['age_sec'] - 100.0) < 1.0

        # Now test when file is deleted / missing
        hb_file.unlink()
        res_missing = evaluate_deadman_state(hb_file, max_heartbeat_age_sec=240.0, now=now)
        assert res_missing['status'] == 'MISSING'
        assert res_missing['alert_needed'] is True
        assert res_missing['degraded_mode'] is True

def test_run_shadow_deadman_cycle():
    now = 1000.0
    notified = []

    def fake_notifier(notif):
        notified.append(notif)
        return True, None

    res = run_shadow_deadman_cycle(
        700.0, # 300s old
        max_heartbeat_age_sec=240.0,
        now=now,
        notifier_fn=fake_notifier
    )
    assert res['alert_needed'] is True
    assert res['notification_sent'] is True
    assert len(notified) == 1
    assert notified[0]['subject'] == "[WATCHDOG MATI]"

if __name__ == '__main__':
    test_heartbeat_healthy()
    test_heartbeat_stale()
    test_heartbeat_file_source()
    test_run_shadow_deadman_cycle()
    print("All deadman tests passed successfully.")
