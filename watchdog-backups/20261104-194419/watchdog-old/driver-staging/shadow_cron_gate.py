"""Shadow pre-script cron continuation gate evaluator according to Spec v3.4 Section 18.1.

Spec Section 18.1 butir 4:
Desain pengganti untuk job continuation milik Ujang sendiri:
Job continuation diberi pra-skrip gate yang mencetak `{"wakeAgent": false}` bila salah satu benar:
1. `meta.hold == 1` (HOLD_FOR_PO aktif, Section 18.2)
2. `ready_set` kosong (tidak ada task yang siap dispatch)
3. Ada sesi orkestrator lain yang aktif (event `tool` dari sesi non-child dalam 5 menit terakhir / 300 detik)
4. Lock sedang dipegang (mis. active orchestration lock / lease mutex)

Jika tidak ada kondisi pencegah di atas, job diizinkan membangunkan agent (`{"wakeAgent": true}`).
"""

from typing import Dict, List, Optional, Any
import time


def evaluate_cron_gate(
    hold: bool,
    ready_set_count: int,
    recent_tool_events: List[Dict[str, Any]],
    current_session_id: Optional[str] = None,
    orchestrator_session_id: Optional[str] = None,
    lock_held: bool = False,
    now_ts: Optional[float] = None,
    activity_window_sec: float = 300.0,
) -> Dict[str, Any]:
    """Evaluate whether a continuation cron job should wake the agent or stay silent.

    Returns:
        {
            "wakeAgent": bool,
            "reason": str,
            "suppressed": bool,
            "matched_condition": Optional[str]
        }
    """
    if now_ts is None:
        now_ts = time.time()

    # Condition 1: HOLD_FOR_PO
    if hold:
        return {
            "wakeAgent": False,
            "suppressed": True,
            "matched_condition": "HOLD_FOR_PO",
            "reason": "HOLD_FOR_PO aktif: menunggu mandat PO. Agent tidak dibangunkan."
        }

    # Condition 2: ready-set kosong
    if ready_set_count <= 0:
        return {
            "wakeAgent": False,
            "suppressed": True,
            "matched_condition": "EMPTY_READY_SET",
            "reason": "Ready-set kosong: tidak ada task independen siap dispatch."
        }

    # Condition 4: lock sedang dipegang
    if lock_held:
        return {
            "wakeAgent": False,
            "suppressed": True,
            "matched_condition": "LOCK_HELD",
            "reason": "Lock orchestrator/dispatch sedang dipegang proses lain."
        }

    # Condition 3: ada sesi orkestrator lain yang aktif (event tool non-child dalam activity_window_sec)
    for ev in recent_tool_events:
        ev_ts = ev.get("timestamp", 0)
        if now_ts - ev_ts <= activity_window_sec:
            is_child = ev.get("is_child", False)
            ev_session = ev.get("session_id")
            # If it's a non-child session and differs from current_session_id
            if not is_child and ev_session:
                if current_session_id and ev_session != current_session_id:
                    return {
                        "wakeAgent": False,
                        "suppressed": True,
                        "matched_condition": "ACTIVE_OTHER_ORCHESTRATOR",
                        "reason": f"Sesi orkestrator aktif lain terdeteksi ({ev_session}) dalam {activity_window_sec}s terakhir."
                    }
                elif not current_session_id and orchestrator_session_id and ev_session == orchestrator_session_id:
                    # Generic check when current_session_id is not yet set
                    return {
                        "wakeAgent": False,
                        "suppressed": True,
                        "matched_condition": "ACTIVE_ORCHESTRATOR_RUNNING",
                        "reason": f"Sesi orkestrator utama ({ev_session}) sedang aktif."
                    }

    return {
        "wakeAgent": True,
        "suppressed": False,
        "matched_condition": None,
        "reason": "Gate lolos: ready-set tersedia, tidak ada hold/lock/sesi konflik."
    }
