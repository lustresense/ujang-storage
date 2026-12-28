"""Fase 3 shadow health evaluator for watchdog subsystems (isolated staging).

Spec v3.4 §5.4 / §16.5 / §20 (Fase 3.1):
- CREATE TABLE health(name TEXT PRIMARY KEY, ok INTEGER, detail TEXT, ts REAL);
- Evaluates subsystem health (single writer per row per §5.4):
  1. 'db': connectivity and query responsiveness to watchdog.db.
  2. 'heartbeat': heartbeat freshness vs deadman.max_heartbeat_age_sec (240s).
  3. 'circuit_breaker': circuit breaker status (< 3 escalated tasks in window).
  4. 'state_db': read-only availability of ~/.hermes/state.db (async_delegations).
  5. 'wsl_probe': last WSL probe timestamp and connectivity status.
- Generates structured JSON status (< 300 tokens for brief status per §5.5).
- Pure shadow implementation: safe read-only queries with fallback simulation.
"""

import json
import sqlite3
import time
from pathlib import Path

DEFAULT_DEADMAN_MAX_AGE_SEC = 240.0

def evaluate_subsystem_health(db_path, heartbeat_path=None, state_db_path=None, now=None):
    """
    Evaluate health for watchdog core subsystems.
    Returns dict mapping subsystem name -> {'ok': bool, 'detail': str, 'ts': float}.
    """
    now = time.time() if now is None else now
    results = {}

    # 1. Database accessibility
    try:
        with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=0.5) as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1").fetchone()
        results['db'] = {'ok': True, 'detail': 'watchdog.db query ok', 'ts': now}
    except Exception as exc:
        results['db'] = {'ok': False, 'detail': f"watchdog.db error: {exc}", 'ts': now}

    # 2. Heartbeat freshness
    if heartbeat_path:
        p = Path(heartbeat_path)
        if not p.exists():
            results['heartbeat'] = {'ok': False, 'detail': 'heartbeat missing', 'ts': now}
        else:
            try:
                mtime = p.stat().st_mtime
                age = now - mtime
                if age < 0:
                    results['heartbeat'] = {'ok': False, 'detail': f"heartbeat in future (age {age:.1f}s)", 'ts': now}
                elif age > DEFAULT_DEADMAN_MAX_AGE_SEC:
                    results['heartbeat'] = {'ok': False, 'detail': f"heartbeat expired ({age:.1f}s > {DEFAULT_DEADMAN_MAX_AGE_SEC}s)", 'ts': now}
                else:
                    results['heartbeat'] = {'ok': True, 'detail': f"fresh ({age:.1f}s)", 'ts': now}
            except Exception as exc:
                results['heartbeat'] = {'ok': False, 'detail': f"stat failed: {exc}", 'ts': now}
    else:
        results['heartbeat'] = {'ok': True, 'detail': 'unconfigured', 'ts': now}

    # 3. Circuit breaker & incidents check
    try:
        with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=0.5) as conn:
            cur = conn.cursor()
            cutoff = now - (30 * 60.0) # 30 min window
            row = cur.execute("""
                SELECT COUNT(*) FROM incidents
                WHERE last_seen >= ? AND (state = 'ESCALATED' OR class = 'S')
            """, (cutoff,)).fetchone()
            count = row[0] if row else 0
            if count >= 3:
                results['circuit_breaker'] = {
                    'ok': False,
                    'detail': f"tripped: {count} escalated/class S incidents in 30m",
                    'ts': now
                }
            else:
                results['circuit_breaker'] = {
                    'ok': True,
                    'detail': f"clear: {count}/3 escalated in 30m",
                    'ts': now
                }
    except Exception as exc:
        results['circuit_breaker'] = {'ok': False, 'detail': f"query error: {exc}", 'ts': now}

    # 4. State DB accessibility
    if state_db_path:
        p_state = Path(state_db_path)
        if not p_state.exists():
            results['state_db'] = {'ok': False, 'detail': 'state.db missing', 'ts': now}
        else:
            try:
                with sqlite3.connect(f"file:{state_db_path}?mode=ro", uri=True, timeout=0.5) as conn:
                    cur = conn.cursor()
                    cur.execute("SELECT 1 FROM async_delegations LIMIT 1").fetchall()
                results['state_db'] = {'ok': True, 'detail': 'async_delegations readable', 'ts': now}
            except Exception as exc:
                results['state_db'] = {'ok': False, 'detail': f"state.db read error: {exc}", 'ts': now}
    else:
        results['state_db'] = {'ok': True, 'detail': 'unconfigured', 'ts': now}

    # 5. WSL probe freshness
    try:
        with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=0.5) as conn:
            cur = conn.cursor()
            row = cur.execute("SELECT MAX(ts), ok, error FROM probes").fetchone()
            if row and row[0] is not None:
                max_ts, p_ok, err = row
                p_age = now - max_ts
                if p_age > 300: # > 5 min
                    results['wsl_probe'] = {'ok': False, 'detail': f"stale probe ({p_age:.1f}s ago)", 'ts': now}
                elif not p_ok:
                    results['wsl_probe'] = {'ok': False, 'detail': f"probe error: {err}", 'ts': now}
                else:
                    results['wsl_probe'] = {'ok': True, 'detail': f"healthy ({p_age:.1f}s ago)", 'ts': now}
            else:
                results['wsl_probe'] = {'ok': True, 'detail': 'no probes recorded', 'ts': now}
    except Exception as exc:
        results['wsl_probe'] = {'ok': False, 'detail': f"probe query error: {exc}", 'ts': now}

    return results

def sync_health_table(db_path, health_results):
    """
    Update health table in db (single writer per §5.4).
    """
    with sqlite3.connect(str(db_path), timeout=1.0) as conn:
        cur = conn.cursor()
        for name, item in health_results.items():
            cur.execute("""
                INSERT INTO health(name, ok, detail, ts)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                  ok=excluded.ok,
                  detail=excluded.detail,
                  ts=excluded.ts
            """, (name, 1 if item['ok'] else 0, item['detail'], item['ts']))
        conn.commit()

def generate_brief_status(health_results):
    """Generate concise brief status string (< 300 tokens) suitable for wdctl status --brief."""
    overall_ok = all(item['ok'] for item in health_results.values())
    status_summary = "HEALTHY" if overall_ok else "DEGRADED"
    lines = [f"[WATCHDOG HEALTH: {status_summary}]"]
    for name, item in sorted(health_results.items()):
        mark = "OK" if item['ok'] else "FAIL"
        lines.append(f"  - {name}: {mark} ({item['detail']})")
    return "\n".join(lines)
