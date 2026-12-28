"""Fase 3 shadow loop and progress signature detector (isolated staging).

Pure shadow implementation:
- Implements Spec 7.2 signature computation:
  hash(tool, normalized_command, cwd, error_class, first_200_chars_normalized_output)
- Implements Spec 7.4 detection rules:
  1) Identical action + identical error without state change (threshold default 3)
  2) Identical action + identical observation (threshold default 4)
  3) Ping-pong between 2 pairs (threshold 6 steps)
  4) Edit then revert cycle (2 cycles)
  5) Consecutive ticks requirement (default 3) before flagging incident
  6) allow_polling exemption
- Purely shadow: outputs structured evaluation without modifying production or enforcing.
"""

import hashlib
import json
import re
from typing import Any, Dict, List, Optional, Set, Tuple


def normalize_string(s: Optional[str]) -> str:
    """Normalize string by removing timestamps, hex/UUIDs, PIDs, temp paths, extra whitespace."""
    if not s:
        return ""
    # Remove ISO timestamps / date strings
    s = re.sub(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?", " ", s)
    # Remove hex hashes / UUIDs (8+ hex chars)
    s = re.sub(r"\b[0-9a-fA-F]{8,}\b", "HEX", s)
    # Remove explicit temp paths /tmp/... or similar
    s = re.sub(r"/tmp/[^\s]+", "/tmp/TEMPFILE", s)
    # Remove PIDs (e.g. pid 12345 or PID=12345)
    s = re.sub(r"\b(?:pid|PID)[=:\s]*\d+\b", "PID", s)
    # Normalize multiple whitespace
    s = re.sub(r"\s+", " ", s).strip()
    return s


def compute_signature(
    tool: str,
    command: Optional[str] = None,
    cwd: Optional[str] = None,
    error_class: Optional[str] = None,
    output: Optional[str] = None,
) -> str:
    """
    Spec 7.2:
    sig = hash(tool, command ternormalisasi, cwd, kelas error, 200 karakter pertama output ternormalisasi).
    """
    tool_norm = (tool or "").strip().lower()
    cmd_norm = normalize_string(command)
    cwd_norm = (cwd or "").strip()
    err_norm = (error_class or "").strip().lower()
    out_norm = normalize_string(output)[:200]

    raw = f"{tool_norm}|{cmd_norm}|{cwd_norm}|{err_norm}|{out_norm}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def evaluate_event_stream(
    events: List[Dict[str, Any]],
    allow_polling_tools: Optional[Set[str]] = None,
    loop_error_threshold: int = 3,
    loop_obs_threshold: int = 4,
    ping_pong_threshold: int = 6,
    revert_threshold: int = 2,
) -> Dict[str, Any]:
    """
    Evaluate recent events for Spec 7.4 loop patterns:
    - Identical action + error
    - Identical action + observation
    - 2-pair oscillation (A -> B -> A -> B...)
    - Edit -> revert cycle (e.g., diff_hash A -> B -> A -> B)
    """
    allow_polling = allow_polling_tools or {"web_search", "session_search", "process"}

    if not events:
        return {
            "loop_detected": False,
            "pattern": None,
            "count": 0,
            "signature": None,
            "steer_needed": False,
        }

    # Filter out polling tools if exempted
    active_events = [
        e for e in events if e.get("tool") not in allow_polling
    ]

    if len(active_events) < 2:
        return {
            "loop_detected": False,
            "pattern": None,
            "count": len(active_events),
            "signature": None,
            "steer_needed": False,
        }

    # 1. Check identical action + error streak from tail
    last_event = active_events[-1]
    last_sig = last_event.get("sig")
    last_ok = last_event.get("ok", 1)

    sig_streak = 0
    for e in reversed(active_events):
        if e.get("sig") == last_sig:
            sig_streak += 1
        else:
            break

    # Error repeat loop
    if last_ok == 0 and sig_streak >= loop_error_threshold:
        return {
            "loop_detected": True,
            "pattern": "identical_action_error",
            "count": sig_streak,
            "signature": last_sig,
            "steer_needed": True,
            "rule": "loop_block",
        }

    # Observation repeat loop (even if ok)
    if sig_streak >= loop_obs_threshold:
        return {
            "loop_detected": True,
            "pattern": "identical_action_obs",
            "count": sig_streak,
            "signature": last_sig,
            "steer_needed": True,
            "rule": "loop_block",
        }

    # 2. Check 2-pair oscillation (A B A B A B...)
    if len(active_events) >= ping_pong_threshold:
        tail = active_events[-ping_pong_threshold:]
        sigs = [e.get("sig") for e in tail]
        if len(set(sigs)) == 2 and sigs[0] == sigs[2] == sigs[4] and sigs[1] == sigs[3] == sigs[5]:
            return {
                "loop_detected": True,
                "pattern": "ping_pong_oscillation",
                "count": ping_pong_threshold,
                "signatures": [sigs[0], sigs[1]],
                "steer_needed": True,
                "rule": "loop_block",
            }

    # 3. Check edit -> revert cycle via diff_hash if provided
    diff_hashes = [e.get("diff_hash") for e in active_events if e.get("diff_hash")]
    if len(diff_hashes) >= 4:
        # e.g. H1 -> H2 -> H1 -> H2
        tail_diffs = diff_hashes[-4:]
        if tail_diffs[0] == tail_diffs[2] and tail_diffs[1] == tail_diffs[3] and tail_diffs[0] != tail_diffs[1]:
            return {
                "loop_detected": True,
                "pattern": "edit_revert_cycle",
                "count": 2,
                "steer_needed": True,
                "rule": "loop_block",
            }

    return {
        "loop_detected": False,
        "pattern": None,
        "count": sig_streak,
        "signature": last_sig,
        "steer_needed": False,
    }


def evaluate_consecutive_ticks(
    history: List[bool],
    failure_threshold: int = 3,
) -> bool:
    """
    Spec 7.4:
    Vonis hanya setelah consecutive_ticks (default 3) putaran berturut-turut
    melampaui ambang. Satu putaran tidak cukup.
    """
    if len(history) < failure_threshold:
        return False
    return all(history[-failure_threshold:])
