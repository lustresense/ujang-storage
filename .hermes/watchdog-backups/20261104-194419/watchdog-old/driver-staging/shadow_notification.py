"""Fase 3 shadow notification formatter, rate limiter, and digest aggregator (staging/isolated).

Pure shadow implementation per spec Section 17 and Section 24 (Test 20):
- Formats PO notifications: Gejala (what & since when), Sebab, Runbook action
- Classifies urgency: 6 specific human-decision triggers vs digest candidates
- Rate limiter: enforces max_per_hour per sliding window, prevents notification storms
- Digest aggregator: consolidates throttled or non-urgent notifications
- Shadow mode: pure functional formatting and queue evaluation without invoking hermes send or external network.
"""

import time
from typing import Dict, List, Optional, Tuple, Any

URGENT_TRIGGERS = {
    'approval_sla_exceeded',
    'destructive_permission_needed',
    'quarantine_unknown_side_effects',
    'circuit_breaker_active',
    'monitor_dead',
    'verification_failed_twice',
    'promotion_to_main',
}

def is_urgent_trigger(trigger_code: str) -> bool:
    """Check if trigger requires immediate PO human decision per spec Section 17."""
    return trigger_code in URGENT_TRIGGERS

def format_po_notification(
    symptom: str,
    duration_sec: float,
    cause: str,
    runbook_action: str,
    incident_key: Optional[str] = None
) -> str:
    """
    Format notification string per Section 17:
    Gejala (apa yang terhambat dan sejak kapan), sebab dan runbook sebagai konteks.
    """
    dur_str = f"{int(duration_sec)}s" if duration_sec < 60 else f"{int(duration_sec // 60)}m {int(duration_sec % 60)}s"
    lines = [
        "[WATCHDOG PO ALERT]",
        f"Gejala: {symptom} (durasi: {dur_str})",
        f"Sebab: {cause}",
        f"Runbook: {runbook_action}",
    ]
    if incident_key:
        lines.append(f"Kunci: {incident_key}")
    return "\n".join(lines)

class ShadowNotificationRateLimiter:
    """Sliding-window rate limiter per Section 17 & Section 24 Test 20."""

    def __init__(self, max_per_hour: int = 6, window_sec: float = 3600.0):
        self.max_per_hour = max_per_hour
        self.window_sec = window_sec
        self.history: List[float] = []

    def check_and_record(self, now: Optional[float] = None) -> Tuple[bool, int]:
        """
        Check if notification is allowed under rate limit.
        Returns: (allowed: bool, current_window_count: int)
        """
        now = time.time() if now is None else now
        cutoff = now - self.window_sec
        # Prune old records
        self.history = [t for t in self.history if t >= cutoff]
        if len(self.history) < self.max_per_hour:
            self.history.append(now)
            return True, len(self.history)
        return False, len(self.history)

def build_digest(items: List[Dict[str, Any]], title: str = "WATCHDOG DIGEST") -> str:
    """Consolidate multiple non-urgent or rate-throttled notifications into a digest."""
    if not items:
        return ""
    lines = [f"[{title}] Total: {len(items)}"]
    for i, it in enumerate(items, 1):
        key = it.get('incident_key', 'unknown')
        sym = it.get('symptom', 'n/a')
        lines.append(f"{i}. [{key}] {sym}")
    return "\n".join(lines)
