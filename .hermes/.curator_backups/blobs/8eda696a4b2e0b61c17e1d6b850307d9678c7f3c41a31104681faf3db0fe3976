# Living Revisions & Mandate Tracking (REVISIONS.md / OWNER_MANDATES.md)

Guidelines for navigating, auditing, and debugging features across multi-agent handoffs in repositories using living mandate logs.

## 1. Role of REVISIONS.md and OWNER_MANDATES.md
When multiple AI agents (e.g., Claude Code, Hermes, subagents) work on a project across sessions:
- **`OWNER_MANDATES.md`**: Chronological, append-only transcript of Owner's explicit verbal/text instructions in Owner's own words.
- **`REVISIONS.md`**: Living task and status ledger mapping each Owner mandate (e.g., `R12-05`, `R11-04`) to implementation status, exact target criteria, and evidence notes.
- **Key Status Distinctions**:
  - `SELESAI`: Verified end-to-end on target environment/hardware.
  - `SELESAI-BELUM-KAMERA` / `SELESAI-BELUM-DICEK-BROWSER`: Unit tests pass with synthetic stubs (e.g., Vitest + mock landmarks), but **NOT TESTED on physical hardware or live webcam**.
  - `JALAN`: In progress.
  - `BLOKIR` / `TERTUNDA`: Blocked on external dependency.

## 2. Mandatory Preflight Before Debugging or Refactoring
When the Owner reports a failure, regression, or asks "kenapa fitur X gak jalan":
1. **Locate and inspect `REVISIONS.md` immediately**:
   - Do not guess the requirements or assume the current code represents the intended design.
   - Search for the revision ID governing the feature (e.g., `R12-05` for wave detection and face anchoring).
2. **Identify uncalibrated initial values**:
   - Check if the previous agent left notes like *"Nilai area wajah masih nilai awal"* or *"Ambang baru belum diuji dengan kamera asli"*.
   - Synthetic unit tests often pass because mocks use idealized coordinates (e.g., hand placed high above head, mathematical sine wave) that real human gestures do not match.
3. **Preserve Owner constraints**:
   - Do not simplify away core security or filtering requirements (e.g., anti-bystander locking, face vs. hand distinction) merely to make a single gesture pass.
   - Calibrate the parameters to physical reality and fix architectural flaws (e.g., scheduler deadlocks) rather than deleting the feature.
