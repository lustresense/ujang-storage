# CSS Transforms and Fixed Modals Trapping (Containing Block Pitfall)

## The Bug Pattern
- A modal backdrop or bottom sheet (`.backdrop`, `.sheet`) uses `position: fixed; inset: 0; z-index: 75`.
- The modal is rendered inside a page component (e.g., `<section className="page">` or inside an animated page container).
- The parent container has a CSS transition, GSAP animation, or keyframe animation (such as `animation: appear 0.2s ease both` with `@keyframes appear { from { transform: translateY(5px); } to { transform: none; } }`) that leaves a computed `transform: matrix(1, 0, 0, 1, 0, 0)`.

## The W3C Containing Block Trap
- According to the W3C CSS Transforms Module Level 1 specification:
  > Any element with a computed value of `transform` other than `none` acts as a **containing block** for all descendants, including those with `position: fixed` or `position: absolute`.
- Consequently:
  1. The `.backdrop` element's bounding box is constrained to the transformed `.page` container instead of the browser viewport.
  2. If the page is long (e.g. height 910px on an 812px viewport), the bottom edge of `.backdrop` sits at 910px.
  3. Modals styled with `display: grid; place-items: end center` (or `align-items: end`) place the `.sheet` at the bottom of the container (e.g., y = 525px to 922px).
  4. The sheet is pushed completely below the mobile screen edge and behind the browser's bottom navigation / Safari address bar.
  5. The user sees the page content blur (because `.backdrop` is rendered), but the modal dialog itself appears missing / never pops up.

## The Solution
1. **React / Preact Portals (`createPortal`)**:
   - Always render overlay modals, bottom sheets, and drawers into `document.body` via `createPortal(modalElement, document.body)`.
   - This ensures the modal is hoisted outside all application containers, avoiding stacking contexts and transform containing blocks.
2. **Root Shell Placement**:
   - Alternatively, mount top-level modals at the root `AppShell` level alongside persistent navigation docks, outside of route containers that have enter/exit motion animations.
