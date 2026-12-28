# Animation Timing, Reduced-Motion, & Ingress Sync Pitfalls

## 1. Animation Timing & Reduced-Motion Pitfalls

### The "Hyperspeed / Glitched Animation" Trap
When developers attempt to support `prefers-reduced-motion: reduce`, a common anti-pattern is clamping durations:
```ts
// BUGGY PATTERN:
const duration = (ms: number) => window.matchMedia("(prefers-reduced-motion: reduce)").matches ? Math.min(80, ms) : ms;
```
If a user's operating system has animation effects turned off (standard in Windows performance modes or power-saving profiles):
- An 800ms card unfold runs in 80ms.
- A 600ms 3D flip runs in 80ms.
- Sequential orchestrations fire in rapid succession, resulting in chaotic, hyper-accelerated motion that users perceive as broken or glitched ("dicepetin banget / kaset rusak").

### Correct Accessibility Pattern
1. **Instant Resolution (`duration = 0`)**:
   Jump immediately to the resolved end state without running intermediate spatial keyframes:
   ```ts
   const isReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
   const duration = (ms: number) => isReducedMotion ? 0 : ms;
   ```
2. **Simplified Dissolve**:
   Substitute complex 3D perspective/rotations with a simple, linear opacity fade (`transition: opacity 0.2s ease`).
3. **Natural Easing**:
   Avoid aggressive cubic-beziers with steep initial snap unless explicitly specified in design tokens.

---

## 2. Cloudflare Named Tunnel Ingress Propagation Window

### The Initial HTTP 503 Confusion
When a new Cloudflare Named Tunnel is deployed via `cloudflared` or a new Public Hostname is configured in the Zero Trust dashboard:
1. `cloudflared` registers QUIC connections immediately (~2–4 seconds).
2. However, ingress routing rules take **15 to 45 seconds** to propagate from Cloudflare edge down to the local daemon.
3. During this window, any HTTP request to the domain receives `HTTP 503 Service Unavailable`. The local daemon logs:
   ```
   No ingress rules were defined in provided config (if any) nor from the cli, cloudflared will return 503 for all incoming HTTP requests
   ```
4. **Diagnostic Rule**:
   Do not restart the local web server, change ports, or reconfigure units prematurely. Check:
   ```bash
   journalctl --user -u cloudflared-<service> -n 25 --no-pager
   ```
   Wait for the explicit log line:
   ```
   Updated to new configuration config="{\"ingress\":[{\"hostname\":\"...\",\"service\":\"http://127.0.0.1:...\"},...]}" version=N
   ```
   Once logged, the domain resolves to HTTP 200 immediately.
