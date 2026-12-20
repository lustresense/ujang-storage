# Canvas & DOM Overlay Pointer Events in Playwright

## Stacking Context & Pointer Interception
When overlaying DOM UI controls on top of a WebGL / HTML5 Canvas game engine (e.g. KAPLAY, Phaser, Pixi):
- Setting `#ui-root { pointer-events: none; }` allows canvas gameplay clicks to pass through transparent UI areas.
- **Gotcha**: Child UI containers (such as `.hud`, button toolbars, and modal overlays) inherit `pointer-events: none` by default.
- If an automated Playwright runner attempts to click `#draw` or other HUD buttons, Playwright's hit testing reports:
  `<canvas id="game"> intercepts pointer events`
- **Fix**: Explicitly set `pointer-events: auto;` on all interactive UI containers and buttons, and ensure `#ui-root` has a higher `z-index` (e.g. `z-index: 10;`) than the canvas.

## CDP Multi-Touch Dispatch (`Input.dispatchTouchEvent`)
When simulating multi-touch interactions via Chrome DevTools Protocol (CDP):
- `session.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': [...]})`
- The `touchPoints` array in a `touchEnd` event specifies the points that are **ending** (lifting off), NOT the remaining touches on screen.
- Passing the currently held touch in `touchEnd` signals to Chromium that the held button has been released.
- To release touch point A while holding touch point B, dispatch `touchEnd` with `touchPoints: [point_A]`.
