# High-DPI / Retina Canvas Rendering & Anti-Aliasing (KAPLAY / WebGL)

## Problem Pattern
When rendering 2D game or drawing engines (such as KAPLAY 3001.0.0 or raw WebGL) on high-DPI displays (MacBook Retina, mobile Safari at DPR 2-3):
1. Engines frequently default their internal offscreen framebuffer texture filtering (`texFilter`) to `"nearest"`.
2. When the internal logical resolution (e.g. 1000x620) is letterboxed or scaled up to screen viewport dimensions (e.g. 2880x1800), nearest-neighbor sampling creates severe stair-stepping pixelation and jagged diagonal/circular lines ("burik").
3. Setting `crisp: true` injects `image-rendering: pixelated; image-rendering: crisp-edges` on the canvas element, forcing the browser to scale via nearest-neighbor regardless of WebGL filtering.

## Proven Engine Configuration (KAPLAY)
```javascript
k = kaplay({
  width: LOGICAL_WIDTH,
  height: LOGICAL_HEIGHT,
  letterbox: true,
  background: [247, 245, 234],
  canvas: document.getElementById("game"),
  crisp: false,                                          // Keep false: avoid browser-level pixelation CSS
  texFilter: "linear",                                  // CRITICAL: bilinear filtering on framebuffer texture
  pixelDensity: Math.max(window.devicePixelRatio || 1, 2) // Match device scale factor for crisp buffers
});
```

## Vector Geometry Quality Rules for Canvas
- **Line Joining over Segment Loops:** Never draw continuous curves by looping individual `drawLine` calls between polygon vertices without joint calculation (leaves visible gap overlaps and square end-caps). Use `k.drawCircle({ pos, radius, outline: { width, color }, resolution: 4 })` or `drawPolygon` with `outline: { width, color, join: 'round' }` which utilizes `drawLines` with continuous smooth bevel/round joins.
- **Physical Stroke Weight:** On high-DPI viewports, hairline strokes (1px-2px) break or blur during rasterization. Physical contours and actor limbs require solid presence (2.8px–3.6px).
- **Tactile Details:** For craft/paper aesthetics, render explicit dashed stitch lines (`2px dashed rgba(255,255,255,0.6)`), soft semi-transparent contact shadows under actors, and distinct foot/shoe endpoints so actors don't merge into platform baselines.
- **Verification Pitfall:** Never rely solely on multi-panel downscaled JPEG thumbnails for visual acceptance sign-off. Downscaled JPEG artifacts compress fine vector lines and mislead reviewers. Always generate and inspect full-resolution (100%) crops of key focal actors for automated vision review.
