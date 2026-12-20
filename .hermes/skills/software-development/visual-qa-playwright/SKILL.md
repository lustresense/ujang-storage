---
name: visual-qa-playwright
description: "Automated browser visual QA with Playwright for web apps."
---

# Visual QA Playwright Skill

Automated browser/visual QA workflow for web applications using Playwright against canonical production builds. Covers core flow verification, screenshot capture, viewport regression testing, defect detection/fix, and AGY worker orchestration patterns.

## When to Use

- Final pre-release browser QA against production build
- Visual regression testing across viewports
- Automated core flow verification (user journeys)
- Defect detection and in-scope engineering fixes
- AGY worker orchestration for browser QA tasks

## Core Workflow

### 1. Prerequisites (verify before dispatch)
- Typecheck: PASS
- Unit tests: PASS
- Build: PASS (static export or production build)
- E2E: PASS (if applicable)

### 2. AGY Worker Brief Synthesis

Include in worker brief:
- AGY_MODEL: gemini-3.7-flash-high (routine) or gemini-3.1-pro-high (hard defects)
- CURRENT VERIFIED STATE (all gates PASS)
- OBJECTIVE: run canonical production preview, full browser QA, capture screenshots, fix reversible defects
- CORE FLOWS TO VERIFY (numbered list, app-specific)
- REQUIRED CHECKS (console, rendering, viewports, test hooks)
- SCREENSHOTS LIST (explicit filenames)
- DEFECT HANDLING RULES
- MODEL ROUTING RULES
- DONE CRITERIA (all flows verified, zero critical errors, viewports PASS, all gates PASS, artifacts complete, screenshots saved)

### 3. AGY Pool Routing

| Task Class | Model | Reason |
|------------|-------|--------|
| Routine browser inspection | gemini-3.7-flash-high | High quota, fast |
| Hard integration defect | gemini-3.1-pro-high | Best available AGY pool |
| NO | Claude/GPT family | While 5-hour pool exhausted |
| NO | Hermes coder fallback | While ANY AGY pool available |

Log model switch in RUN_MANIFEST.md with reason.

### 4. Core Flows to Verify (Template)

Adapt per application:
1. Entry/landing → key UI elements visible
2. Primary interaction → input, submission, feedback
3. Decision/branch points → all pathways functional
4. Core consequence/result views → correct rendering
5. Error/recovery paths → graceful handling
6. Completion/confirmation → success states
7. Synthetic test hooks → automated verification paths

### 5. Required Checks

- Browser console: ZERO critical errors (warn/info OK)
- Rendering: key elements visible, positioned correctly, animations/transitions smooth
- Viewports: desktop (1280x720) + mobile (390px) — no horizontal overflow, no clipping
- Synthetic test hooks work — DO NOT claim physical hardware verified
- Accessibility: interactive elements reachable, focusable, keyboard accessible

### 6. Screenshots

Save to `.ops/results/<TASK_ID>/screenshots/` with naming convention:
```
01_entry.png
02_interaction_empty.png
03_interaction_filled.png
04_decision_point.png
05_decision_variant_a.png
06_decision_variant_b.png
07_consequence_a.png
08_consequence_b.png
08_consequence_c.png
09_completion.png
10_error_state.png
11_recovery_flow.png
12_provider_error.png
13_mobile_390px_entry.png
14_mobile_390px_interaction.png
15_mobile_390px_decision.png
16_mobile_390px_consequence.png
```

### 7. Worker Artifacts (Mandatory)

- `WORKER_LOG.md` — chronological: pages visited, actions, errors, screenshots, fixes
- `WORKER_CHANGELOG.md` — files changed/created/deleted, behavior/config changes, reasons, limitations
- `REPORT.md` — objective, result, changed files, verification, pass/fail, unresolved, evidence paths, screenshots list

### 8. Defect Handling

| Defect Type | Action |
|-------------|--------|
| Clear reversible engineering (layout, console error, broken interaction, visual regression) | Fix in-scope, rerun all gates (typecheck + tests + build + relevant browser checks) |
| Requires product/creative decision or physical hardware | STOP, document as `HUMAN_QA_REQUIRED` in REPORT.md, do not fix |

### 9. Orchestrator Verification (Post-Worker)

1. Read WORKER_LOG.md, WORKER_CHANGELOG.md, REPORT.md
2. Inspect actual diff/source
3. Rerun verification independently (minimal sanity check)
4. If PASS → promote to canonical docs (CHANGELOG, WORKING_CONTEXT, TASK_BOARD)
5. If FAIL → REVISION → new worker brief

## Common Patterns

### Mobile Viewport Fix (KAPLAY/Canvas)

**Problem:** Canvas/game engines initialize with inline fixed dimensions causing horizontal overflow on mobile.

**Fix in globals.css:**
```css
.game-canvas, #game-canvas {
  width: 100% !important;
  max-width: 100% !important;
  height: auto !important;
  aspect-ratio: 800 / 380;  /* match engine default */
}

@media (max-width: 760px) {
  .overlay, .modal, .dialog {
    width: 100%;
    max-width: 100%;
  }
}
```

**Verification:**
```javascript
await page.setViewportSize({ width: 390, height: 844 });
const noOverflow = await page.evaluate(() => 
  document.documentElement.scrollWidth <= window.innerWidth
);
```

### Synthetic Test Hooks Pattern

For MediaPipe, WebRTC, WebGL, etc. — inject synthetic data via test-only global hooks:

```javascript
// In app code (test-only)
if (process.env.NEXT_PUBLIC_TEST_HOOKS === '1') {
  window.__testHooks = {
    feedHandLandmarks: (landmarks) => { /* inject */ },
    simulateCameraPermission: () => { /* mock */ },
    // ...
  };
}
```

**Verified in QA:** Use Playwright to call `page.evaluate(() => window.__testHooks.feedHandLandmarks(...))`

**NOT verified:** Physical hardware (webcam, mic, GPS) — tag `HUMAN_QA_REQUIRED`

## Model Quota Management

```bash
# Check available AGY models
agy models

# Watch for quota error:
# "Individual quota reached. Please upgrade... Resets in XhYmZs"

# Strategy: switch to Gemini Flash High first, then Pro High
# Never use exhausted pools
```

## Artifact Structure

```
.ops/results/TASK-<ID>/
├── WORKER_LOG.md
├── WORKER_CHANGELOG.md
├── REPORT.md
├── screenshots/
│   ├── 01_entry.png
│   └── ...
└── RUN-<N>/
    ├── AGY_PROMPT.md
    ├── RUN_MANIFEST.md
    └── AGY_OUTPUT.log
```

## HUMAN_QA_REQUIRED Documentation Format

In REPORT.md:

```markdown
## Out of Scope / Human QA Notes

- **Physical [Hardware] Verification:** Automated suite validated synthetic [feature] injection via test hooks. Real-world physical [hardware/condition] remains flagged for **HUMAN_QA_REQUIRED** manual testing on actual hardware.
```