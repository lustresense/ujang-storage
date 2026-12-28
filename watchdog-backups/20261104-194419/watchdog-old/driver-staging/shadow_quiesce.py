"""Fase 3 shadow quiescence evaluator (staging/isolated).

Evaluates the 5 quiescence levels defined in Section 11.3:
Level 1: Stop requested (stop intent recorded)
Level 2: Worker loop stopped (not in active delegations, no new tool events in stable window)
Level 3: No live processes in worktree (zero processes with cwd/fd in worktree, no open lease ports)
Level 4: Filesystem quiet (diff_hash stable over stable_window_sec, no index.lock, no forward mtime)
Level 5: External side-effects verified (all intent confirmed, git trailers match, no untracked push)

Redispatch gate requires Levels 3 + 4 + 5 to be green.
Any unknown or probe failure forces QUARANTINED state.
Does NOT execute pkill or killall. Pure shadow analysis.
"""

import hashlib
import json
import os
import time
from pathlib import Path


def evaluate_quiescence_levels(
    lease_id,
    stop_intent_recorded=False,
    active_in_delegations=False,
    recent_events_count=0,
    open_pids_in_worktree=None,
    listening_ports=None,
    probe_failed=False,
    diff_hash_stable=False,
    index_lock_present=False,
    mtime_advancing=False,
    unconfirmed_intents=0,
    git_trailers_match=True,
    untracked_pushes=0,
):
    """Evaluate Section 11.3 levels 1-5 and produce a quiescence report and lease state."""
    open_pids_in_worktree = open_pids_in_worktree or []
    listening_ports = listening_ports or []

    # Level 1: Stop requested
    l1_pass = bool(stop_intent_recorded)

    # Level 2: Worker loop stopped
    l2_pass = (not active_in_delegations) and (recent_events_count == 0)

    # Level 3: No live processes in worktree
    if probe_failed:
        l3_pass = False
        l3_status = "unknown_probe_failure"
    elif len(open_pids_in_worktree) == 0 and len(listening_ports) == 0:
        l3_pass = True
        l3_status = "clean"
    else:
        l3_pass = False
        l3_status = f"active_pids={len(open_pids_in_worktree)}_ports={len(listening_ports)}"

    # Level 4: Filesystem quiet
    l4_pass = bool(diff_hash_stable and not index_lock_present and not mtime_advancing)

    # Level 5: External side-effects known
    l5_pass = bool((unconfirmed_intents == 0) and git_trailers_match and (untracked_pushes == 0))

    # Gate decision (Section 11.3: redispatch = 3 + 4 + 5 green)
    gate_passed = l3_pass and l4_pass and l5_pass

    if probe_failed or l3_status == "unknown_probe_failure":
        state = "QUARANTINED"
        reason = "probe_failed_or_unknown_state"
    elif gate_passed and l2_pass:
        state = "QUIESCED"
        reason = "all_levels_passed"
    elif not gate_passed:
        state = "QUARANTINED"
        reason = "quiescence_gate_failed"
    else:
        state = "STOPPING"
        reason = "waiting_for_quiescence"

    return {
        "lease_id": lease_id,
        "state": state,
        "reason": reason,
        "gate_passed": gate_passed,
        "levels": {
            "l1_stop_requested": l1_pass,
            "l2_loop_stopped": l2_pass,
            "l3_no_processes": l3_pass,
            "l3_detail": l3_status,
            "l4_fs_quiet": l4_pass,
            "l5_side_effects_known": l5_pass,
        },
    }
