# Mobile Browser Visual QA Traps & Acceptance Anti-Patterns

Lessons learned from real mobile UI audit failures where worker agents claimed 100% completion based on unit tests or isolated builds while live UX was severely broken:

## 1. Splash Screen & Intro Loader Lockout
- **Trap**: Fullscreen overlay (`z-index: 1000`) with GSAP timeline (e.g. 4.5s) blocks every navigation or fails to unmount.
- **Verification**: In Playwright test, wait for budgeted bumper time, then explicitly assert `document.querySelector('[class*="overlay"]') === null` before interacting or taking screenshots. Never screenshot during splash unless verifying splash itself.

## 2. Floating Dock Overlap & Scroll Clipping
- **Trap**: Fixed bottom navigation pill (`position: fixed; bottom: ...`) covers the bottom-most buttons/cards ("Buka mushaf", "Jadwal salat", footer pagination) because the scroll wrapper lacks bottom clearance.
- **Verification**: Scroll to bottom (`window.scrollTo(0, document.body.scrollHeight)`) and verify with `boundingBox()` that the bottom-most interactive element's `y + height` does not collide with the dock's `y`. Page containers MUST have `padding-bottom: calc(110px + env(safe-area-inset-bottom, 0px))`.

## 3. Optical Parity & Computed Style Inspections
- **Trap**: A worker marks a button as "styled" in JSX, but CSS inheritance or utility resets wipe its border (e.g. `border: 0px none`). Visually, a primary solid pill sits next to a bare floating text link, destroying optical balance.
- **Verification**: Inspect `window.getComputedStyle(button)` directly. Assert `borderRadius === '999px'` and `borderWidth !== '0px'` for outline pill buttons.

## 4. Unescaped Unicode Escape Literals in JSX Text
- **Trap**: In JSX children text, writing `\u2019`, `\u0633`, or `\u2705` treats the backslash literally, printing `\u2019` or `u0633` on screen.
- **Verification**: Assert that `document.body.innerText` does not contain `\u` or regex `\\u[0-9a-fA-F]{4}`. Use direct UTF-8 characters or JSX expression `{'\u2019'}`.
