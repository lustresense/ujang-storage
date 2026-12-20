# Vision Canvas Cursor UX & State-Color Reticle Guide

Best practices for designing drawing cursors and visual feedforward in vision-driven hand tracking interfaces (MediaPipe / HTML5 Canvas).

---

## 1. Avoid Heavy Cursor Ornamentation

### User Frustration Signal
Complex multi-layered reticles (military-style crosshairs, tick marks, rotating brackets, or large pulsating rings) create severe visual clutter over canvas/paper textures. Users describe this as "keramean" (overly busy) and distracting during creative tasks.

### Core Principle
**Simplicity and crispness over ornamental sci-fi UI.** A clean, solid circular reticle with high-contrast borders provides immediate spatial awareness without obstructing the drawing area.

---

## 2. Uniform Sweetspot Sizing

### Scale Invariance Across States
- Do not dramatically blow up or shrink the cursor when transitioning between hover, pre-pinch, and inking states.
- Maintain a consistent "sweetspot" radius across all states (recommended: `~6.5 * cssScale` px, roughly the diameter of a standard pencil nib or stylus).
- Use subtle border weighting or small center halo dots for precision rather than altering the outer circle diameter.

---

## 3. High-Contrast Semantic Color Shifts

Instead of changing shape or adding rings, communicate interaction state entirely through color transitions and strong outlines:

| Interaction State | Fill Color | Border Color | Visual Semantics |
|---|---|---|---|
| **Hover / Free Roam** | Cyan Blue (`#38bdf8`) | Solid Dark Slate (`#0f172a`, 2px) | Neutral targeting, ready to track. |
| **Pre-Pinch (Hover Proximity)** | Smooth transition Cyan $\to$ Amber (`#f59e0b`) | Solid Dark Slate (`#0f172a`, 2px) | Feedforward cue: fingers are closing, near inking threshold. |
| **Active Inking / Drawing** | Vibrant Golden Yellow (`#ffe169`) | Bold Dark Slate (`#0f172a`, 2px) | High visibility floating above dark ink strokes; never gets lost under black lines. |
| **Undo Dwell (e.g. V-Sign)** | Alert Red (`#ef4444`) | Bold Dark Slate (`#0f172a`, 2px) | Action intent; pair with a thin radial progress arc around the perimeter. |

---

## 4. Canvas Pointer Suppression

When camera-based hand tracking is the active modality:
- Set the canvas CSS style explicitly to `cursor: none` (e.g. `style={{ cursor: mode === "hand" ? "none" : "crosshair" }}`).
- Leaving the browser's native mouse arrow visible causes visual doubling, creating confusion about which cursor point is registering canvas input.
