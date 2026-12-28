"""Fase 3 shadow journal and idempotency evaluator (isolated staging).

Spec v3.4 §5.4, §16.4 (Idempotensi: intent -> confirm/abort) and §24 (Test 15: crash handling).
- Pure shadow implementation:
  - Table journal schema: id, ts, epoch, actor, key, phase, type, lease_id, payload_json, UNIQUE(key, phase)
  - Enforces phase transitions: intent -> confirm, intent -> abort.
  - Prevents double execution or conflicting phases.
  - Checks idempotency: if an external effect (e.g. commit trailer, remote ref) already confirmed, skips retry.
  - Pure isolated staging, zero modifications to production DB or configs.
"""

import json
import sqlite3
import time
from typing import Dict, Any, Optional, Tuple, List


JOURNAL_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS journal (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    epoch INTEGER NOT NULL,
    actor TEXT NOT NULL,
    key TEXT NOT NULL,
    phase TEXT NOT NULL CHECK(phase IN('intent', 'confirm', 'abort')),
    type TEXT NOT NULL,
    lease_id TEXT,
    payload_json TEXT,
    UNIQUE(key, phase)
);
"""

VALID_PHASES = {'intent', 'confirm', 'abort'}


def init_journal_db(db_path: str):
    """Initialize journal table in isolated DB."""
    with sqlite3.connect(db_path, timeout=1.0) as conn:
        conn.execute(JOURNAL_SCHEMA_SQL)
        conn.commit()


def record_journal_entry(
    db_path: str,
    epoch: int,
    actor: str,
    key: str,
    phase: str,
    entry_type: str,
    lease_id: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
    now: Optional[float] = None
) -> Tuple[bool, str]:
    """
    Record an intent, confirm, or abort entry in journal table.
    Enforces idempotency and valid phase transition.
    Returns: (success: bool, message: str)
    """
    if phase not in VALID_PHASES:
        return False, f"Invalid phase: {phase}"

    now = time.time() if now is None else now
    payload_str = json.dumps(payload) if isinstance(payload, (dict, list)) else (payload or "{}")

    with sqlite3.connect(db_path, timeout=1.0) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        # Check existing entries for key
        existing = cur.execute(
            "SELECT phase FROM journal WHERE key = ?",
            (key,)
        ).fetchall()
        existing_phases = {row['phase'] for row in existing}

        if phase in existing_phases:
            # Idempotent replay: already recorded
            return True, f"Idempotent: {phase} already recorded for key {key}"

        if phase == 'confirm':
            if 'intent' not in existing_phases:
                return False, f"Cannot confirm without prior intent for key {key}"
            if 'abort' in existing_phases:
                return False, f"Cannot confirm aborted transaction for key {key}"

        elif phase == 'abort':
            if 'intent' not in existing_phases:
                return False, f"Cannot abort without prior intent for key {key}"
            if 'confirm' in existing_phases:
                return False, f"Cannot abort already confirmed transaction for key {key}"

        try:
            cur.execute(
                """
                INSERT INTO journal(ts, epoch, actor, key, phase, type, lease_id, payload_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (now, epoch, actor, key, phase, entry_type, lease_id, payload_str)
            )
            conn.commit()
            return True, f"Recorded {phase} for {key}"
        except sqlite3.IntegrityError as e:
            return False, f"Integrity error: {e}"


def check_transaction_status(db_path: str, key: str) -> Dict[str, Any]:
    """
    Check journal transaction state for a given key.
    Returns: status in ('none', 'in_flight', 'confirmed', 'aborted')
    """
    with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=1.0) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        rows = cur.execute(
            "SELECT phase, ts, epoch, actor, type, payload_json FROM journal WHERE key = ? ORDER BY ts ASC",
            (key,)
        ).fetchall()

        if not rows:
            return {'key': key, 'status': 'none', 'phases': []}

        phases = [r['phase'] for r in rows]
        if 'confirm' in phases:
            status = 'confirmed'
        elif 'abort' in phases:
            status = 'aborted'
        elif 'intent' in phases:
            status = 'in_flight'
        else:
            status = 'unknown'

        return {
            'key': key,
            'status': status,
            'phases': phases,
            'history': [dict(r) for r in rows]
        }


def verify_idempotent_execution(
    db_path: str,
    key: str,
    effect_verifier_fn: Optional[Any] = None
) -> Dict[str, Any]:
    """
    Spec 16.4: Before retrying commit/push/external action, check journal and real external effect.
    effect_verifier_fn: optional callable () -> bool (e.g. check trailer in git log or remote ref).
    Returns: recommendation ('execute', 'skip_confirmed', 'reconcile_abort', 'resume_in_flight')
    """
    tx = check_transaction_status(db_path, key)
    status = tx['status']

    if status == 'confirmed':
        return {
            'key': key,
            'status': status,
            'recommendation': 'skip_confirmed',
            'reason': 'Transaction already confirmed in journal'
        }

    # If external effect already exists on crash recovery, auto-confirm
    if effect_verifier_fn is not None:
        try:
            effect_present = effect_verifier_fn()
        except Exception as e:
            effect_present = False

        if effect_present:
            return {
                'key': key,
                'status': 'external_effect_detected',
                'recommendation': 'confirm_and_skip',
                'reason': 'External effect already materialized on disk/git; recover by recording confirm'
            }

    if status == 'in_flight':
        return {
            'key': key,
            'status': status,
            'recommendation': 'resume_or_abort',
            'reason': 'Prior intent exists without confirmation or detected effect'
        }

    if status == 'aborted':
        return {
            'key': key,
            'status': status,
            'recommendation': 'renegotiate_new_key',
            'reason': 'Prior transaction was aborted; must use fresh key'
        }

    return {
        'key': key,
        'status': 'none',
        'recommendation': 'execute_intent',
        'reason': 'No prior attempt recorded'
    }
