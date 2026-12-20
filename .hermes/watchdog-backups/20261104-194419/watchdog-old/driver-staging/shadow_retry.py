"""Shadow Retry and Provider Error Handler (Spec Section 8, Section 24 Acceptance Test 26).

Implements retry with backoff for transient provider/network errors:
- HTTP 408 (Request Timeout), HTTP 429 (Rate Limit), HTTP 5xx (Server Errors), Connection Reset / Network Drops.
- Classifies as Class S (Systemic), NOT a worker stall or failure.
- Crucial invariant: Transient provider errors DO NOT decrement worker steer/iteration budget.
- Automatic retry up to max_retries (default 3) with exponential backoff.
- If retries exhausted: marks as Class S incident DISPATCH_PAUSED / PAUSE_DISPATCH, never worker quarantine/blame.
"""

from typing import Dict, Any, List, Optional
import time

DEFAULT_RETRY_CONFIG = {
    "max_retries": 3,
    "initial_backoff_sec": 2.0,
    "backoff_multiplier": 2.0,
    "max_backoff_sec": 60.0,
    "transient_error_patterns": [
        "429", "rate limit", "too many requests",
        "500", "502", "503", "504", "bad gateway", "service unavailable", "gateway timeout",
        "408", "request timeout",
        "connection reset", "connection refused", "econnreset", "network unreachable",
        "remote end closed connection", "broken pipe"
    ]
}


def is_transient_provider_error(error_str: str, config: Optional[Dict[str, Any]] = None) -> bool:
    """Check if an error string represents a transient provider or network failure."""
    if not error_str:
        return False
    cfg = dict(DEFAULT_RETRY_CONFIG)
    if config:
        cfg.update(config)

    err_lower = error_str.lower()
    for pattern in cfg["transient_error_patterns"]:
        if pattern in err_lower:
            return True
    return False


def handle_provider_retry(
    task_id: str,
    lease_id: str,
    error_str: str,
    retry_count: int,
    worker_steer_budget_used: int,
    config: Optional[Dict[str, Any]] = None,
    now: Optional[float] = None
) -> Dict[str, Any]:
    """
    Evaluate provider error and handle retry.
    
    Invariants per Spec Section 8 & Section 24 Test 26:
    - Must be classified as Class S (Systemic).
    - Worker budget MUST NOT be consumed (steer_budget_deducted = 0).
    - Worker MUST NOT be quarantined or blamed.
    - If retry_count < max_retries: action is RETRY with exponential backoff.
    - If retry_count >= max_retries: action is PAUSE_DISPATCH (systemic outage).
    """
    cfg = dict(DEFAULT_RETRY_CONFIG)
    if config:
        cfg.update(config)

    current_ts = time.time() if now is None else now
    is_transient = is_transient_provider_error(error_str, cfg)

    if not is_transient:
        return {
            "is_transient": False,
            "action": "NON_PROVIDER_ERROR",
            "class": "A",
            "worker_budget_deducted": 0,
            "can_retry": False,
            "recommended_state": "RUNNING",
            "details": {"error": error_str}
        }

    # Transient provider error is confirmed Class S
    if retry_count < cfg["max_retries"]:
        backoff_sec = min(
            cfg["initial_backoff_sec"] * (cfg["backoff_multiplier"] ** retry_count),
            cfg["max_backoff_sec"]
        )
        return {
            "is_transient": True,
            "class": "S",
            "action": "RETRY_WITH_BACKOFF",
            "retry_count": retry_count + 1,
            "backoff_sec": backoff_sec,
            "worker_budget_deducted": 0,  # Invariant: 0 penalty to worker budget
            "worker_steer_budget_remaining": worker_steer_budget_used,  # preserved intact
            "can_retry": True,
            "recommended_state": "RUNNING",  # Keep lease running, retry attempt scheduled
            "details": {
                "error": error_str,
                "retry_attempt": retry_count + 1,
                "max_retries": cfg["max_retries"],
                "backoff_sec": backoff_sec,
                "timestamp": current_ts
            }
        }
    else:
        # Retries exhausted -> Systemic failure (Class S), pause dispatch
        return {
            "is_transient": True,
            "class": "S",
            "action": "PAUSE_DISPATCH",
            "retry_count": retry_count,
            "backoff_sec": 0,
            "worker_budget_deducted": 0,  # Still 0 penalty to worker budget
            "worker_steer_budget_remaining": worker_steer_budget_used,
            "can_retry": False,
            "recommended_state": "DISPATCH_PAUSED",  # Systemic pause
            "details": {
                "error": error_str,
                "reason": "PROVIDER_RETRIES_EXHAUSTED",
                "max_retries": cfg["max_retries"],
                "timestamp": current_ts
            }
        }
