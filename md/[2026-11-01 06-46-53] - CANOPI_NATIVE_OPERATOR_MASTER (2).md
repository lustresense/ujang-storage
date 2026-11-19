# canoPi 0.0.1: Native Execution, Delegation & Acceptance Contract

**Artifact type:** Executable handoff instruction for Ujang Hermes, not a product-release claim.  
**Prepared:** 2026-11-01  
**Target:** Current authoritative private `canopi-dev` checkout, using the existing OMP-derived `cnp-engine`, React/CodeMirror 6, Tauri v2 and Rust.  
**Execution state:** Implementation and verification requested. No change in code or tests is claimed by this document.  
**Human owner approval:** Required for any action listed as approval-gated in this contract.

> **MISSION:** Act as a **delegating operator**, not the lead code author. Inspect the current repository and Hermes delegation rules, launch specialized subagents through the existing authorized delegation mechanism, review and integrate their work, and bring the canoPi native desktop vertical slice to a genuinely usable, test-verified state on Windows. Preserve the approved v3 HTML design. The owner does **not** want another PRD, screenshot-only milestone, or inflated test count. Complete working code and proof are the deliverables.

---

## 0. Interpretation, authority and hard stops

1. This file is the **current execution directive**, not a replacement for repository source of truth. Read it fully, and read the current repository and Hermes rules before acting.
2. Latest owner instruction > current execution directive (this file) > approved UI v3 HTML for presentation/interaction > active canoPi PRD for capabilities and data > verified current repository behavior and protocol contracts > older handover/summaries. **Facts come from observed code and tests, not priority hierarchy.** Where a specification contradicts actual runtime support, report and resolve rather than invent functionality.
3. User-visible application version remains **`0.0.1`**. The document `PRD_V0_0_3_HYBRID_ENGINE.md` is a planning-document revision, **not** authorization to change the app version to `0.0.3`.
4. **Do not create a new repository, new scaffold, new canoPi shell, or alternate UI**. Work only against the current private repository that is already undergoing v3 migration. Do not revert real work from prior workers.
5. **Do not use RealHands MCP in any capacity**, even if auto-enabled, exposed via a built-in tool, or included in available tools. Do not call it, initialize it, ask a subagent to call it, or run it indirectly. Do not modify global MCP settings merely to disable it. Every worker instruction must repeat this rule.
6. **Do not use GitHub Actions as a default workaround**. Local Windows build/test is the acceptance authority. Use the project's existing Windows machine and approved remote-access setup. Do not expose SSH keys or secrets; do not repeat failed SSH attempts indefinitely. If the host is unreachable, diagnose once and ask for the specific missing access.
7. **No automatic public push**, no private-data publication, no installer release, no destructive Git reset, and no wholesale repository replacement. Checkpoint/commit locally; private push only after verifying explicit permission and correct remote. Protect API keys, OAuth credentials, session history, REA extracts and private materials.
8. Main objective is **a working native desktop vertical slice and honest UI parity**. Defer speculative Claude Code prompt optimization, Memvid integration, token-saver UI, new dashboard modules, adapter ecosystems and large refactors unless direct dependency evidence makes a narrowly scoped change unavoidable.
9. Preserve canoPi branding, approved umbrella/Pi logo, restrained dark-teal design, CodeMirror 6, three workbench modes, and Settings > **Models & Providers > Providers / Models / Routing**. Never silently change approved visual design.
10. All modifications need rollback path and observed test evidence. A green `npm test`, green Vite build, or screenshot in a regular browser is **not** evidence that native Tauri RPC, filesystem, terminal or OAuth works.

---

## 1. Mandatory first action: read the LIVE Hermes delegation rules

**Do this before any worker launch, and before any code write.** This is mandatory even if you already remember the conventions. Current Hermes rules override assumptions in older chat reports.

