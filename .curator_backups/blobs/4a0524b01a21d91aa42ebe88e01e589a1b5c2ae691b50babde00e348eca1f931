# Visual Consistency vs Automated QA

## Core Pitfall
Automated testing suites (unit tests, DOM presence assertions, event logs, Playwright interaction scripts) only prove that code runs, handlers fire, and states transition without throwing exceptions. **They do not prove visual fidelity, aesthetic coherence, or design compliance.**

In this project, a build passed all 46 acceptance criteria in automated headless Playwright checks, yet was completely rejected by the user because:
1. The game world used a notebook paper and ink sketch aesthetic, but dialog modals were rendered as generic unstyled web forms with pure white backgrounds, heavy drop-shadows, and bright blue `#2563eb` buttons.
2. The character sprite was tiny (~20px) relative to massive buttons and controls.
3. Terrain had dense, harsh mechanical cross-hatching rather than clean flat surfaces.

## Rules for Visual Reference Work
1. **Never equate automated test passes with visual acceptance.** Do not announce work as "100% complete" or "verified" without capturing actual rendered screenshots across target viewports and visually inspecting them against the reference design.
2. **System-wide visual coherence**:
   - The visual style (palette, stroke weight, font, borders) must apply to the *entire* screen.
   - If the core experience is a sketch/notebook world, all modals, HUD badges, toolbars, and buttons must share the exact same palette (e.g. terracotta orange, sage green, paper cream, ink charcoal). Never fall back to browser defaults or generic framework UI tokens (like Tailwind/Bootstrap blue).
3. **Edit-first on design corrections**:
   - When the user provides a design screenshot and notes visual defects, avoid spending iterations on read-only audit reports.
   - Extract the design tokens immediately:
     - Background color / texture (e.g. `#EFF2D8` with dot grid).
     - Terrain / primary surfaces (e.g. flat `#BC5D2E` flush to borders).
     - Character & entity silhouettes (e.g. minimalist black stick figure, flag in oval).
     - Accent colors for buttons / badges (e.g. `#D86D37` primary, `#B8D78A` secondary).
   - Patch the CSS and renderer directly, build, and capture before/after visual proof.
4. **Color-field ratio checks**:
   - Programmatic pixel sampling (e.g. testing whether expected flat paper and terrain color ratios exceed thresholds) is a helpful fast smoke test before full multimodal or human visual review.
5. **Multi-viewport visual QA**:
   - Always capture and review both Desktop (e.g. 1440×900 DPR2) and Mobile (e.g. 390×844 DPR2) to ensure touch controls and modals scale proportionally without clipping, overlapping, or horizontal overflow.
