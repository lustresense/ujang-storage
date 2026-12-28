# Onboarding Flows, Card Decks, & Next.js Static Export SPA Routing

## 1. Card Component Click Hijacking & Premature Progression

### Anti-Pattern 1: Root Container Click Hijacking
When building interactive card decks or multi-step walkthroughs, never attach progression handlers (`onNext()`, `discard()`) to the card's top-level container element:
```tsx
// BUGGY PATTERN: Touching or clicking anywhere inside the card skips to next
<article className="slot" onClick={() => { if (isOpen && ready) onNext(); }}>
  <div className="card-content">...interactive inputs/buttons...</div>
</article>
```
**Fix:**
Bind progression exclusively to dedicated, prominent CTA buttons (`Lanjut`, `Mulai Level 1`). Keep the container purely structural or use container clicks only for selecting/focusing closed cards.

### Anti-Pattern 2: Premature Action Invocations in Setup Functions
In hardware/camera initialization handlers, do not invoke the success callback (`onWave()`, `onSuccess()`) immediately upon toggling the switch:
```tsx
// BUGGY PATTERN:
async function setCameraState(nextOn: boolean) {
  setIsOn(nextOn);
  if (nextOn) {
    onWave(); // BUG: skips the camera screen before the video stream even opens!
    return;
  }
}
```
**Fix:**
Initialization must only activate the stream (`await startCamera()`). Success callbacks should trigger strictly when real user action (gesture detected) or an explicit skip button is pressed.

---

## 2. Static Export Next.js (`output: 'export'`) with SPA Routing & Systemd

### Running Static Exports with SPA Fallback
When Next.js is configured with `output: "export"`, `next start` throws an error because there is no Node.js server runtime. Use `serve` with single-page app rewrite:
```bash
npx --yes serve -s out -l <port>
```
The `-s` flag ensures that deep links (e.g. `/onboarding/cam`, `/onboarding/card`, `/canvas`) serve `out/index.html` instead of HTTP 404.

### Systemd User Service PATH Trap
In systemd user services, `PATH` is stripped to standard system paths (`/usr/bin`), causing `npx` or `node` in `~/.local/bin` to fail with exit code 127 (`command not found`). Always explicitly export the environment in the service unit:
```ini
[Service]
Environment="PATH=/home/agentops/.hermes/node/bin:/home/agentops/.local/bin:/usr/local/bin:/usr/bin"
WorkingDirectory=/path/to/app
ExecStart=/home/agentops/.local/bin/npx --yes serve -s out -l 3000
```

### Client Routing Synchronization
When mapping onboarding states to distinct URLs in a static export, synchronize both ways:
1. Parse `window.location.pathname` on initial mount and on `popstate` events.
2. Update the address bar via `window.history.pushState(null, "", route)` when advancing steps.
3. Replace `/` with the initial step (e.g. `/onboarding/cam`) via `window.history.replaceState`.
