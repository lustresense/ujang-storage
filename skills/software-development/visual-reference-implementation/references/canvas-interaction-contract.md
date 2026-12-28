# Canvas Interaction Contract Review

Use alongside `SKILL.md` when a visual redesign includes pointer, touch, or webcam hand drawing.

## Separate appearance from behavior

- Derive coordinates, palette, modules, and hierarchy from the supplied design file itself.
- Recover the current interaction contract from source/tests and explicit user decisions; do not infer gesture semantics from icon artwork.
- Preserve all currently supported behavior unless explicitly changed. Distinguish confirmed behavior from proposed gestures.

## Input lifecycle checks

### Pointer and touch

- Pointer move updates the visible nib position.
- Pointer/touch down starts a stroke; move appends points; up/cancel ends it.
- Pointer leave clears hover only when no stroke is active.
- Touch remains usable with `touch-action: none` only on the drawing surface.
- Check pointer capture/loss and mode-switch cleanup so strokes never bridge discontinuities.

### Hand tracking

- Confirm which landmark controls cursor and which distance/scale defines pinch.
- Filter cursor coordinates before feeding both visible cursor and stroke points, using a monotonic timestamp in the units expected by the filter.
- Pinch begins a stroke once; release ends it once. Tracking loss must end the stroke and reset filter state to avoid jump lines after reacquisition.
- Verify hysteresis thresholds and border transitions to prevent accidental activation; do not claim perfect reliability.
- A software-injected landmark sequence is not a physical camera test.

### Cursor feedback

When this contract is explicitly active, preserve the user's exact requested minimal states (e.g. small circle with hover/near/drawing colors and no ornamental reticle). Keep a consistent CSS-pixel size across states; account for canvas backing-store DPR when rendering to canvas. Cursor must render above ink and must not intercept input.

## Stabilizer review

- Confirm the exact implementation, not the class name/comment. A prior session may have only an EMA despite plans to use One Euro.
- Test first-sample pass-through, smoothing of stationary jitter, reduced lag during faster movement, timestamp monotonicity, reset after tracking loss, and independent X/Y state.
- Apply filtering at a single intentional stage. Avoid double-filtering coordinates in both session and drawing surface without an explicit design.
- Curve interpolation/decimation is a separate stroke-rendering concern from landmark stabilization. Do not report Catmull-Rom, Bézier fitting, or speed-adaptive taper unless implemented and tested.

## Tool legend integrity

- Every clickable tool invokes the named behavior and has a specific test.
- An eraser must erase near the cursor; it must never call canvas-wide clear.
- Undo and redo are distinct actions; do not duplicate one under two icons.
- Color swatches must change stroke color or be visibly non-interactive / labeled provisional.
- Gesture legend icons are not screen targets if the intended NUI design requires the user's hand to stay in the camera sweetspot. Never make reaching to UI the accidental interaction model.
- Destructive or unsettled gesture mappings remain provisional until explicitly decided.

## Runtime evidence

- Capture a fresh screenshot after rebuilding/restarting the canonical project runtime, then compare against the original source reference.
- Check desktop composition and mobile reflow; ensure fixed overlays don't block canvas input.
- Exercise pointer drawing and all wired controls via browser automation.
- Report separately: unit/E2E synthetic tests, rendered screenshot, actual camera permission/stream, and real-hand interaction. Mark any unavailable physical test `HUMAN_QA_REQUIRED`.

## Common failure pattern

A green build/E2E can coexist with a runtime still showing the old centered card if the wrong process serves the page or built assets are stale. Verify current service, origin response, and public canonical endpoint independently before calling the change live. Never create an alternate tunnel to hide a stale deployment.