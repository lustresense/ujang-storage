"""Fase 3 shadow incident context injector & wake-up helper (isolated staging).

Spec v3.4 §5.9 / §15.3 (W2 & W3):
- W2 (pre_llm_call injection): Builds concise open incident brief (<= 300 tokens / char capped).
  On first turn of a session with active leases, includes `wdctl reconcile` directive.
- W3 (plugin thread injector): Evaluates un-injected incidents needing Ujang decision.
  Simulates ctx.inject_message wake dispatch without live gateway mutations.
- Pure isolated shadow logic, mock-labeled tests, strictly no production side effects.
"""

import json
import sqlite3
import time

def format_incident_brief(db_path, first_turn=False, max_chars=1200):
    """
    Format concise brief of open incidents for pre_llm_call context injection (W2).
    Includes wdctl reconcile recommendation if first_turn is True and active leases exist.
    """
    with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=0.5) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        
        # Check active leases
        active_leases_count = 0
        try:
            row = cur.execute("SELECT COUNT(*) AS c FROM leases WHERE status IN ('ACTIVE', 'RUNNING')").fetchone()
            if row:
                active_leases_count = row['c']
        except Exception:
            pass

        # Query open incidents
        open_incidents = []
        try:
            rows = cur.execute(
                """
                SELECT id, incident_class, rule, lease_id, state, detail_json, created_at
                FROM incidents
                WHERE state IN ('OPEN', 'PENDING_DECISION')
                ORDER BY created_at ASC
                LIMIT 5
                """
            ).fetchall()
            open_incidents = [dict(r) for r in rows]
        except Exception:
            pass

    if not open_incidents and (not first_turn or active_leases_count == 0):
        return None

    lines = ["[WATCHDOG CONTEXT]"]
    if first_turn and active_leases_count > 0:
        lines.append(f"PERINGATAN: Ada {active_leases_count} lease aktif pada start sesi. Jalankan: wdctl reconcile")

    for inc in open_incidents:
        detail_txt = ""
        if inc.get('detail_json'):
            try:
                d = json.loads(inc['detail_json'])
                detail_txt = f" - {d.get('gejala', '') or d.get('reason', '')}"
            except Exception:
                detail_txt = f" - {inc['detail_json'][:80]}"
        lines.append(
            f"* Insiden #{inc['id']} [{inc['incident_class']}] {inc['rule']} (Lease: {inc.get('lease_id') or '-'}){detail_txt}"
        )

    brief = "\n".join(lines)
    if len(brief) > max_chars:
        brief = brief[:max_chars - 3] + "..."
    return brief

def get_pending_wake_incidents(db_path, limit=5):
    """
    Fetch incidents needing Ujang decision that haven't been injected yet (W3).
    """
    with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=0.5) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        try:
            rows = cur.execute(
                """
                SELECT id, incident_class, rule, lease_id, state, detail_json, created_at
                FROM incidents
                WHERE state = 'PENDING_DECISION'
                  AND (injected_at IS NULL OR injected_at = 0)
                ORDER BY created_at ASC
                LIMIT ?
                """,
                (limit,)
            ).fetchall()
            return [dict(r) for r in rows]
        except Exception:
            return []

def mark_incident_injected(db_path, incident_id, ok, injected_at=None):
    """
    Record wake injection timestamp or failure flag in DB.
    """
    injected_at = time.time() if injected_at is None else injected_at
    with sqlite3.connect(db_path, timeout=1.0) as conn:
        cur = conn.cursor()
        if ok:
            cur.execute(
                "UPDATE incidents SET injected_at = ? WHERE id = ?",
                (injected_at, incident_id)
            )
        else:
            cur.execute(
                "UPDATE incidents SET inject_error_at = ? WHERE id = ?",
                (injected_at, incident_id)
            )
        conn.commit()

def run_shadow_wake_cycle(db_path, session_key="mock_orch_session", inject_fn=None):
    """
    Cycle simulating W3 injector thread dispatch.
    inject_fn: optional callable (msg, session_key) -> bool
    """
    pending = get_pending_wake_incidents(db_path)
    if not pending:
        return {'processed': 0, 'injected': 0, 'failed': 0}

    injected_count = 0
    failed_count = 0
    for inc in pending:
        msg = f"[WATCHDOG WAKE] Keputusan dibutuhkan untuk Insiden #{inc['id']} [{inc['incident_class']} - {inc['rule']}]"
        ok = True
        if inject_fn is not None:
            ok = inject_fn(msg, session_key)
        
        mark_incident_injected(db_path, inc['id'], ok)
        if ok:
            injected_count += 1
        else:
            failed_count += 1

    return {'processed': len(pending), 'injected': injected_count, 'failed': failed_count}
