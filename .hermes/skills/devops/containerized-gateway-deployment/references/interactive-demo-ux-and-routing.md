# Interactive Web Demos: UX, Liveness, and Deployment Patterns

## 1. Visualizing Headless Browser Liveness (MediaPipe)
- Running MediaPipe FaceLandmarker in pure JavaScript runs invisibly by default if no canvas overlay is present.
- Always mount a `<canvas>` element layered directly over the `<video>` element (`position: absolute; inset: 0; pointer-events: none`).
- In the frame observation loop, render landmark points / eye contours in high-contrast colors (e.g. bright cyan `#14b8a6`) so users visually confirm that tracking is active.

## 2. Eliminate Artificial Countdown Friction
- Once a liveness condition (e.g. blink cycle: open -> closed -> open) completes, trigger frame capture and backend inference immediately.
- Do not introduce arbitrary multi-second "stability" countdowns before initiating recognition; once liveness passes, capture should begin on the very next frame.
- Keep capture gaps tight (e.g., 15ms across 20 frames = ~300ms total) so capture plus GPU inference completes in ~1 second.

## 3. Direct Subdomain Routing
- For single-page apps accessed via subdomains, implement direct path routes (e.g., `/verif`, `/admin`, `/reg`).
- Detect these target routes during initialization and bypass introductory bootloaders and consent modals, landing users straight onto the requested feature.

## 4. Modal Viewport Fit and Scrolling
- Avoid centering modal containers with `display: flex; align-items: center` alongside `overflow: auto` when consent text is long. On smaller viewports, flex centering causes vertical overflow to clip off-screen at both top and bottom, hiding action buttons.
- Use natural block document flow (`display: block; overflow-y: auto`) with auto margins so content scrolls cleanly from top to bottom.
- Ensure action buttons remain permanently visible and high contrast; auto-advance to the app when the agreement checkbox is toggled.

## 5. Instant In-place Container Updates
- For quick static or template adjustments on a running container without local bind mounts, copy files directly via `docker cp <dir>/. <container>:/app/<dir>/`.
- Signal worker reload (e.g., `docker kill -s HUP <container>`) to apply changes immediately without waiting for full image rebuilds.