1. Read the **currently loaded Hermes instruction/context** and relevant project-local `AGENTS.md` or equivalent. Inspect the currently active **delegation skill / tool instructions / worker role configuration**, orchestration rules, model aliases, permission and timeout policy, worktree/file-lease rules, concurrency limit, cancellation/resume semantics and subagent-result retrieval procedure. Find these through available native Hermes/OMP context, skill discovery and local config as authorized. Do not guess absolute paths or invent special delegation APIs.
2. Identify the real callable native delegation mechanism and exact active model-route aliases. Verify that these role assignments are actually configured and callable. Never infer successful launch from text alone; capture returned task IDs and states.
3. Review **all currently active, queued, completed, stalled, cancelled and orphaned subagents** from the 31 October migration. Check task IDs, original assignment, file leases, target branches/worktrees, timestamps and output files. **Do not spawn a duplicate task** until the previous attempt has been reconciled or terminated safely.
4. Read the established owner model-routing rule in this conversation: **`worker`** for implementation, code, logic, backend, troubleshooting and technical tests; **`ag/gemini-3.8-flash-high`** for visual analysis, screenshot comparison, layout/CSS frontend and visual QA when present in the LIVE config; **advisor/reviewer role** for architecture critique and REA review when configured. Exact model IDs must be resolved from the active config, not invented. Treat the visual model as a specialist, **not** the default coding model for Rust or protocol work.
5. Do not run REA as a routine task. If truly required, follow the owner's prior constraint: REA is performed/reviewed by the authorized advisor/reviewer, with primary-source evidence and a narrowly defined question. Do not send reverse-engineering work to an unauthorized generic worker. Do not copy proprietary extracted code into canoPi.
6. Summarize the discovered **actual rules**, selected native tool, max safe concurrency, exact route labels, current worker inventory and lease ownership in `docs/DELEGATION_EXECUTION_LOG.md`, **without exposing config secrets**. If a config is missing, provide a precise blocker and fall back only to an **explicitly permitted** role. Never silently change the route to an arbitrary model.
7. Repeat to every worker: no RealHands MCP, no global provider/config mutation, no public push, no fake PASS, no work outside assigned boundaries, no writes to the immutable HTML reference.

### Delegation is the core operating constraint

The **parent Ujang agent acts as operator, planner-of-execution, scheduler, context distributor, conflict resolver, reviewer, tester, integration coordinator and final acceptance gate**. Parent is **not** the primary code author. Any meaningful React, Rust, routing, terminal, testing harness or packaging implementation must be delegated to a subagent with an explicit owner and deliverable. Parent may run read-only inspections, tools required to verify results, run builds/tests, review diffs, assign follow-up corrections, perform safe Git checkpoints/merges and update final status reports. If integration requires a code change, assign that change to a worker (or a dedicated integration worker), not parent-authored multi-file coding.

If Hermes supports true child-agent parallelism, use it. If parallelism is limited, dispatch the same jobs in serial/bounded waves **through the delegation tool**, not by doing the jobs yourself. If a worker is stuck, inspect its task log and output first; use native steer if supported. Do not repeatedly spawn fresh clones of the same task or flood SSH with identical requests. Escalate a real blocker once with precise evidence.

### Model-to-work mapping (mandatory)

| Work type | Required role/route | What that worker does | When not to use |
|---|---|---|---|
| Rust/Tauri IPC, process lifecycle, security, filesystem, native PTY | `worker` via live 9Router configuration | Code, tests, build fixes, resource/capability/permission audit | Do not send to visual model for primary implementation |
| OMP/cnp RPC protocol, provider auth, model selection, engine events | `worker` via live 9Router configuration | Inspect actual engine API, implement adapters, write integration tests | Do not invent an OAuth route because UI shows a card |
| React state/logic, CodeMirror, file buffers, diff, error states | `worker` via live 9Router configuration | Implement state and data wiring, avoid dummy production state | Do not redesign approved UI during wiring |
| Layout, CSS parity, responsive, typography, screenshot diagnosis | `ag/gemini-3.8-flash-high` **if configured** | Visual inspection, screenshot comparisons, scoped UI/CSS fixes | Do not use this visual route for unrelated backend tasks |
| Architecture reviews, dangerous edge cases and REA interpretation | configured advisor/reviewer, **if available** | Critique design and evidence; no broad reverse engineering unless necessary | Do not invent route labels |
| Tests, QA fixtures, Windows reproducibility | `worker` for test implementation; Gemini visual for image assessment | Write/run acceptance suites, report exact failures | Visual screenshot alone cannot claim native PASS |
| Parent operator | currently configured main-agent role | Delegation, supervision, diff review, merge, validation, reporting | **Do not silently become the worker** |

If your live Hermes rules specify a stricter model/role mapping, follow those rules **and record the difference**. The owner has specifically asked to distinguish visual vs logic; preserve that distinction.

---

## 2. Confirm which repo and stage actually exist

Current context reports migration work finished in private WSL checkout on `feature/v3-workbench-cm6` with commits `d3351f7` and `4fc621e`, baseline `d388ebe`. **These are claims from previous agent messages, not proof**. Verify them before proceeding.

