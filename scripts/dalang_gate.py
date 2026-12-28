# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Gerbang untuk job cron AGENT milik orchestrator (mis. continuation per jam).

Pasang: hermes cron edit <job> --script dalang_gate.py
Baris terakhir stdout {"wakeAgent": false} membuat cron melewati run agent tanpa biaya.
Tidak membangunkan agent bila: HOLD_FOR_PO aktif, atau sesi orchestrator lain masih aktif
(mencegah dua orchestrator), atau dalang mendeteksi insiden kelas S yang belum ditangani.
"""
import json
import os
import sys
import time
from pathlib import Path

home = Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")
sys.path.insert(0, str(home / "plugins" / "dalang"))

from dlcore import policy, scope, store  # noqa: E402

con = store.init()
th = policy.load_policy()["thresholds"]
_h = [h for h in scope.hold_all(con) if h.get("scope") in ("profile", "legacy")]   # job cron: hanya HOLD profile
hold = _h[0] if _h else None
orch = store.meta_get(con, "orchestrator", {}) or {}
fresh = time.time() - float(orch.get("last_seen") or 0) < float(th["orch_fresh_seconds"])
sev = con.execute("SELECT COUNT(*) FROM incidents WHERE status='open' AND klass='S'").fetchone()[0]

if hold:
    print(f"dalang gate: HOLD aktif ({hold.get('reason', '')}); agent tidak dibangunkan.")
    print(json.dumps({"wakeAgent": False}))
elif fresh:
    print("dalang gate: dalang masih aktif; job ini tidak boleh jadi dalang kedua.")
    print(json.dumps({"wakeAgent": False}))
elif sev:
    print(f"dalang gate: {sev} insiden kelas S terbuka; tunggu owner/dalang menanganinya.")
    print(json.dumps({"wakeAgent": False}))
else:
    store.add_event(con, "info", "gate_wake", "", "logged")
    print("dalang gate: aman dilanjutkan. Mulai dengan `dalang status` dan `dalang incidents`.")
    print(json.dumps({"wakeAgent": True}))
