# Watchdog v3.3 verification

Date: 2026-11-04 WIB. Hermes v0.20.5, upstream 9302ba9e, local 87b645f5. Dirty existing Hermes checkout preserved; no core modifications/update. Evidence directory: `/home/agentops/.hermes/cache/watchdog-v33/phase0/`.

## Phase 0 decisions

| ID | Evidence | Selected path |
|---|---|---|
| V-01 | Native version/plugin/cron/kanban commands; source-anchors.json; max_concurrent_children=8, max_iterations=35 | Normal with installed names; S11/S12/S14 newer fields absent; never assume them |
| V-02 | Isolated home native plugin discovery, registration, post event and plugin doctor PASS | Normal; production activation/restart deferred to Phase2, DISABLED first |
| V-03 | native_child.py real installed child factory/runner/dispatcher; scripted model replacement; subagent_start ID equals pre-tool task_id; actual delegate_task CLI child terminal succeeded separately | Normal mapping; no claim live gateway plugin already loaded |
| V-04 | Child block + approvals.deny real dispatcher PASS; native pre_llm wire suite 27 PASS; exception isolation PASS | Native timeout FAIL; PO-authorized watchdog-local deadline fallback, L1/L2 3 repeats PASS |
| V-05 | Actual child stop exit130; WSL no residual sandbox process; native_v05 steer ack after1 iteration; late activity after accelerated timeout; native_restart owner death becomes unknown | Conservative documented fallback: stop is not proof subprocess dead, strict quiescence and immediate revoked-lease fencing |
| V-06 | native_stall.py unmodified native idle monitor: interrupt480.065s, stalled600.071s, threshold450/grace120. Actual long-child attempt invalid (foreground1800 refused) | Native stall confirmed separately. Approval pending considered within tool, not guaranteed immune; approval timeout300 below native1200; watchdog WAITING_APPROVAL |
| V-07 | Native CLI/gateway injection tests PASS; installed ctx.session_surface missing; live same-session background injector not certified | W4 selected until actual live W3 roundtrip proven. W2 + native W1. No separate agent cron wake |
| V-08 | Native capacity rejected; max_iterations1 truncated; factory model parameter propagated; no alternate-model API call | Explicit fallback: single configured worker model; no stronger-model automatic takeover |
| V-09 | Local VM parent; actual child explicit SSH to user_06@10.252.173.211:2222; sandbox repo confirmed | Every repo command explicit SSH, never local VM worktree isolation |
| V-10 | probe_wsl JSON <20s; systemd PID1/cgroup2fs/systemd-run; ControlMaster checked | Normal same-user /proc scan, inaccessible other-user processes remain unknown; no broad process kills |
| V-11 | approval_probe native gateway queue ack + expiry + notify_failed; no dangerous command executed or human prompt; hook payload lacks request_id; sandbox timeout1s, not300s | Fallback: absent delivery ack considered unseen; req_hash correlation; re-notify300/900/3600. No autoapprove. Live PO visibility NOT certified |
| V-12 | Headless Playwright trace click parsed; trace zip cleaned | Normal trace parser plus mechanical/semantic gates |
| V-13 | Real isolated cron tick completed in executions.db; gate skips model/session. CLI send returned message_id15349 to current chat | Direct send verified while production gateway active, outage not certified; source confirms no gateway dependency. No production outage simulated; deadman must keep retry+degraded safeguards |
| V-14 | WSL user_06 nonroot, passwd not writable, wdworker absent; no sudo executed | Documented residual-risk fallback: same UID is NOT sandbox; strict scan, reduced leases, exclude code_execution in worker briefs; OS isolation NOT claimed |
| V-15 | All existing cron inventoried; no old PA continuation present; real agent pre-script wakeAgent=false skipped model,0 sessions,completed execution | Gate works; do not resurrect removed continuation. New no-agent supervised continuation only after Phase3 gates pass |

Phase0: decisions recorded with qualifications; V-06 actual long delegated sleep did not start because the tool rejected timeout=1800. Approval-in-child coverage is not verified. No complete production PASS claim. Native timeout discrepancy resolved by explicit PO response, no core patch authorized.

## Critical discrepancy / fallback
Native `plugins.hook_callback_timeout` not enforced by installed PluginManager callback path: 0.25s probe then31s both returned without block (31.0002199s). PO authorized <=2s watchdog-local deadline: revoked-lease/HOLD/second-orchestrator timeout fail-closed only for call, others fail-open and asynchronous hook_deadline event. Bounded daemon threads, no queue backlog, late results discarded; callbacks must be side-effect-free. Python cannot kill stuck threads. Other plugins can still hang the host thread. SQLite event sink isolated, short busy timeout. L2 demonstrates block/context compatibility.

## Source differences
S11 newer orphaned/handed-off fields not present: missing means UNKNOWN, never empty. S12 newer heartbeat/persist arguments absent in installed schema: use actual notify_on_complete supported. S14 session_surface absent: do not call. Source anchors file records both matches/missing; keyword presence alone is not runtime proof.

## Existing cron
No non-watchdog job modified. `autopush-sketchbook-hourly` id384928c3854e remains enabled; wrapper invokes WSL ~/bin/autopush-sketchbook.sh, last observed error08:00; no successful push certified. Potential conflict on Sketchbook means watchdog will not assign that repo while independent autopush is active. No continuation job found; absence is not a paused job to resume.

## Phase gates
Phase2 requires real3–7 day shadow load; Phase4 minimum72h AND50 actual worker tool calls per rule plus0 reviewed false positives and recent3/3 L1–L3. Synthetic events/clock cannot substitute. These gates remain unmet.
