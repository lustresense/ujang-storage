# Liveness and UI Occlusion Diagnostics in Web Media Apps

## 1. UI Occlusion vs Camera Device Failure
When users report that the camera feed is "abu-abu", "blank", or "kamera tidak aktif", do not immediately suspect WebRTC, camera device hardware, or browser permissions.
- **Inspect Viewport DOM Occlusion:** Check for high `z-index` fullscreen elements (`#privacy`, modals, disclaimer screens, age verification gates, consent overlays).
- **Inspect Overlay Opacity and Event Blocks:** An unaccepted terms modal or active onboarding overlay can sit directly above the video element, rendering the visual output uniform or dark.
- **Quick DOM Check in Console:**
  ```js
  document.elementFromPoint(window.innerWidth / 2, window.innerHeight / 2);
  ```
  If this returns a modal wrap, overlay, or consent card instead of the `<video>` or canvas element, the issue is UI gating, not media capture.

## 2. Client-side Liveness (MediaPipe / Face Mesh) Feedback
- **Invisible Vision Models Frustrate Users:** When running client-side models such as MediaPipe FaceLandmarker for blink detection or head pose, never run them invisibly in the background without real-time canvas overlays.
- **Provide Visual Anchor:** Render key landmarks (e.g. eye circles, face contour mesh) onto an absolute-positioned `<canvas>` layered over `<video>`. This confirms to the user that the model is loaded, tracking, and responsive.
- **Zero-Latency Event Triggers:** Avoid compounding delays. Once a liveness condition (e.g. valid blink sequence) completes, trigger the downstream action (such as face verification scan) immediately without artificial countdowns or multi-second stability timers.