1. Find the current private `canopi-dev` Git root, not `publish/canopi/`, not scratch copies under `/home/agentops/src`, not a historical v0.3 ZIP. Verify with `git rev-parse --show-toplevel`, current branch/HEAD, remote names, `git status --porcelain=v1`, active worktrees, local file existence, and stage of build. Capture evidence with sanitized paths.
2. Inspect `README.md`, `PRD.md`, `docs/PRD_V0_0_3_HYBRID_ENGINE.md`, `docs/UI_V3_PARITY_AUDIT.md`, `NOW/canoPi-desktop.md`, `INDEX.md`, `CHANGELOG.md`, code/test manifests, `src/app/CanoPi.jsx`, `SettingsModelsProviders.jsx`, `ProviderCards.jsx`, `WorkbenchModes.jsx`, `AgentCompanion.jsx`, `SidebarTree.jsx`, `ProjectFileExplorer.jsx`, CodeMirror components, `src-tauri/`, runtime adapter, all current auth/routing modules and installed `cnp-engine` binary/provenance.
3. Find the owner-approved **`canoPi-workbench-providers-v3.html`**. Required SHA256 if unmodified: `58cb4df73a874e1580a175ce8ec5ef1ed6bf4d6bc3a81e3f812f804c878ccaac`. If the file is absent, locate the exact prior attachment or ask for its location **only if genuinely necessary**. If the hash differs, do not substitute an older HTML. Validate which reference is intended before writing. Treat HTML as **locked visual and interaction reference**, not production backend.
4. Read current Hermes source-analysis reports if relevant and actually present. Do not assert having opened them when only summary chat is available. REA of Claude Code/OMP/9Router is background context, **not authority for undocumented RPC behavior**.
5. Inspect `docs/UI_V3_PARITY_AUDIT.md` for the actual **7 PARTIAL, 1 MISSING, 1 NATIVE BLOCKED** statuses from the previous 36-surface audit. The reported 27 MATCH (75%) is a baseline, not a completed parity result. Extract each failing/blocked surface, owner, code location, expectation and test. Do **not** reimplement the 27 reported MATCH surfaces merely to increase activity.
6. Record exactly what is true from latest tests. The prior report claims **179/179 Node tests**, Vite build exit 0, 1.26 MB JS bundle and screenshot comparisons at 1440×900. Re-run before trusting. Screenshots taken in headless Chromium/Vite demonstrate frontend only; they cannot establish native Windows success.
7. Inventory runtime-state boundaries: sample fixtures vs session state vs persistent files, current Rust commands/allowlist, frontend Tauri detection, RPC event projection, provider/auth state, file buffers, native terminal adapter, browser status, and memory subsystem. Identify all UI features still showing demo-connected or fake provider counts in production mode.
8. Create a reversible checkpoint safely. Do **not** reset or discard an unclean worktree. Keep the working branch and existing commits. Use the repo's existing branch/lease strategy for delegated files.

**Output:** Update `docs/NATIVE_BASELINE_AUDIT.md` with current actual state, verified version/hash, worker inventory, four functional blockers, parity remainder, and test provenance. This is a brief initial evidence baseline, **not a deliverable that ends the task**.

---

## 3. Delegation execution plan and ownership (do not treat as another PRD)

After rule discovery and baseline, create **bounded, independently testable worker tasks**. Delegate all implementation. Example plan below is mandatory in intent, but must be reconciled with the live Hermes limit and active worker states.

### Wave 1: Establish native base and remove misleading UI behavior

**Worker R1: Tauri native host + cnp RPC (logic route `worker`)**  
Own: Rust native launch supervision, resource lookup, JSONL/rpc-ui handshake, session get_state, streaming, engine disconnect/reconnect, native build smoke tests. File leases: only assigned `src-tauri/src/...` and explicit RPC adapter files.  
Must test in **native Windows Tauri**, not Vite. Record actual engine revision and protocol. Sanitize logs.

**Worker R2: CodeMirror real files + integrity (logic route `worker`)**  
Own: authorized folder selection, Tauri fs commands/capabilities, `read_file`/`write_file` (actual supported commands), editor open/save/dirty buffers, disk-change detection, AI diff, conflicts and atomicity. Leases: file service, CodeMirror component/state, tests. Coordinate Rust/React interface with R1 without overwriting each other's files.

**Worker R3: Provider auth & model execution (logic route `worker`)**  
Own: `Settings > Models & Providers` service and engine auth routes, actual provider capabilities, OAuth login where supported, API keys/custom providers, provider connection state, model inventory/selection, routing/fallback behavior actually supported. No fake green/connected status in production. Verify actual supported engine RPC endpoints before coding. No unauthorized scraping or token copying.

**Worker R4: Visual parity finalization (visual route `ag/gemini-3.8-flash-high` if configured)**  
Own: inspect 7 PARTIAL/1 MISSING from the 36-surface audit, visual parity at same viewport/fixture, CSS/layout responsive fixes within narrowly leased UI files, screenshots side by side. No backend changes. Gemini handles visual inspection/visual fixes, not process supervisor, OAuth, PTY or crypto.

