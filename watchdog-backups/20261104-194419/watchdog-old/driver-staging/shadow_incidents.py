"""Fase 3 shadow incident classifier and state machine evaluator (isolated staging).

Pure shadow implementation:
- Evaluates lease state and signals (loop, no-progress, scope, integrity, systemic)
- Classifies into Class A (process), Class B (integrity), Class S (systemic)
- Computes state machine transitions per spec Section 8
- Deduplicates incident records into incidents table in shadow mode
- Generates structured incident packet and steer payload without enforcing.
"""

import json
import sqlite3
import time
from pathlib import Path

def classify_signal(signal_type, details=None):
    """
    Classify signals according to spec Section 8:
    - Class A: loop, noprogress, light scope drift, hang
    - Class B: fabricated proof/tampering, write outside lease, acceptance modification, destructive commands
    - Class S: unreachable WSL/SSH (probe failed across leases), provider errors, disk full, multi-orch conflict
    """
    details = details or {}
    class_map = {
        'loop': 'A',
        'noprogress': 'A',
        'scope_drift': 'A',
        'hang': 'A',
        'acceptance_tamper': 'B',
        'forbidden_write': 'B',
        'fabricated_proof': 'B',
        'destructive_cmd': 'B',
        'ssh_unreachable': 'S',
        'probe_down': 'S',
        'provider_error': 'S',
        'disk_full': 'S',
        'multiple_orchestrators': 'S',
    }
    incident_class = class_map.get(signal_type, 'S')
    
    # State target recommendation based on class
    if incident_class == 'B':
        recommended_state = 'QUARANTINED'
    elif incident_class == 'S':
        recommended_state = 'DISPATCH_PAUSED'
    else:
        # Class A default
        recommended_state = 'SUSPECT'

    return {
        'signal': signal_type,
        'class': incident_class,
        'recommended_state': recommended_state,
        'details': details
    }

def record_shadow_incident(db_path, lease_id, signal_type, details=None, now=None):
    """Record or update an incident in the incidents table (shadow mode)."""
    now = time.time() if now is None else now
    classification = classify_signal(signal_type, details)
    inc_class = classification['class']
    rule = signal_type
    incident_key = f"{lease_id or 'global'}:{rule}"
    packet = {
        'lease_id': lease_id,
        'signal': signal_type,
        'class': inc_class,
        'recommended_state': classification['recommended_state'],
        'details': details or {},
        'shadow': True
    }
    packet_json = json.dumps(packet)

    with sqlite3.connect(str(db_path), timeout=0.5) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO incidents(incident_key, lease_id, class, rule, state, first_seen, last_seen, count, packet_json)
            VALUES (?, ?, ?, ?, 'OPEN', ?, ?, 1, ?)
            ON CONFLICT(incident_key) DO UPDATE SET
              last_seen=excluded.last_seen, count=incidents.count+1, packet_json=excluded.packet_json
        """, (incident_key, lease_id, inc_class, rule, now, now, packet_json))
        conn.commit()
    return {
        'incident_key': incident_key,
        'class': inc_class,
        'rule': rule,
        'packet': packet
    }

def build_steer_payload(signal_type, params=None):
    """Generate spec section 10.2 steer template for Class A issues."""
    params = params or {}
    if signal_type == 'loop':
        n = params.get('count', 3)
        summary = params.get('summary', 'same error')
        msg = f"[WATCHDOG] Command ini sudah dijalankan {n}× dengan hasil sama ({summary}). Jangan ulangi. Tulis hipotesis baru di .wd/progress.json lalu coba pendekatan berbeda, atau set state=blocked dengan needs."
    elif signal_type == 'noprogress':
        minutes = params.get('minutes', 10)
        msg = f"[WATCHDOG] {minutes} menit tanpa perubahan pada file lease dan checkpoint. Tulis checkpoint sekarang dan lakukan satu langkah yang mengubah state, atau set state=blocked."
    elif signal_type == 'scope_drift':
        path = params.get('path', 'unknown')
        msg = f"[WATCHDOG] Path {path} di luar lease. Hentikan perubahan di sana. Bila memang perlu, set state=blocked dengan needs.type=decision."
    else:
        msg = f"[WATCHDOG] Deteksi sinyal {signal_type}. Periksa instruksi dan lanjutkan tugas yang valid."
    return {
        'signal': signal_type,
        'message': msg,
        'tier': '2a'
    }
