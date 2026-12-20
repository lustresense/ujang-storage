# Interactive HTML Prototype to React & GSAP Porting Lifecycle

Comprehensive checklist and pitfalls when converting standalone HTML/CSS/GSAP prototypes (e.g. animated splash screens, canvas/SVG loaders, interactive scene transitions) into production React TypeScript components.

## 1. Zero-Hallucination Template Fidelity
- **Strict Implementation of Supplied Reference:** When Owner/designer supplies an HTML prototype (e.g. `deepseek_html_*.html`), workers must port the exact DOM structure, CSS tokens, SVG paths, animation curves, and interaction loops from the file.
- **Never Substitute Generic Placeholders:** Do not replace custom SVGs or physics loops (such as wing shear matrices, top cloud banks, iris masks, and progress-to-bubble morphing) with generic placeholders (e.g. generic CSS orbs or spinning badges). The visual reference is the authoritative specification.

## 2. Stacking Context & Global Shell Collisions
- **The Stacking Context Trap:** Standalone HTML prototypes run in isolation where `#stage { position: fixed; inset: 0; }` sits at `z-index: 0` or default `auto`. In a production app shell, background hosts (such as camera widgets or stage layouts) frequently use `position: fixed; inset: 0; z-index: 900 !important;`.
- **Fix:** Full-screen modal overlays, transition curtains, and loaders MUST explicitly define a dominant stacking context (e.g., `z-index: 99999 !important;`) on their outermost container. Without this, the prototype renders silently beneath existing shells, presenting the illusion of a broken or skipped screen.

## 3. DOM Ref Bindings & Silent Aborts
- **Guard without Ref:** If a component lifecycle checks `const stage = stageRef.current; if (!stage) return;`, verify that `<main ref={stageRef} ...>` is bound in JSX. Omitting `ref` causes `stageRef.current` to remain `null`, causing the effect to silently return on line 1 before executing any initialization.
- **Verification Rule:** Every ref declared in component setup must be cross-checked against JSX attributes before claiming readiness.

## 4. Temporal Dead Zone (TDZ) inside `useEffect`
- **Execution Order Trap:** In React effects containing internal helper functions that reference closure variables, calling a helper (e.g. `updateFlight(0)`) before declaring `const state = stateRef.current;` triggers a fatal runtime error:
  `ReferenceError: Cannot access 'state' before initialization`.
- **Fix:** Always declare and initialize local closure aliases and refs at the very top of `useEffect`, before any helper calls or ticker registrations:
  ```tsx
  useEffect(() => {
    const stage = stageRef.current;
    if (!stage) return;

    // Initialize all closure variables before calling any local functions
    const state = stateRef.current;
    state.phase = "intro";
    ...
    updateFlight(0);
    updatePosition();
  }, []);
  ```

## 5. CSS Default Positioning for Animated Elements
- **Avoid (0, 0) Top-Left Pileups:** Do not leave animated fixed elements at `left: 0; top: 0` in CSS while relying entirely on runtime `gsap.set()` to position them.
- **Failure Mode:** If hydration lags, GSAP fails to load, or an unhandled exception halts layout calculations, elements render awkwardly pinned to `(0, 0)` in the top-left viewport corner.
- **Fix:** Define sensible static centering in baseline CSS (e.g. `left: 50%; transform: translateX(-50%);`) so the unhydrated or pre-animation state looks intentional.

## 6. Safe Teardown & Ticker Cleanup
- **Defensive Unmount Handlers:** In React concurrent mode and test environments (jsdom), components may unmount before tweens start or finish.
- **Fix:** Always use defensive cleanup with optional chaining or try-catch blocks:
  ```tsx
  return () => {
    window.removeEventListener("resize", onResize);
    try { gsap.ticker.remove(tickerCallback); } catch {}
    try { mainTl?.kill(); } catch {}
    try { progressTween?.kill(); } catch {}
    try { if (state) gsap.killTweensOf(state); } catch {}
  };
  ```
