"""Fase 3 shadow maintenance and circuit breaker evaluator (isolated staging).

Pure shadow implementation:
- Evaluates circuit breaker condition per Section 16.5:
  If >= tier3_count tasks escalate to Tier 3 within window_min, declare Class S and pause dispatch.
- Evaluates and simulates daily retention policy per Section 19.5:
  - events > 14 days
  - probes > 3 days
  - journal > 90 days
  - incidents > 90 days
- Shadow mode: can count candidate purge rows or execute in dry-run mode without risking production data.
"""

import sqlite3
import time
from pathlib import Path

DEFAULT_RETENTION_DAYS = {
    'events': 14,
    'probes': 3,
    'journal': 90,
    'incidents': 90,
}

def evaluate_circuit_breaker(db_path, tier3_threshold=3, window_minutes=30, now=None):
    """
    Check if >= tier3_threshold incidents escalated or Class S/Tier 3 within window_minutes.
    Returns: dict with tripped status, count, and recommendation.
    """
    now = time.time() if now is None else now
    window_sec = window_minutes * 60.0
    cutoff = now - window_sec

    with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=0.5) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        
        # Check escalated or Class S incidents in window
        rows = cur.execute("""
            SELECT incident_key, lease_id, class, rule, state, last_seen
            FROM incidents
            WHERE last_seen >= ? AND (state = 'ESCALATED' OR class = 'S')
        """, (cutoff,)).fetchall()
        
        tripped_count = len(rows)
        tripped = tripped_count >= tier3_threshold
        return {
            'tripped': tripped,
            'tripped_count': tripped_count,
            'threshold': tier3_threshold,
            'window_minutes': window_minutes,
            'incidents': [dict(r) for r in rows],
            'recommended_action': 'PAUSE_DISPATCH' if tripped else 'CONTINUE'
        }

def plan_retention_purge(db_path, retention_days=None, now=None):
    """
    Plan retention purge without mutating or deleting (dry run / shadow).
    Returns counts of candidate rows to purge per table.
    """
    now = time.time() if now is None else now
    ret_days = dict(DEFAULT_RETENTION_DAYS)
    if retention_days:
        ret_days.update(retention_days)

    candidates = {}
    with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=0.5) as conn:
        cur = conn.cursor()
        
        # 1. events
        cutoff_events = now - (ret_days['events'] * 86400.0)
        c_events = cur.execute("SELECT COUNT(*) FROM events WHERE ts < ?", (cutoff_events,)).fetchone()[0]
        candidates['events'] = {'count': c_events, 'cutoff_ts': cutoff_events, 'days': ret_days['events']}

        # 2. probes
        cutoff_probes = now - (ret_days['probes'] * 86400.0)
        c_probes = cur.execute("SELECT COUNT(*) FROM probes WHERE ts < ?", (cutoff_probes,)).fetchone()[0]
        candidates['probes'] = {'count': c_probes, 'cutoff_ts': cutoff_probes, 'days': ret_days['probes']}

        # 3. journal
        cutoff_journal = now - (ret_days['journal'] * 86400.0)
        c_journal = cur.execute("SELECT COUNT(*) FROM journal WHERE ts < ?", (cutoff_journal,)).fetchone()[0]
        candidates['journal'] = {'count': c_journal, 'cutoff_ts': cutoff_journal, 'days': ret_days['journal']}

        # 4. incidents
        cutoff_incidents = now - (ret_days['incidents'] * 86400.0)
        c_inc = cur.execute("SELECT COUNT(*) FROM incidents WHERE last_seen < ?", (cutoff_incidents,)).fetchone()[0]
        candidates['incidents'] = {'count': c_inc, 'cutoff_ts': cutoff_incidents, 'days': ret_days['incidents']}

    return candidates

def execute_retention_purge(db_path, retention_days=None, now=None):
    """
    Execute retention purge on isolated sandbox / authorized DB.
    Deletes rows older than retention limits.
    """
    raise RuntimeError('Retention deletion disabled in shadow staging; use plan_retention_purge')
    now = time.time() if now is None else now
    ret_days = dict(DEFAULT_RETENTION_DAYS)
    if retention_days:
        ret_days.update(retention_days)

    purged = {}
    with sqlite3.connect(str(db_path), timeout=1.0) as conn:
        cur = conn.cursor()
        
        # events
        cutoff_events = now - (ret_days['events'] * 86400.0)
        cur.execute("DELETE FROM events WHERE ts < ?", (cutoff_events,))
        purged['events'] = cur.rowcount

        # probes
        cutoff_probes = now - (ret_days['probes'] * 86400.0)
        cur.execute("DELETE FROM probes WHERE ts < ?", (cutoff_probes,))
        purged['probes'] = cur.rowcount

        # journal
        cutoff_journal = now - (ret_days['journal'] * 86400.0)
        cur.execute("DELETE FROM journal WHERE ts < ?", (cutoff_journal,))
        purged['journal'] = cur.rowcount

        # incidents
        cutoff_incidents = now - (ret_days['incidents'] * 86400.0)
        cur.execute("DELETE FROM incidents WHERE last_seen < ?", (cutoff_incidents,))
        purged['incidents'] = cur.rowcount

        conn.commit()

    return purged
