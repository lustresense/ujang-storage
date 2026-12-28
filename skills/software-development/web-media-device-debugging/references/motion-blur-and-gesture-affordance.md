# Motion Blur, Tracking Distance & Gesture Affordance in Vision Web Apps

Techniques learned from real-world user testing on webcam gesture interactions (MediaPipe & browser DOM).

## 1. Motion Blur & Tracking Distance Tuning (MediaPipe Tasks Vision)
When users operate at arm's length (50–80 cm) with 720p webcams, fast hand movement causes motion blur:
- **Confidence Decoupling**: Keep initial detection threshold reasonable (0.50–0.60) to avoid ghost hands from background noise, but lower presence and tracking confidence (`minHandPresenceConfidence`, `minTrackingConfidence`) to 0.40–0.45. This prevents MediaPipe from dropping the hand mid-sweep when motion blur temporarily softens landmark definition.
- **Hand Size Ratio Tolerance (`SAME_HAND_SIZE_RATIO`)**: Tilting or cupping the palm during a wave changes projected 2D hand bounds by 40–60%. If the tracker enforces a tight ratio (e.g., 1.35) between successive frames, fast sweeps get dropped as unmatched bystanders. Expand ratio to 1.6–1.8 for single-hand setups.
- **Tracking Jump Tolerance (`MAX_JUMP`)**: At 10–15 Hz effective detection rates, a fast sweep moves the wrist > 0.18 normalized units between frames. Allow 0.25–0.30 normalized reach before declaring the hand lost.

## 2. Distinguishing Hands vs. Faces (Dual-Model Architecture)
MediaPipe's palm detector occasionally mistakes facial features (nostrils, lips, chin) for a hand:
- **Parallel Face Anchor**: Run an ultra-lightweight face model (e.g. BlazeFace / `FaceDetector` at 4 Hz) alongside `HandLandmarker`.
- **Bounding Box Overlap Filter**: Compute intersection-over-hand-area between each detected hand box and the face box. If overlap exceeds threshold (e.g. > 0.75), classify it as a misdetected face and discard.
- **Graceful Fallback**: If no face is in view (e.g. close-up framing of hand/arm), the system must fallback to pure primary hand tracking without blocking on missing face anchors.

## 3. SVG Visual Affordance Waving Animation Pitfall
When adding a waving hand icon (SVG) inside a guide ring to invite user interaction:
- **SVG Transform Box**: In CSS, `transform-origin: 50% 90%` on SVG `<svg>` or `<path>` elements fails to pivot around the wrist unless `transform-box: fill-box;` is explicitly declared. Without it, the origin defaults to the SVG viewport (0,0) or container origin.
- **Inviting Gesture Keyframes**: Avoid subtle two-point rocking (-18° to +18°). Use a multi-beat dynamic wave (-25° to +20° in alternating strokes) with a settle phase so the affordance clearly communicates "wave your hand here".
