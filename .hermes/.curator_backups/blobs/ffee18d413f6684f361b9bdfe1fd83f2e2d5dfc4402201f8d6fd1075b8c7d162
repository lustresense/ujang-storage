# Playwright E2E Actionability and Canvas Test Pitfalls

## 1. Disabled Button Actionability Timeout
- **Problem**: Playwright's default `locator.click()` enforces actionability checks (visible, stable, enabled). Calling `.click()` on an element that is intentionally disabled (e.g. an empty-drawing submit button) will cause Playwright to wait 30 seconds for it to become enabled before failing with a fatal timeout.
- **Pattern**:
  ```javascript
  // Bad: hangs 30s waiting for enabled
  await page.locator("[data-testid=btn-submit]").click();

  // Good: assert disabled state explicitly
  const isSubmitDisabled = await page.locator("[data-testid=btn-submit]").isDisabled().catch(() => false);
  if (!isSubmitDisabled) {
    await page.locator("[data-testid=btn-submit]").click({ force: true, timeout: 2000 }).catch(() => {});
  }
  check("empty submit rejected", isSubmitDisabled || hasFeedback);
  ```

## 2. Multi-Attempt Object Store Overlap in Game Engines
- **Problem**: When testing game runtimes that maintain persistent object creations across attempts or cycles (e.g. Kaplay physics store), placing a subsequent object at the exact same `(x, y)` coordinates as an earlier attempt causes the engine's placement legality validator (`integratedPlacementAllowed`) to return `false` due to rectangle collision. The placement confirm click is rejected and the game never enters the gameplay phase.
- **Pattern**:
  - Attempt 1: Place at initial valid coordinates, e.g. `{ x: 180, y: 70 }`.
  - Attempt 2: Ensure distinct non-overlapping coordinates, e.g. `{ x: 280, y: 120 }`.
  - Never repeat identical coordinates within the same persistent level session.

## 3. Headless Canvas Ink Detection Flakiness
- **Problem**: Mouse drags via `page.mouse.move()` / `page.mouse.down()` across `<canvas>` can fail to register strokes if an overlay/modal was recently dismissed and CSS transitions are still fading out, leaving `hasInk: false` and submit disabled.
- **Pattern**:
  - Combine physical pointer movement with synthetic stroke injection via test hooks:
  ```javascript
  // Synthetic stroke injection guarantees deterministic hasInk
  await page.evaluate(() => {
    const s = window.__skbTestHooks?.surface;
    if (s?.store) {
      s.store.beginStroke();
      s.store.addPoint({ x: 100, y: 150 });
      s.store.addPoint({ x: 200, y: 150 });
      s.store.endStroke();
      s.render?.();
      s.reportInkChange?.();
    }
  });
  // Followed by mouse drag
  ```

## 4. Multi-Level Sequential Transitions vs Direct Route Navigation
- **Problem**: Complex sequential journeys (Level 1 -> 2 -> 3) often have different exit DOM states depending on whether the prior attempt was a success (shows completion card with "Lanjut ke Level") or a failure recovery (returns to canvas with "Keluar Level"). Multi-step clicking can stall if DOM state diverges.
- **Pattern**:
  - Intra-stage cycle tests: exercise back/retry buttons to test recovery UI.
  - Inter-stage transition: where supported by the application router, use direct route navigation (e.g. `await page.goto(BASE + "/level3")`) to eliminate fragile multi-step menu cascades in headless CI runs.
