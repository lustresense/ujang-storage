# Visual QA Workflow Quick Reference — PA Orchestrator

## AGY Visual QA Prompt Template

```
AGY_MODEL: gemini-3.7-flash-high
ROLE: Worker (Browser QA + Visual Regression + Defect Fix)
Workspace: <project_root>/implementation

CURRENT VERIFIED STATE:
- Typecheck: PASS
- Unit tests: PASS (<N>/<N> tests, <M> suites)
- Build: PASS (static export to out/)
- E2E: PASS (<X>/<X> checks)

OBJECTIVE:
Run canonical production preview from actual build, execute comprehensive browser/headless Playwright QA against entire core flow, capture screenshots, inspect console/runtime errors, validate visual rendering, and fix any clear reversible engineering defects found.

CORE FLOWS TO VERIFY:
1. Level entry → cards visible with stage tags
2. Drawing canvas → pointer drawing, stroke submission, empty rejection
3. Top-3 prediction → exactly 3 items, confidence % rendered
4. Decision UI → Accept / Correct / Override all functional
5. KAPLAY gameplay → Solid / Fallback / Hazard / Unresolved consequence paths
6. Fail/retry → empty drawing rejection, redraw from evaluation, provider error handling
7. Completion → stage complete, cycle tracking, repeat cycles

REQUIRED CHECKS:
- Browser console: ZERO critical errors
- KAPLAY rendering: canvas visible, objects spawn correctly, collision/physics, scene transitions, overlays/z-index, canvas sizing responsive
- Viewports: desktop (1280x720) + mobile (390px) — no horizontal overflow, no clipping
- Synthetic MediaPipe injection works — DO NOT claim physical camera verified
- All interactive elements reachable, focusable, keyboard accessible

SCREENSHOTS REQUIRED:
- Level selection, drawing (empty + stroke), Top-3 panel, Decision (Accept/Correct/Override)
- KAPLAY: solid bridge, fallback bridge, hazard, unresolved/override
- Stage complete, empty rejection, redraw flow, provider error
- Mobile (390px): level entry, drawing, evaluating, gameplay + overlay

DEFECT HANDLING:
- Clear reversible engineering defect: fix in-scope, rerun typecheck + tests + build + relevant browser checks
- Requires product/creative decision or physical hardware: STOP, document as HUMAN_QA_REQUIRED

MODEL ROUTING:
- Routine → gemini-3.7-flash-high
- Hard defect → gemini-3.1-pro-high
- NO Claude/GPT while pool exhausted
- NO Hermes while AGY available

DONE CRITERIA:
1. All core flow steps verified with screenshots
2. Zero critical console errors
3. Viewport regression check PASS
4. Typecheck + tests + build PASS after any fixes
5. Worker artifacts complete
6. Screenshots saved to .ops/results/<TASK_ID>/screenshots/
```

## Mobile Viewport Fix Pattern (Reusable)

### Problem
KAPLAY 3001 initializes canvas with inline `style="width: 800px; height: 380px"` causing horizontal overflow on mobile viewports.

### Solution
Add to `app/globals.css`:

```css
.game-canvas, #game-canvas {
  width: 100% !important;
  max-width: 100% !important;
  height: auto !important;
  aspect-ratio: 800 / 380;
}

@media (max-width: 760px) {
  .overlay {
    width: 100%;
    max-width: 100%;
  }
}
```

### Verification
```javascript
// In Playwright test
await page.setViewportSize({ width: 390, height: 844 });
const overflow = await page.evaluate(() => 
  document.documentElement.scrollWidth <= window.innerWidth
);
expect(overflow).toBe(true);
```

## AGY Pool Status Check

```bash
# Check available models
agy models

# Check current quota (if CLI supports)
# Watch for: "Individual quota reached. Please upgrade... Resets in XhYmZs"
```

## Screenshot Naming Convention

```
01_level_selection.png
02_drawing_canvas_empty.png
03_drawing_canvas_with_stroke.png
04_top3_prediction_panel.png
05_decision_panel_accept_state.png
06_decision_panel_correct_state.png
07_decision_panel_override_state.png
08_gameplay_solid_bridge.png
09_gameplay_fallback_bridge.png
10_gameplay_hazard_consequence.png
11_gameplay_unresolved_fallback_override.png
12_stage_complete.png
13_empty_drawing_rejection.png
14_redraw_flow.png
15_provider_error_handling.png
16_mobile_viewport_390px_level_entry.png
17_mobile_viewport_390px_drawing.png
18_mobile_viewport_390px_evaluating.png
19_mobile_viewport_390px_gameplay.png
```

## HUMAN_QA_REQUIRED Tags

Document in REPORT.md when:
- Physical hardware required (webcam, microphone, GPS, etc.)
- Product/creative decision needed (visual design, copy, UX flow)
- Credential/authentication flow requiring real accounts
- Destructive/financial actions

Format:
```
## Out of Scope / Human QA Notes

- **Physical MediaPipe Camera Verification:** Automated suite validated synthetic hand gesture injection via test hooks. Real-world physical webcam illumination, hand distance, and camera permissions remain flagged for **HUMAN_QA_REQUIRED** manual testing on actual hardware.
```