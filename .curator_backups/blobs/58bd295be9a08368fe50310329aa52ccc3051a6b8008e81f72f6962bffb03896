---
name: visual-reference-implementation
description: Use when implementing a UI from supplied visual references.
version: 1.0.0
metadata:
  hermes:
    tags: [web, ui, visual-reference, interaction, acceptance]
    related_skills: [web-application-delivery, visual-qa-playwright, dogfood]
---

# Visual Reference Implementation

Use for implementing a supplied SVG, screenshot, image, design export, or HTML prototype in an existing web application while preserving live interactions.

## Invariants

- A visual reference describes appearance; it does not automatically redefine product behavior.
- Existing interaction behavior is part of the deliverable. Preserve it unless the user explicitly changes it.
- A build or unit test cannot prove visual fidelity. A worker summary cannot prove a change.
- A stale/pre-change screenshot is a failed visual acceptance check.
- Synthetic camera/hand input validates software paths only. Do not claim physical-device validation from synthetic hooks.
- Never render nonfunctional controls as if they work. A toolbar legend is informational/non-interactive unless wired to the actual action. Do not map a tool icon to an unrelated destructive action.
- Mark unsettled product behavior as provisional; do not silently invent it.
- Keep user updates concise: concrete mismatch, verified evidence, next step/blocker. Do not narrate intent as implementation.

## Workflow

1. Recover the exact source artifact and inspect its dimensions, layers, labels, and colors. Preserve the original in the project when appropriate.
2. Inspect current runtime, source component, tests, and git diff before editing. Identify the active screen and all related handlers.
3. Write two separate acceptance lists:
   - **Visual:** composition, hierarchy, alignment, colors, typography, responsive behavior.
   - **Behavior:** pointer/touch, camera/hand input, cursor, draw/release lifecycle, undo/redo/erase, submit, navigation, error/fallback behavior.
4. Explicitly freeze out-of-scope screens/files. Limit worker scope to the active target and its scoped styles; do not let a reference-based screen update rewrite neighboring onboarding/gameplay flows.
5. Translate SVG into TSX/vector markup and scoped CSS, not a raster screenshot, unless the user explicitly requests a static image. Keep semantic controls, accessible labels, and active states.
6. For each visible tool, verify its actual action. Remove false affordances or present them as an explicitly non-interactive legend. Do not add placeholder clickable swatches or imply unavailable redo/color/gesture support.
7. Independently inspect exact diff. Test actual pointer/touch event flow and hand-state mapping at the source seam. Verify smoothing/filter timestamp units, resets, tracking-loss stroke termination, and cursor layering rather than trusting names/comments.
8. Run focused tests, full test suite, typecheck, production build, and relevant E2E. Then capture a fresh runtime screenshot at target desktop and mobile viewports and compare it directly against the source reference.
9. Separate evidence categories in reporting: source diff, automated software-path tests, rendered runtime, deployed endpoint, and physical-device QA. Report only what each category proves.
10. Deploy only through the project's established canonical service/endpoint. Do not invent alternate tunnels or preview routes to work around a failed verification.

## Acceptance checklist

- Correct screen/component changed; frozen screens unchanged.
- Visual composition matches reference at desktop and remains usable on mobile.
- Existing actions remain wired and testable.
- Every displayed control has truthful semantics and behavior.
- Cursor/input state and stabilization verified in implementation and tests.
- Fresh screenshot is the updated screen, not a stale build.
- Tests/build/E2E pass, with synthetic vs physical checks clearly distinguished.
- Final report names exact changed files, evidence, remaining provisional behavior, and blockers.

## References

- `references/canvas-interaction-contract.md` — hand/pointer drawing and stabilizer review checklist, including the distinction between software simulation and physical webcam verification.
