"""Fase 3 shadow deadman switch logic (isolated staging).

Spec v3.4 §16.6 / §20 (Fase 3):
- Checks heartbeat file mtime or heartbeat table ts.
- Threshold: deadman.max_heartbeat_age_sec (default 240s = 4x tick 60s).
- Triggers alert when age > threshold.
- Formats direct PO notification according to §16.6:
  subject: "[WATCHDOG MATI]"
  content: Gejala/Sebab/Runbook
- Supports simulation mode without invoking external Hermes/system transports.
- Records degraded mode transition when alert fires.
"""

import os
import time
from pathlib import Path

DEFAULT_MAX_HEARTBEAT_AGE_SEC = 240.0

def check_heartbeat_age(heartbeat_source, now=None):
    """
    Check heartbeat age in seconds.
    heartbeat_source can be:
    - Path or str: path to heartbeat file (checks os.path.getmtime)
    - float/int: raw unix timestamp of last heartbeat
    Returns (age_sec: float, exists: bool)
    """
    now = time.time() if now is None else float(now)
    if isinstance(heartbeat_source, (int, float)):
        ts = float(heartbeat_source)
        return max(0.0, now - ts), True

    hb_path = Path(heartbeat_source)
    if not hb_path.exists():
        return float('inf'), False

    try:
        mtime = hb_path.stat().st_mtime
        return max(0.0, now - mtime), True
    except OSError:
        return float('inf'), False

def evaluate_deadman_state(
    heartbeat_source,
    max_heartbeat_age_sec=DEFAULT_MAX_HEARTBEAT_AGE_SEC,
    now=None
):
    """
    Evaluate dead-man switch status.
    Returns:
    {
      'status': 'HEALTHY' | 'STALE' | 'MISSING',
      'age_sec': float,
      'threshold_sec': float,
      'alert_needed': bool,
      'degraded_mode': bool,
      'notification': dict | None
    }
    """
    now = time.time() if now is None else float(now)
    age_sec, exists = check_heartbeat_age(heartbeat_source, now=now)

    if not exists:
        status = 'MISSING'
        alert_needed = True
        degraded = True
    elif age_sec > max_heartbeat_age_sec:
        status = 'STALE'
        alert_needed = True
        degraded = True
    else:
        status = 'HEALTHY'
        alert_needed = False
        degraded = False

    notification = None
    if alert_needed:
        gejala = f"Heartbeat tick mati atau tidak terdeteksi (umur {age_sec:.1f}s > {max_heartbeat_age_sec}s)" if exists else "Berkas heartbeat watchdog tidak ditemukan"
        notification = {
            'subject': "[WATCHDOG MATI]",
            'target': 'po',
            'gejala': gejala,
            'sebab': "wd_tick cron tidak berjalan atau mengalami kegagalan proses",
            'runbook': "Periksa status timer cron, log wd_tick, atau jalankan wdctl status --brief",
            'formatted': (
                f"[WATCHDOG MATI]\n"
                f"Gejala : {gejala}\n"
                f"Sebab  : wd_tick cron tidak berjalan atau mengalami kegagalan proses\n"
                f"Runbook: Periksa status timer cron, log wd_tick, atau jalankan wdctl status --brief"
            )
        }

    return {
        'status': status,
        'age_sec': age_sec,
        'threshold_sec': float(max_heartbeat_age_sec),
        'alert_needed': alert_needed,
        'degraded_mode': degraded,
        'notification': notification
    }

def run_shadow_deadman_cycle(
    heartbeat_source,
    max_heartbeat_age_sec=DEFAULT_MAX_HEARTBEAT_AGE_SEC,
    now=None,
    notifier_fn=None
):
    """
    Execute deadman cycle in isolated staging.
    notifier_fn: optional callable (notification_dict) -> (ok: bool, err: str|None)
    """
    eval_result = evaluate_deadman_state(
        heartbeat_source,
        max_heartbeat_age_sec=max_heartbeat_age_sec,
        now=now
    )
    sent = False
    send_error = None

    if eval_result['alert_needed'] and notifier_fn:
        try:
            sent, send_error = notifier_fn(eval_result['notification'])
        except Exception as e:
            sent = False
            send_error = str(e)

    eval_result['notification_sent'] = sent
    eval_result['send_error'] = send_error
    return eval_result