### Wave 2: Terminal and end-to-end reliability

**Worker R5: Native terminal/ConPTY (logic route `worker`)**  
Own: interactive terminal, PTY lifecycle, input/output, ANSI, Ctrl+C, resize, process exits, sandbox/working directory, cleanup on window/app exit and error cases. This is a **distinct feature from an agent's shell tool and from the activity log**. Lease terminal-specific Rust/React files, not RPC files owned by R1.

**Worker R6: Integration and acceptance automation (logic route `worker`)**  
Own: native build scripts/test fixtures, supported Windows test runner, E2E cases and sanitized evidence collection, regression tests for 3 layouts, real IO/auth/terminal, UI truthfulness, restart. Avoid altering product code unless assigned a separate minimal fix. Gemini conducts visual screenshot comparison where needed.

**Optional Worker R7: UI state cleanup (logic route `worker`)**  
If gap audit finds cross-mode state loss or duplicate navigation, own only store/selectors, keyboard shortcuts, tab focus, draft persistence and worker/agent tree data mapping. Do not redesign. Spawn only when backlog proves R7 is necessary and concurrency is available.

**Dispatcher responsibility:** Before each delegate call, include root/branch, exact objective, source files to read, file ownership, forbidden files, tests, expected artifacts, timeouts, model route, no-RealHands ban, security boundaries and a requirement to return changed paths + commit/diff + test results. Workers own code, not broad planning. Track returned task IDs and status. After each worker returns, parent checks files exist, reads diffs, verifies tests and resolves interfaces through another delegated integration change. Do not merge overlapping lease modifications blindly.

### Canonical per-worker delegation envelope

Use this template adapted to the active Hermes delegated-task syntax. It is **content for actual native delegate calls**, not a substitute for making them.

```text
You are a specialized canoPi worker. Parent is the OPERATOR and REVIEWER.
Repository: <verified private repo root, branch, baseline SHA>
Assigned task: <single bounded implementation goal>
Model route: <actual verified Hermes route alias, not invented>
Allowed files: <explicit owner paths or leased subtree>
Read-only reference: <approved HTML + active PRD + relevant current code>
Disallowed edits: <other workers' files, approved HTML, global OMP/9Router config,
                   public export, unrelated repos, user data>
Security: NEVER invoke RealHands MCP or any RealHands tool, directly or indirectly.
Action: implement code and tests, run the relevant verifications, save changes to
        the assigned checkout and report changed paths, observed commands, exit codes,
        test evidence, remaining defects and exact integration interface.
Never fabricate PASS, production login, native Tauri screenshots, or model responses.
Do not spawn grandchildren unless live Hermes rules explicitly permit this and
parent has authorized it. Do not self-assign unrelated features.
If blocked: show exact error and minimum unblock action. Keep work committed/saved.
```

### Parent operator checkpoints (at every wave boundary)

- All current worker IDs are known; stale/cancelled jobs not being double-counted.
- File lease conflicts are absent, no unexpected changes outside checkout.
- Diffs are reviewed for correctness, secrets, license concerns and UX parity.
- Build/test evidence is reproduced independently, not copied from worker summaries.
- New defects are assigned as **follow-up targeted worker jobs**, not silent parent rewrites.
- Restart/snapshot/connection semantics continue to work after integration.

---

## 4. Locked product and UI boundaries

- Name `canoPi`, logo umbrella + Pi, dark navy/teal palette and clean dense controls. Approved HTML v3 is authoritative for visuals and interactive hierarchy. No duplicated topbar settings/search/tasks, no added marketing/dashboard/analytics modules.
- **Agent-first** is the default. Agent Focus prioritizes conversation and delegation. Split Workbench shows functioning agent and editor simultaneously with resizable divider. Editor Focus prioritizes editor/diff with a compact but functional agent companion. Switching modes preserves sessions, draft prompts, pending approvals, file buffers, dirty flags, selection, worker states and live streams.
- `CodeMirror 6` stays modular; don't switch to Monaco or fork VS Code. Code editor is **not** the default mental model of the product.
- Session tree with one true main-agent node per session; worker hierarchy reflects actual engine IDs/parentage. Do not fix duplicates merely by filtering all items called `Main agent` if they represent distinct actual nodes. Use stable identity and type.
- Home persists project/session navigation, working composer, recent sessions and correctly reports connection state. No demo fixtures in production by default.
- Kanban reads engine TODO/task state. The approved five visible statuses remain **To Do, In Progress, Blocked, Done, Cancelled** unless explicit owner-approved mapping says otherwise; any `READY/REVIEW/BACKLOG` in engine plans must map according to **inspected actual source**, with an explicit documented mapping, not silent redesign. It is not a manual CRUD board.
- Settings hierarchy: **Models & Providers > Providers / Models / Routing**. OAuth direct account connection (where supported) must not require user-supplied proxy key/baseURL. API key and custom provider are separate flows. Routing only claims operational features supported by actual engine requests.
- Worker Steer, Cancel Worker and Stop Turn are separate operations, each with explicit target and authorization. Tool call details, approvals, errors and read-only offline snapshots remain truthful.
- Browser agent remains a separate subsystem. Do not install a full Playwright/Chromium runtime merely for UI screenshots; do not introduce new browser architecture until an evidence-based, scoped decision. If current engine browser integration is partial, label it partial. The terminal blocker **must** be addressed by a real ConPTY implementation, not an activity-log imitation.
- UX writing must remain direct and consistent. Avoid invented dashboard analytics, duplicate buttons and misleading `Connected` badges. No AI-slop filler copy. Error states explain what user can do; production mode clearly distinguishes engine disconnect from browser-only preview.

