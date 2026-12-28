# Design System Token Implementation

When given a formal design system specification (YAML/Markdown tokens for colors, typography, elevation, shapes):

1. **Extract and Map to Variables**:
   - Map colors directly to CSS custom properties (`:root { --color-surface: #f7f5ea; --color-primary: #df6930; --color-ink: #1e2126; }`) and canvas RGB tuples.
   - Do not leave hardcoded legacy or ad-hoc hex values across secondary modules/modals.

2. **Neobrutalism / Tactile Papercraft Rules**:
   - **Borders**: Heavy 3px solid ink contours (`#1e2126`) on all physical foreground modules.
   - **Elevation**: Solid zero-blur comic hard shadows:
     - Small elements (buttons, badges): `box-shadow: 3px 3px 0px #1e2126;`
     - Large elements / cards: `box-shadow: 5px 5px 0px #1e2126;`
     - Active/click state: `transform: translate(1px, 1px); box-shadow: 2px 2px 0px #1e2126;`
     - Never use soft blurry shadows.
   - **Stitched Cards**: Inner dashed perimeter border (`2px dashed rgba(30, 33, 38, 0.25)` or `rgba(255, 255, 255, 0.4)` on dark backgrounds).
   - **Ribbon Pennants**: `clip-path: polygon(0 0, 100% 0, 100% 100%, 50% 88%, 0 100%);` with `filter: drop-shadow(5px 5px 0 #1e2126)` on the wrapper.

3. **Remote Worker Iteration Budget**:
   - When delegating to subagents over SSH for multi-file visual/code updates, subagents blow small iteration caps (e.g. 12) during read-only preflight.
   - Ensure `delegation.max_iterations` is set adequately (35+), and instruct workers to operate edit-first rather than reading entire source trees remotely.
