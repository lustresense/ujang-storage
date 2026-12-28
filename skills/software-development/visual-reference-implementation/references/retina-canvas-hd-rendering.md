# Retina Canvas & HD 2D Game Rendering

Use when rendering 2D canvas, WebGL platformers, or procedural game worlds from visual references where the user complains of blurry, jagged, or low-resolution output ("burik" / low-fi).

## 1. WebGL & Canvas Texture Filtering
- **Root Cause of "Burik" Canvas Upscaling**:
  - 2D canvas/WebGL game engines (such as KAPLAY, Pixi, Phaser) often default to `texFilter: "nearest"` or clamp `pixelDensity: 1`. When rendered on high-DPI (Retina, mobile 2x/3x) screens, the canvas texture is scaled up via nearest-neighbor, creating severe aliasing, jagged diagonal strokes, and stair-stepping.
- **Mandatory Configuration**:
  - Always enforce bilinear filtering: `texFilter: "linear"`.
  - Always scale framebuffer to device DPR: `pixelDensity: Math.max(window.devicePixelRatio || 1, 2)`.
  - Do NOT apply CSS `image-rendering: pixelated` unless pixel art is an explicit requirement.

## 2. Vector Arc & Curve Smoothing
- **The Segmented Stroke Trap**:
  - Drawing curves or circles by looping individual `drawLine(p1, p2)` calls creates independent line segments with square/butt end-caps. Even with 64 segments, overlapping caps create visible polygonal faceting and jagged edges.
- **Solution**:
  - Use continuous paths with line joining (`drawLines` with `join: "round"` or polygon outlines).
  - For circular entities (character heads, eyes, mascot capsules, goal flags), use high-resolution primitives with explicit arc sub-stepping (e.g., `k.drawCircle` / `k.drawEllipse` with `resolution: 4` or 64-vertex polygons with native anti-aliased outlines).

## 3. Scale, Stroke Weight, & Visual Grounding
- **Proportional Scaling vs Viewport**:
  - Measure entity height relative to total screen height in the reference artifact.
  - An avatar occupying only ~6% of viewport height feels flimsy and pixelated compared to an intentional ~11–12% reference proportion.
- **Stroke Weights for Neobrutalism**:
  - In neobrutalist/papercraft styles, fine 1px strokes get lost. Use confident `3.0px–3.6px` ink strokes for character limbs, torsos, and platform boundaries.
- **Tactile Grounding**:
  - Provide contact shadows (e.g. a semi-transparent dark ellipse `opacity: 0.3–0.4` under the character's feet).
  - Give feet distinct terminal endpoints resting cleanly on the terrain baseline, rather than clipping into the ground stroke.
  - Add secondary tactile accents (e.g. `2px dashed` stitch lines inside platforms).

## 4. High-DPI Verification & User Review
- Multi-image vertical composites (e.g., 3-panel comparisons) get downscaled aggressively by chat applications (Telegram/Discord), masking actual vector sharpness.
- In addition to full-screen captures, always generate and attach **100% 1:1 pixel crops** of focal subjects (avatar, mascot, modal card) to prove subpixel anti-aliasing and crispness directly.