---

## 5. Non-negotiable native functional gates

These gates must become actual functional implementations and tests. Mark each gate separately; do not hide behind a passing sum of small unit tests.

### Gate A. Real Windows Tauri application and engine lifecycle

**Worker owners:** R1 + R6.

1. Run a **native Windows** build of the existing Tauri app (`cargo`/Tauri v2, frontend) using the current reproducible project scripts. If building from WSL, put `CARGO_TARGET_DIR` on a Windows local NTFS volume when required, and record why. Avoid destructive drive changes.
2. Verify the binary/app host actually runs as Tauri, `window.__TAURI_INTERNALS__` or documented Tauri equivalent is available **only** in native host, and capabilities/IPC are registered. Never embed fake Tauri internals in preview to obtain green badges.
3. Confirm `cnp-engine` package/executable location from actual Tauri resources, process arguments, isolation profile and permissions. Check its version/SHA and patch provenance. No reliance on globally installed OMP.
4. Perform real `rpc-ui` ready/handshake, session create/open, get_state, send a prompt through a legitimately configured supported provider, receive real streamed output, stop turn and reconnect when engine exits. Record actual JSONL event types with sanitized payloads. If no authorized account/key is configured, **BLOCKED by credentials** with exact operation, not fake success.
5. Verify child-process lifecycle and shutdown. Engine failure must surface as disconnected with action/error details. Never show production `Demo connected` when no engine exists.
6. Preserve privacy and security boundaries: no arbitrary unapproved command-execution IPC, avoid passing credentials through frontend logs/URLs, validate project identity and file capabilities.

**PASS evidence:** native Windows host screenshot, build logs, engine PID/start/exit evidence, a real session RPC transcript with timestamps/redaction, reproducible automated smoke tests where feasible. `npm run dev` or browser Vite preview alone is not enough.

### Gate B. CodeMirror 6 real filesystem IO with safe diff

**Worker owners:** R2 + R6; coordinate interfaces with R1.

1. Native Open Project uses OS folder picker and stores only user-approved path/capability; returns actual file tree, not synthetic `welcome.ts`. Project switching does not cross-read files.
2. Open read text file from **actual disposable project path**, load into CodeMirror with language support, show path/title, dirty state, save status and errors. Never use mock fixtures in production unless explicitly toggled as demo.
3. Edit and save to disk through **allowlisted Rust/Tauri filesystem commands** using safe path normalization, canonical path/root checks, Windows case-insensitive/symlink/junction tests, path traversal handling and async cancellation. Choose an appropriately narrow API surface; Tauri fs plugin is optional, not a security bypass.
4. Track file disk version/mtime/hash or equivalent baseline. On external file mutation or agent edit, present actual conflict choices, preserve unsaved content, and avoid blind overwrite.
5. Implement AI diff per hunk or the smallest honest supported review workflow. Review must show true baseline/current data, Accept/Reject must have verified state transitions, and switching Agent/Split/Editor/Diff must not reset buffer or show an empty merge view unexpectedly.
6. Test with at least: open/read, modify/save/reload, unauthorized traversal rejected, external edit conflict, user dirty buffer vs agent edit, CRLF/UTF-8, deletion/reopen and cancel navigation with unsaved buffer.

**PASS evidence:** native file-system before/after hashes, reproducible test fixture, screenshot editor and diff with real data, failed unauthorized path reads logged without secrets. An editable CodeMirror fixture is not sufficient.

### Gate C. Providers, accounts, model selection and real request

**Worker owners:** R3 + R1 + R6.

