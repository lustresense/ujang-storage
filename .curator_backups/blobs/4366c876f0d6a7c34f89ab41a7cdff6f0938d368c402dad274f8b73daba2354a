# SVG to React Porting & Responsive Framing

Key techniques and pitfalls when porting standalone SVG/HTML visual references into React applications:

## 1. Scoped SVG IDs & SSR Safety

- In standalone HTML/SVG, `<defs>` typically use static global IDs (e.g. `id="cloud"`, `id="dirt"`, `id="rough"`).
- In React, mounting multiple instances or running SSR causes global ID collisions, broken filters, and hydration mismatches.
- **Solution**:
  - Generate a sanitized prefix using React's `useId()` (e.g. `const rawId = useId(); const prefix = rawId.replace(/[^a-zA-Z0-9_-]/g, "");`).
  - Namespace all definition IDs: `<pattern id={`${prefix}-dirt`} ...>`.
  - Rewrite all references in `href` and `url(#...)`: `<use href={`#${prefix}-dirt`} fill={`url(#${prefix}-dirt)`} />`.

## 2. Decoupling Animated Atmosphere from Static Geometry

- Separate moving elements (clouds, mist, breathing fog) into a dedicated component (e.g. `StageAtmosphere`) rendered at the original SVG z-index layer.
- Keep CSS module animations scoped under a container class (`.root :global(.cloud-motion)`) with `transform-box: fill-box` and `will-change: transform`.
- Always provide `@media (prefers-reduced-motion: reduce)` to disable animations and reset translates to zero.

## 3. Responsive Framing vs Aspect Ratio Clipping

- Source HTML often uses `preserveAspectRatio="xMidYMid slice"` across the full screen (`100vw` / `100vh`).
- On portrait mobile (e.g. 390×844), vertical slicing severely crops left/right boundaries (e.g. player starting cliff or goal flag).
- **Solution**:
  - **Desktop**: Retain the original fullscreen `xMidYMid slice`.
  - **Portrait Mobile (`max-width: 760px` and `orientation: portrait`)**: Center the full native-ratio SVG in a landscape band (`aspect-ratio: 490 / 325; top: 50%; transform: translateY(-50%)`) surrounded by canvas background. This guarantees both endpoints remain visible without manual redrawing.
  - Ensure top HUD/nav, level ribbons, and titles have explicit clearance from `env(safe-area-inset-top)` and do not overlap.
