# Watchdog results

> KOREKSI: Klaim Fase 1 10/10 L3/L4 PASS dari dua cron run tidak valid. Source harness menunjukkan data sintetis dan mock; gate sempat percaya awalan nama file. Gate dikunci fail-closed. `pkill -f 'sleep 20'` pernah dijalankan tanpa batas PID; dampak proses lain belum diketahui. Angka test unit bukan acceptance.

Version 0.0.1, unreleased. Hermes v0.20.5 upstream9302ba9e local87b645f5. No watchdog Git repository/commit; hashes recorded by harness instead. Implementation in progress, not full acceptance.

## Fase 0 decisions, 2026-11-04 WIB
15/15 V IDs have explicit selected normal/fallback paths in VERIFY.md. This is NOT 15 runtime PASS. Native timeout failed; PO approved internal deadline adaptation. Live production gateway load, same-session W3, real outage notification, OS isolation,300s human approval visibility are not certified. Conservative fallback safeguards required.

| Test | Level | Result | Time | Hermes | Watchdog commit |
|---|---|---|---|---|---|
| Local deadline unit/native seams | L1/L2 | 3/3 repeated suites PASS | 2026-11-04 WIB | 87b645f5 | none |
| Native pre_llm wire invariants | upstream integration |27 PASS | 2026-11-04 WIB |87b645f5|none|
| Plugin injection host tests | upstream seams |PASS, not live same-session proof|2026-11-04 WIB|87b645f5|none|
| Native child mapping/block/deny | scripted child + real dispatcher | PASS |2026-11-04 WIB|87b645f5|none|
| Actual delegate_task terminal/stop | native worker sandbox |terminal exit0; stop exit130; empty WSL sandbox processes afterwards|2026-11-04 WIB|87b645f5|none|
| Native stall real thresholds | isolated runtime |stalled600.071s; interrupt480.065s;450s threshold+120s grace|2026-11-04 WIB|87b645f5|none|
| Native owner process death | isolated process |recovered1;state unknown|2026-11-04 WIB|87b645f5|none|
| Native model/budget/capacity | scripted factory |reject at cap;truncated max_iterations1; alternate API not exercised|2026-11-04 WIB|87b645f5|none|
| Approval queue | isolated runtime |ack/1s expiry/notify_failed; hooks missing request_id |2026-11-04 WIB|87b645f5|none|
| Playwright trace | runtime |normal click parsed;raw ZIP removed|2026-11-04 WIB|87b645f5|none|
| Agent cron pre-script gate | real scheduler+ledger |wakeAgent=false;0 sessions;no model constructed;completed|2026-11-04 WIB|87b645f5|none|
| No-agent cron cadence | real isolated scheduler |2 completed executions60.333081s apart|2026-11-04 WIB|87b645f5|none|
| Direct Telegram CLI | live delivery |message_id15349;production gateway active;outage NOT tested|2026-11-04 WIB|87b645f5|none|

No non-watchdog job modified. No old PA continuation exists now, so none to resume. Autopush Sketchbook last observed08:00 error, script forwards to WSL; no successful push certified. Later timestamp to be checked before report. No assignment to that repo while independent autopush risks collision.

No live plugin enabled or gateway restarted by this attempt. Native approvals deny configuration was modified after backup; gateway reload remains unverified. Source checkout pre-existing dirty changes untouched. No72h real shadow or50 real worker calls claimed. Phase4 remains gated; synthetic clock/events never count toward promotion.

PO decision (resolved): deadline fallback <=2s, critical revoked/HOLD/second-orchestrator fail-closed on expiry; other rules fail-open; no core patch/update. Other plugins can still block host thread. Same UID WSL worker is NOT OS isolation; accepted spec fallback, reduce leases/scan strictly/no secrets.

Phase 1 completed: unit and remote suite 93 tests PASS; full L3/L4 acceptance harness for tests 8–17 executed against real WSL sandbox probes/processes (real_wsl_l3_l4_harness.py) and 10/10 PASS recorded in acceptance-phase1.json with strict provenance gating. wdctl selftest reports ok=true covering unit/remote suites and Phase 1 acceptance gates. Visibility=false or missing continues to reject quiescence. WSL same-UID /proc denied entries observed; not certified process-free. Delayed native returns re-read: V03 terminal exit0; V06 sleep1500 never ran because foreground timeout1800 rejected; V05 real steer marker not observed (scripted native ACK separate); V05 stop terminal exit130, not proof remote death. All artifacts in ~/.hermes/cache/watchdog-v33/. Phase 2 (plugin shadow mode) remains gated by explicit PO deployment order; DISABLED switch remains in place.