1. Inspect the **exact pinned/current OMP/cnp-engine protocol**, available provider login endpoints, stored profile behavior, model listing/get_state and current routing support. Do not assume 9Router UI feature names imply a matching cnp RPC function.
2. Distinguish provider authentication categories: actual OAuth/desktop browser flow supported by the provider, API-key flow, available free-tier/auth modes and custom providers. **If a provider has no authorized direct OAuth flow, do not present it as operational Connect account.** Disable, label unsupported or provide a legitimate supported path; don't scrape third-party private tokens.
3. OAuth should use system browser or supported native external-auth flow, state/PKCE/device code as required, safe callback/redirect handling and engine secure credentials. No credentials in React state persisted to localStorage or browser console. Multiple accounts only if supported and isolated correctly.
4. API key and custom provider must use isolated secure backend storage and explicit user action. Preserve existing global OMP/9Router profiles, never overwrite. Show per-account connection validity/expiry where API supports it.
5. Model dropdown must reflect actual discoverable/available models; model choice applies to the correct active session. Thinking levels only for supported model/provider combinations.
6. Routing presets `Balanced`, `Fast workers`, `Review first` are **UI examples until implemented and verified**. If combo/fallback supported, test successful primary request, controlled failure, next fallback and state correction. If unsupported, show clear prototype/disabled state rather than a fake `Test route` success.
7. Execute one real authenticated prompt from within native canoPi and show streamed model response, with usage/context metadata only where reported by engine.
8. Test logout/disconnect, expired auth, invalid API key and switching accounts while a session is active.

**PASS evidence:** provider capability matrix, redacted login callback logs, model list from engine, successful native prompt and fallback test if supported. Never claim all 33 catalog entries are real connectors merely because cards are visible.

### Gate D. Native interactive ConPTY terminal

**Worker owners:** R5 + R6.

1. Implement true terminal session start, stdin input, stdout/stderr or PTY stream, ANSI terminal rendering, process exit and cancellation for Windows. Use a proven PTY adapter/ConPTY API compatible with current host architecture rather than fake `command -> string` stdout.
2. Support CWD scoped to authorized project; differentiate agent tool process from user terminal session. Do not inherit unsafe global env secrets unless explicitly permitted.
3. Test actual terminal typing, `pwd`/PowerShell equivalent, Unicode, Ctrl+C, window resize, long output, process exit, terminal close, app quit/reopen and zombie-process cleanup.
4. Ensure the activity dock can show log events, but **never call it an interactive terminal** until real stdin/PTY is tested.

**PASS evidence:** native Windows screen/video/screenshot with real command, transcript of input and resulting output, exit cleanup evidence and automated PTY tests.

### Gate E. Three layout modes, state integrity, worker and Kanban

**Worker owners:** R4 visual + R7 logic only if needed + R6.

1. Do not rebuild the 27 reported `MATCH` surfaces without cause. Fix the **7 PARTIAL + 1 MISSING** from actual audit with source selector, component path, change and before/after screenshot.
2. Test Agent Focus, Split (live resizable), Editor Focus (working CodeMirror + compact agent). Confirm same project/session, running turn, pending approval, draft and unsaved buffer survive repeated mode switching.
3. Validate one main-agent node per actual main agent, worker parent links, tool activity and task associations. Use stable identifiers; no duplicate React keys or synthetic status resets.
4. Test sidebar with real projects/sessions, rename/delete only when available and user-authorized, no stale history for another project.
5. Confirm Kanban is a projection of actual TODO state or transparently a stale/offline snapshot. No independent pretend drag-drop persistence.
6. Confirm all visible actions have an effect, truthful disabled state, and no redundant navigation controls.
7. Run visual comparisons against the approved HTML at **same viewport, same seed/fixture**, with screenshots for Home, Agent, Split, Editor, Kanban, Settings Providers/Models/Routing, File Explorer and responsive view.

**PASS evidence:** per-surface audit updates, screenshots paired and named consistently, Playwright/UI tests (QA-only), manual native UX confirmation. Gemini Flash examines visual consistency, but its judgment alone cannot certify functional behavior.

---

## 6. Operational truthfulness and simulated data policy

The previous UI screenshot showed `Demo connected` and the report stated six connected providers in demo. That is legitimate **only in an explicitly selected preview/demo**. Production startup must not inherit it. Implement a strict `runtimeMode` or equivalent distinction with typed state:

- `native_connected`: confirmed Tauri IPC + engine handshake.
- `native_disconnected`: native host exists but engine unavailable; show sanitized cause + reconnect action.
- `preview_demo`: browser-only intentional simulation, conspicuously labeled and isolated.
- `unsupported`: current selected feature unimplemented or not supported; show truthful controls.

