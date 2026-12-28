"""Fase 3 shadow digest aggregator and formatter for PO updates (isolated staging).

Spec v3.4 §17, §24 (Test 20):
- Test 20: "Badai event (50 kejadian serupa) -> Notifikasi <= batas laju, sisanya digest"
- Aggregates non-urgent, throttled, or batched watchdog incidents into a periodic digest report.
- Formats digest with counts by severity class (A, B, S), affected leases/tasks, and status breakdown.
- Deduplicates and groups recurring signatures.
- Supports both summary report generation and outbox enqueueing with 'digest' kind.
"""

import json
import sqlite3
import time
from typing import Dict, Any, List, Optional

def summarize_incidents_for_digest(db_path: str, window_sec: float = 3600.0, now: Optional[float] = None) -> Dict[str, Any]:
    """
    Query incidents from the last window_sec seconds.
    Group by severity class, task/lease, and signature.
    """
    now = time.time() if now is None else now
    since_ts = now - window_sec

    with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=0.5) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        
        # Check if incidents table exists
        table_check = cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='incidents'"
        ).fetchone()
        if not table_check:
            return {"total": 0, "by_class": {}, "by_signature": {}, "window_sec": window_sec}

        rows = cur.execute(
            """
            SELECT id, ts, lease_id, task_id, class, signature, state, detail_json
            FROM incidents
            WHERE ts >= ?
            ORDER BY ts ASC
            """,
            (since_ts,)
        ).fetchall()

        by_class: Dict[str, int] = {}
        by_sig: Dict[str, int] = {}
        items: List[Dict[str, Any]] = []

        for r in rows:
            c = r["class"] or "UNKNOWN"
            sig = r["signature"] or "UNKNOWN"
            by_class[c] = by_class.get(c, 0) + 1
            by_sig[sig] = by_sig.get(sig, 0) + 1
            items.append(dict(r))

        return {
            "total": len(rows),
            "by_class": by_class,
            "by_signature": by_sig,
            "window_sec": window_sec,
            "items": items
        }

def format_digest_report(summary: Dict[str, Any], title: str = "WATCHDOG PERIODIC DIGEST") -> str:
    """Format incident summary into Section 17 complaint human-readable digest."""
    total = summary.get("total", 0)
    window_min = int(summary.get("window_sec", 3600) / 60)
    
    if total == 0:
        return f"[{title}]\nSemua sistem terpantau normal. 0 insiden dalam {window_min} menit terakhir."

    by_class = summary.get("by_class", {})
    class_breakdown = ", ".join(f"Kelas {k}: {v}" for k, v in sorted(by_class.items()))
    
    lines = [
        f"[{title}]",
        f"Periode : {window_min} menit terakhir",
        f"Total   : {total} insiden ({class_breakdown})",
        "",
        "Top Signatures / Pola Berulang:"
    ]
    
    by_sig = summary.get("by_sig", summary.get("by_signature", {}))
    # Sort top signatures by frequency descending
    sorted_sigs = sorted(by_sig.items(), key=lambda x: x[1], reverse=True)[:5]
    for sig, count in sorted_sigs:
        lines.append(f"  - [{count}x] {sig}")

    lines.append("")
    lines.append("Tindakan: Kejadian non-kritis telah diagregasi untuk mencegah spam notifikasi.")
    lines.append("Jalankan 'wdctl status' untuk detail per task.")
    return "\n".join(lines)

def enqueue_digest_outbox(db_path: str, summary: Dict[str, Any], dedupe_key: str, now: Optional[float] = None) -> Optional[int]:
    """
    Enqueue formatted digest into outbox for PO delivery.
    Ensures idempotency via dedupe_key.
    """
    now = time.time() if now is None else now
    text = format_digest_report(summary)
    payload_json = json.dumps({
        "type": "digest",
        "gejala": f"{summary.get('total', 0)} insiden teredam dalam {int(summary.get('window_sec', 3600)/60)} menit",
        "sebab": "Notifikasi individual melebihi batas laju (Test 20 rate limit)",
        "runbook": "Periksa rincian insiden dengan wdctl incident list",
        "message": text
    })

    with sqlite3.connect(str(db_path), timeout=0.5) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO outbox (kind, dedupe_key, payload_json, attempts, next_at, status)
            VALUES (?, ?, ?, 0, ?, 'pending')
            ON CONFLICT(dedupe_key) DO UPDATE SET
                payload_json = excluded.payload_json,
                next_at = excluded.next_at
            """,
            ("po", dedupe_key, payload_json, now)
        )
        return cur.lastrowid
