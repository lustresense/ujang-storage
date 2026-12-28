"""Shadow Steer Protocol (Spec Section 10 & Section 24 Acceptance Test 21).

Tracks steer budgeting, missed_steer detection, ack-window tracking,
and escalation triggers without applying active steering in shadow mode.
"""

from typing import Dict, Any, Optional

DEFAULT_STEER_CONFIG = {
    "template_per_incident": 1,
    "specific_per_task": 2,
    "ack_window_iters": 6,
    "ack_window_sec": 600
}


def evaluate_steer_state(
    task_id: str,
    incident_type: str,
    steer_history: list,
    current_iter: int,
    current_ts: float,
    last_checkpoint_ts: Optional[float] = None,
    last_progress_iter: Optional[int] = None,
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Evaluate steer budget, ack window, missed_steer and next escalation action.
    
    spec:
    - template_per_incident: 1
    - specific_per_task: 2
    - ack_window_iters: 6
    - ack_window_sec: 600
    - Ack = behavioral change (real progress or new checkpoint referencing steer).
    - If window expires without ack: record missed_steer and escalate.
    """
    cfg = dict(DEFAULT_STEER_CONFIG)
    if config:
        cfg.update(config)

    total_steers = len(steer_history)
    incident_steers = sum(1 for s in steer_history if s.get("incident_type") == incident_type)
    
    # Check if currently waiting for ack on the last steer
    if steer_history:
        last_steer = steer_history[-1]
        steer_iter = last_steer.get("iter", 0)
        steer_ts = last_steer.get("ts", 0.0)
        
        iter_elapsed = current_iter - steer_iter
        sec_elapsed = current_ts - steer_ts
        
        has_behavior_ack = False
        if last_checkpoint_ts is not None and last_checkpoint_ts > steer_ts:
            has_behavior_ack = True
        if last_progress_iter is not None and last_progress_iter > steer_iter:
            has_behavior_ack = True
            
        if not has_behavior_ack:
            window_expired = (
                iter_elapsed >= cfg["ack_window_iters"] or
                sec_elapsed >= cfg["ack_window_sec"]
            )
            if window_expired:
                # Missed steer detected! Escalate to Tier 3 Takeover
                return {
                    "action": "ESCALATE_TIER3",
                    "reason": "MISSED_STEER_ACK_EXPIRED",
                    "missed_steer": True,
                    "incident_type": incident_type,
                    "steer_budget_exhausted": False,
                    "details": {
                        "iter_elapsed": iter_elapsed,
                        "sec_elapsed": sec_elapsed,
                        "ack_window_iters": cfg["ack_window_iters"],
                        "ack_window_sec": cfg["ack_window_sec"]
                    }
                }
            else:
                # Still within ack window, do not spam new steer
                return {
                    "action": "WAIT_ACK",
                    "reason": "IN_STEER_ACK_WINDOW",
                    "missed_steer": False,
                    "incident_type": incident_type,
                    "steer_budget_exhausted": False,
                    "details": {
                        "iter_remaining": max(0, cfg["ack_window_iters"] - iter_elapsed),
                        "sec_remaining": max(0.0, cfg["ack_window_sec"] - sec_elapsed)
                    }
                }

    # Check budget
    if incident_steers >= cfg["template_per_incident"] and total_steers >= (cfg["template_per_incident"] + cfg["specific_per_task"]):
        return {
            "action": "ESCALATE_TIER3",
            "reason": "STEER_BUDGET_EXHAUSTED",
            "missed_steer": False,
            "incident_type": incident_type,
            "steer_budget_exhausted": True,
            "details": {
                "total_steers": total_steers,
                "incident_steers": incident_steers,
                "max_specific": cfg["specific_per_task"]
            }
        }

    # Can issue steer
    steer_kind = "template" if incident_steers < cfg["template_per_incident"] else "specific"
    return {
        "action": "CAN_STEER",
        "steer_kind": steer_kind,
        "missed_steer": False,
        "incident_type": incident_type,
        "steer_budget_exhausted": False,
        "details": {
            "total_steers": total_steers,
            "incident_steers": incident_steers,
            "steers_remaining": (cfg["template_per_incident"] + cfg["specific_per_task"]) - total_steers
        }
    }
