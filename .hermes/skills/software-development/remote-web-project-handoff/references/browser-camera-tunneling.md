# Browser Camera, Sensors, and MediaPipe Remote Debugging

When remotely testing web applications that use client sensors (Webcam, Microphone, WebRTC, MediaPipe, DeviceMotion) over LAN, VPN, or tunnels:

## 1. Secure Context (HTTPS vs Plain HTTP IP)
Modern browsers (Chrome, Edge, Safari, Firefox) restrict powerful capabilities—specifically `navigator.mediaDevices.getUserMedia`—exclusively to **Secure Contexts**:
- `http://localhost:<port>` or `http://127.0.0.1:<port>` is treated as a secure origin.
- `http://100.115.x.x:<port>` (NetBird/Tailscale) or `http://10.252.x.x:<port>` (LAN) is **NOT** a secure origin.
- Opening a camera app on a VPN/LAN IP over plain HTTP causes `navigator.mediaDevices` or `getUserMedia` to be `undefined`, throwing immediate `NotFoundError`, `NotAllowedError`, or `camera-unavailable` before any permission dialog is shown.

### Solutions for Remote Camera Testing:
1. **Cloudflare Quick Tunnel (HTTPS)**:
   ```bash
   cloudflared tunnel --url http://127.0.0.1:3000
   ```
   Provides a valid public HTTPS origin (`https://<subdomain>.trycloudflare.com`), allowing the browser to prompt for webcam access.
2. **SSH Local Port Forwarding**:
   ```bash
   ssh -L 3000:localhost:3000 user@server-ip
   ```
   Accessing `http://localhost:3000` on the local machine satisfies the browser's local origin exception without a public tunnel.

---

## 2. MediaPipe Tasks-Vision (HandLandmarker) Common Traps

### A. The "All-or-Nothing" Landmark Visibility Filter Bug
A common AI/developer mistake in MediaPipe integration:
```typescript
// BUG: Discards all 21 landmarks if even ONE joint is occluded or has low visibility!
function hasLowNumericVisibility(landmarks: Landmark[] | undefined): boolean {
  return Boolean(landmarks?.some((l) => typeof l.visibility === "number" && l.visibility < 0.7));
}
```
**Why this breaks hand tracking / pinch detection:**
In `@mediapipe/tasks-vision`, `visibility` is often omitted (undefined) or evaluated strictly per landmark. When a user pinches or curls fingers, joints naturally occlude each other, driving single-landmark visibility below 0.7. Discarding the entire frame drops valid hands into `state: lost` / `no-hand`, completely freezing drawing and gestures.
**Fix:** Do not drop frames based on individual joint visibility unless the palm span or primary tracking points (wrist L0 + middle MCP L9) are genuinely missing.

### B. Confidence Threshold Tuning
Default detector confidence thresholds:
```typescript
const options = {
  runningMode: "VIDEO",
  numHands: 1,
  minHandDetectionConfidence: 0.5, // 0.7 is too strict for typical indoor room lighting
  minHandPresenceConfidence: 0.5,
  minTrackingConfidence: 0.5,
};
```
Setting these to `0.7` causes frequent tracking drops in standard room or laptop camera conditions. Keep at `0.5` for balanced sensitivity and noise rejection.

### C. Local WASM and Model Synchronization
When using local WASM assets via `FilesetResolver.forVisionTasks('/mediapipe/wasm')`:
The `.wasm` and `.js` loader files in `public/mediapipe/wasm/` must match the exact minor version of `@mediapipe/tasks-vision` in `package.json`. Mismatches cause runtime WebAssembly compilation errors that fail silently inside requestAnimationFrame loops.
