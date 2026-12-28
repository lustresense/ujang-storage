# MediaPipe Hand Tracking, Pinch Detection, and Stroke Smoothing Guide

Key engineering practices and pitfalls discovered for vision-driven web drawing applications (MediaPipe Tasks-Vision + HTML5 Canvas).

---

## 1. MediaPipe Tasks-Vision Pitfalls

### Visibility Filtering Pitfall
- **Problem**: MediaPipe Hand Landmarker outputs 21 normalized landmarks (`{x, y, z, visibility}`). During normal hand poses, especially when pinching or tilting the hand, occluded landmarks (back of finger joints, thumb base) commonly have `visibility < 0.7` or unpopulated visibility.
- **Critical Failure Mode**: Discarding all 21 landmarks if `landmarks.some(l => l.visibility < threshold)` completely breaks hand tracking whenever the user pinches or angles their hand, freezing status in "No hand detected" / "Tunjukkan tanganmu".
- **Rule**: Do not discard the entire hand based on individual landmark visibility. Only drop a frame if the landmarker returns no hand detection at all (`result.landmarks[0] === undefined`).

### Confidence Thresholds
- **Problem**: Setting `minHandDetectionConfidence`, `minHandPresenceConfidence`, and `minTrackingConfidence` to high values like `0.7` causes frequent tracking loss in standard room lighting and laptop webcams.
- **Standard**: Keep thresholds at `0.5` for balanced sensitivity and stability.

### Video Dimension Guard
- MediaPipe WASM throws an unhandled exception if `detectForVideo()` is called on a `<video>` element with zero dimensions (`video.videoWidth === 0 || video.videoHeight === 0`) or `readyState < 2`.
- **Rule**: Guard with `if (!video || video.readyState < 2 || video.videoWidth === 0 || video.videoHeight === 0) return;` before calling detection.

---

## 2. Anatomically Normalized Pinch Detection

### Anatomical Reference Baseline
- Measure distance between Thumb Tip (L4) and Index Tip (L8).
- Normalize against the rigid palm span: Wrist (L0) to Middle MCP (L9):
  $$\text{normalizedPinch} = \frac{\|P_4 - P_8\|}{\|P_0 - P_9\|}$$

### Dual-Threshold Schmitt Trigger (Hysteresis)
- To prevent rapid flickering between hover and inking:
  - **Enter Inking (`pinchClose`)**: `0.40` (allows effortless, natural pinching without crushing fingers together).
  - **Exit Inking (`pinchOpen`)**: `0.55` (requires deliberate release before lifting pen).

---

## 3. Stroke Smoothing (Adobe Illustrator Pencil Tool Feel)

### 1€ Filter (One Euro Filter) Parameter Tuning
To eliminate high-frequency hand tremors while maintaining instantaneous stroke responsiveness:
- `minCutoff: 0.8` (Hz) — heavy smoothing at low speeds to eliminate micro-jitter when holding or moving slowly.
- `beta: 0.015` — speed coefficient that dynamically opens filter cutoff during fast strokes, eliminating drag/lag.
- `dCutoff: 1.0` (Hz) — derivative cutoff frequency.

### Point Decimation & Curve Interpolation
- Do not record consecutive points closer than `~4 * cssScale` px; raw sub-pixel updates introduce jitter.
- Render strokes using consecutive midpoint quadratic Bézier segments (`ctx.quadraticCurveTo(control.x, control.y, end.x, end.y)`), where `end = (current + next) / 2`. This guarantees continuous $C^1$ tangent continuity without sharp corners.
