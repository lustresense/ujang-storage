# Vision Pipeline Scheduling & Synthetic vs. Physical Camera Traps

Guidelines for debugging MediaPipe / vision-based interaction pipelines in browser web applications.

## 1. Dual-Model Budget Gates & Starvation Deadlocks
When multiple client-side models (e.g., Hand Landmarker + Face Detector) share a single frame budget / inference scheduler:
- **Starvation Yield Pattern**: To prevent UI freezes, the scheduler gives the primary model (hand tracking at ~30 FPS) priority, but forces it to yield a slot to the secondary model (face tracking at ~4 FPS) when the secondary model has waited past a threshold (e.g., `SECONDARY_MAX_WAIT_MS = 500ms`).
- **The Early-Return Deadlock Trap**:
  ```typescript
  // BAD: If primary yields (result === null), loop returns early and never updates face!
  const result = pollDetection(HAND_LANE);
  if (!result) return;
  face.update(); // Deadlock! Face never runs -> secondary stays starved -> hand stays throttled!
  ```
  ```typescript
  // GOOD: Always update secondary model / clock unconditionally on every rAF frame
  face.update();
  const result = pollDetection(HAND_LANE);
  if (!result) return;
  ```
- **Symptom**: Hand detection drops from 30 FPS to 1.8 FPS (84 of 90 frames skipped). Gesture accumulators (e.g., `WaveSweep`) drop all samples due to `missingFrames > 3` timeout, preventing any progress from registering.

## 2. Synthetic Test Passes vs. Physical Camera Traps
- **Vitest / Jest Mocks Pass False Confidence**:
  - Unit tests using synthetic landmarks (`handAt(...)`) and fake timers pass 100% because the hand is placed at exact mathematical coordinates (e.g., `y = 0.1` high above head).
  - Synthetic mocks often stub out the second model entirely (e.g., `face = { update: vi.fn(), current: () => FACE }`), completely hiding scheduler deadlocks and frame-budget conflicts.
- **Overly Strict Geometric Heuristics**:
  - `HAND_FACE_OVERLAP_MAX = 0.5`: Intended to prevent a face from being misclassified as a hand, but causes a real hand waving in front of the chin/chest/face to be discarded.
  - `HAND_REGION_HALF_WIDTH = 1.6 * face.w`: On a wide-angle webcam, face width is only 15-20% of frame width (`1.6 * 0.18 = 0.288`). A natural wave beside the shoulder or ear (x > 0.80) is discarded as "outside player area".
- **Rule**: When calibrating gesture recognition, test against physical camera geometry and verify live FPS via diagnostic overlays (e.g., `/nui-lab`) rather than synthetic mock suites alone.