No silent fallback from disconnected to synthetic chat responses, fake sessions, fake model counts, fake provider logins, pretend file saves, or fake ConPTY. Browser-only preview should not spam full-width warnings or duplicate toasts, but must be honest.

---

## 7. Technical guardrails and security requirements

- Respect Tauri v2 capabilities, deny-by-default, and filesystem scopes. Never expose arbitrary unrestricted native file-write or shell commands to untrusted frontend input.
- Scope files by canonical project root and explicit user approval. Reject traversal, symlink/junction escapes and mismatched project/session capability; preserve UTF-8 and Windows CRLF where practical.
- Keep credentials in supported secure storage, outside web UI console and public exports. OAuth callback CSRF/state validation is mandatory when applicable. Never obtain proprietary auth credentials by reverse engineering another app's private cache.
- Do not change installed 9Router/OMP profiles, default system paths, Windows registry, shell profile, system environment or global MCP settings without approval.
- Each worker uses a bounded lease/worktree; parent checks collision before merge. For Windows build under WSL, avoid filesystem 9P performance/locking issues by using a local NTFS `CARGO_TARGET_DIR` as documented and tested.
- No `rm -rf`, Git hard reset/force-push, deleting worktrees or uninstalling software without explicit scope and approval. Scratch cleanup requires ownership proof.
- Source-licensed third-party components must retain notices. Do not transplant proprietary Claude Code/9Router extracted internals. Treat all REA performance claims as hypotheses needing controlled measurement.
- Do not treat prompt caching as 100% guaranteed, arbitrary custom static delimiter as an API primitive, ToolSearch 70% savings as measured, Memvid zero-lock contention as solved, or a token-saver slider as an honest monetary savings tracker without real measurements.

---

## 8. Measurable definition of done and the order of proof

### Ordered acceptance run

Run these against native Windows canoPi and disposable safe data. Collect evidence per action. This order matters because later features depend on earlier ones.

1. Confirm repository baseline/leases, compile React and Tauri without unhandled errors. App reports `0.0.1` and launches as genuine Tauri.
2. Start bundled `cnp-engine`, complete `rpc-ui` handshake, show real Connected state; deliberate disconnect displays real error and reconnection works.
3. Open an actual disposable folder project. File explorer shows genuine nested files, not fixture `welcome.ts`.
4. Create a real new session and send a real prompt using an authorized supported model. Observe genuine streamed response, tool events, context state if available, and Stop Turn.
5. Open a real source file, edit in CodeMirror, save to disk, close/reopen and compare bytes/hash. Verify safe handling of user buffer and external changes.
6. Review a real AI change as diff, accept/reject supported hunks, exercise conflict and confirm no silent data loss.
7. Verify worker parentage, actual tool activity, steer/cancel separately from Stop Turn; verify Kanban TODO source-of-truth and stale-state indicator.
8. Configure a legitimately supported provider via native OAuth/API key; select model; verify actual prompt works. Test failure and disconnect; route fallback only if supported.
9. Open native terminal, type a real command, Ctrl+C a running job, resize and close cleanly.
10. Switch Agent/Split/Editor repeatedly during draft, running stream and dirty editor state; no state loss.
11. Close/reopen desktop, check allowed session/project/editor persistence and no orphaned engine/PTY processes.
12. Run a clean native Windows build and, **if all prerequisites are satisfied**, create an actual NSIS setup executable. Install and verify app registration, Start Menu, launch, and uninstall on a disposable Windows environment; Keep data default and explicit Delete data option must not delete user project source or unrelated OMP profile.

### Gate status semantics

`PASS` = requirement proven through a reproducible check in the correct environment and matching observed logs/screenshots.  
`FAIL` = requirement executed and failed with a reproducible defect.  
`BLOCKED` = external prerequisite prevents execution, with exact cause, action required, and owner.  
`PARTIAL` = some subfeatures shown, but contract not fulfilled.  
`NOT RUN` = no test performed; never convert to PASS.

Never claim a Windows `.exe` installer exists until actual Windows compilation succeeded, file exists, PE header/build signature/installer metadata checked, and installation smoke test run. The HTML prototype is not release proof; screenshot comparison and unit tests have separate statuses.

### Test evidence required

- Initial source hash/commit, current route/delegation capabilities and worker IDs.
- Command executed, sanitized stdout/stderr snippets, exit code, environment/OS, timestamp and commit.
- Screenshots from native app for engine connected, Agent, Split, Editor, Files, Diff, Providers, Routing, terminal and uninstall if available. Label browser-only reference screenshots clearly.
- Names/paths of actual changed files and test fixtures, test counts by category (unit, integration, UI, native).
- On failure, reproduction steps and suggested next worker assignment, not “just retry later”.
- Memory/benchmark claims must include method and sample size. Do not invent baseline, cache-hit %, latency, RAM savings or token savings.

