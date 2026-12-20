# Mandate-Guided Debugging & Multi-Agent Living Ledgers

Guidelines for investigating regressions and bugs in projects with multi-agent history (e.g. Claude Code + Hermes) and living mandate documents (`REVISIONS.md`, `OWNER_MANDATES.md`).

## 1. Always Read REVISIONS.md First
When the Owner reports a broken interaction (e.g., "kenapa gabisa waving hand, progress barnya ga nyala"):
- **Do NOT jump directly into pure code analysis** without consulting the project's living mandate ledger (`contexts/can/REVISIONS.md` or repo `REVISIONS.md`).
- **Locate the specific Revision ID** (e.g. `R12-05`, `R11-04`, `R11-13`) to understand:
  1. What the Owner originally requested and how they phrased it.
  2. What the implementing agent noted as completed vs. deferred (`SELESAI-BELUM-KAMERA`).
  3. Any uncalibrated heuristic or starting guess (e.g. *"Nilai area wajah masih nilai awal"*).

## 2. Synthetic Mocks vs Physical Reality
- Previous AI agents frequently mark features as `SELESAI-BELUM-KAMERA` because sandbox environments lack webcams.
- Synthetic unit tests (`vitest` with mock landmarks and fake timers) pass because they use idealized mathematical coordinates.
- In reality, physical webcam parameters (face width, arm reach, hand overlap in front of face) violate tight synthetic thresholds, leading to false rejections (`isPlayerHand: false`).

## 3. Feedback Loop & Responsiveness
- Ensure progress indicators (like circular progress rings) give partial visual feedback during initial motion strokes rather than remaining at 0% until full direction reversals are counted.
- Keep the fix faithful to Owner mandates: preserve anti-bystander protection while relaxing thresholds to match natural human anatomy.