---

## 9. Mandatory saved reports and repository hygiene

Keep final reports inside the actual private repository, not only Hermes VM scratch folders or chat messages.

- `docs/DELEGATION_EXECUTION_LOG.md`: Hermes rules discovered, model aliases verified, task IDs, worker role, owned files, start/end, result, review and retry/steer history. Record only redacted config data.
- `docs/NATIVE_BASELINE_AUDIT.md`: starting state, current branch/commit, verified parity gaps, actual runtime support.
- `docs/UI_V3_PARITY_AUDIT.md`: update all 36 surface rows after testing, including screenshots/tests; don't overwrite history of prior findings without trace.
- `docs/NATIVE_INTEGRATION_ACCEPTANCE.md`: gate-by-gate PASS/FAIL/BLOCKED/PARTIAL/NOT RUN, environment, native evidence links, exact blockers and final readiness.
- `docs/ENGINE_PROVENANCE.md`: pinned engine SHA/patchset, bundled binary information, compatible RPC protocol, licensing.
- `NOW/canoPi-desktop.md`: update current project snapshot **in place**, without duplicating obsolete history. Keep `INDEX.md` accurate and add actual changes to `CHANGELOG.md` under correct version constraints.
- Optional `release/` artifacts: only real installer/source package if actual build passes; never stub `.exe`.

Protect private/public separation. Use existing `scripts/export-public-source.mjs` only in a preview/dry-run when explicitly needed; no automatic public publish or sending REA reports to the public repo. Preserve Git history and commit meaningful, verified changes with clear messages. If the owner hasn't granted push access in this task, do not silently push.

---

## 10. Runtime execution discipline and anti-loop protection

1. Initial briefing from parent should be **brief**: verified repo, selected routes, active worker count, ownership map, and first delegate IDs. Do not produce a fresh lengthy plan as the main response.
2. Immediately **invoke actual native delegation tools** with bounded jobs. Text saying “delegated 4 agents” without returned native task IDs is insufficient.
3. Use Hermes-native progress retrieval and task logs; don't poll more frequently than useful or repeatedly send “tes”/SSH commands without changing inputs. If repeated failures occur, establish root cause, apply a concrete delegated fix or request the one missing permission.
4. Set reasonable task budgets and timeouts according to **Hermes live rules**. If work exceeds context budget, write durable handover in repo and resume without recreating work or replacing workers.
5. Maintain concurrency below actual resource/role limits; prevent project file collisions; handle worker cancellation with cleanup.
6. When a worker returns, **independently verify** files and tests before promoting to integrated. If task says completed but a required file is absent, it is not complete.
7. Keep a running acceptance matrix. Report milestone progress only when meaningful, not after each SSH poll. Distinguish saved code, compiled code, executed runtime, and native acceptance.
8. Don't ask the owner for routine code choices already settled. Ask only for a genuine external approval/access secret block, and only the minimum information/action needed. Do not ask user to paste API tokens in chat.
9. If a release blocker cannot be solved inside current access, leave the checkout in a reproducible, cleanly documented state and **say not finished**. Never manufacture test evidence or installer.
10. At all times, parent remains **operator/architect/reviewer**, the implementation work happens through authorized specialized delegates.

---

## 11. Final report format (required, not optional)

In the final user response, report in Indonesian, compactly but with evidence:

1. Verified repository/branch/commit and exact Hermes delegation routes used.
2. List of delegate IDs, role/model, module, what actually changed, what was reviewed.
3. UI parity result with 36 rows accounted for, and remaining PARTIAL/MISSING/BLOCKED if any.
4. Native gate statuses A through E plus installer readiness; exact commands and proof files.
5. Native Windows screenshots and paths to reports/artifacts that actually exist.
6. What is usable right now versus what is still blocked; no vague “almost done”.

**Stop condition:** Do not stop at audit, code stubs, a passing Vite build, a beautiful screenshot, or unreviewed worker completion. Continue delegating bounded fixes and validating until the native vertical slice gates pass or a genuine access/credential/hardware blocker is demonstrated. If a blocker remains, preserve work and return only the precise blocker instead of pretending completion.

### Execute now

**Read this entire file, read CURRENT Hermes delegation rules and actual model-routing configuration, audit existing workers and the private repo, checkpoint, then delegate the bounded native tasks to verified worker routes. The main agent stays an operator and reviewer. Visual work to the configured Gemini Flash route; code/logic/native work to the configured worker route. RealHands MCP prohibited. No unsolicited PRD or design rebuild. Finish implementation and prove it in native Windows canoPi.**
