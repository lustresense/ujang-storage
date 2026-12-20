---
name: web-media-device-debugging
description: "Use when web-app camera or microphone capture fails."
version: 1.0.0
author: Ujang
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [browser, camera, microphone, media-devices, debugging, permissions]
    related_skills: [systematic-debugging, dogfood, visual-qa-playwright]
---

# Web Media Device Debugging

## Purpose
Diagnose camera and microphone capture failures in browser apps from evidence, not repeated generic permission-reset advice. Covers WebRTC `getUserMedia`, device enumeration, browser-specific permission behavior, embedded viewers, and deployment verification.

## Core rules
- Follow systematic debugging: gather evidence first; don't patch from a guess.
- If the user already reset permissions or asks for a code audit, don't repeat reset instructions as the main response. Inspect the deployed source and trace the actual capture flow.
- Separate browser/client capture from server-side inference/API. A healthy backend or HTTPS endpoint does not establish that the browser can open a camera.
- Preserve exact DOMException `name` and `message`; distinguish `NotAllowedError`, `NotFoundError`, `NotReadableError`, `OverconstrainedError`, `SecurityError`, and unavailable `navigator.mediaDevices`.
- Treat browser-specific theories (including privacy redaction of device IDs) as hypotheses until supported by code/error evidence.
- A changed source file is not a deployed fix. Build/restart the intended service and verify the served code/version and real HTTPS origin. If approval blocks deployment, explicitly state the fix is not live.

## Workflow
1. **Locate the app/runtime.** Identify source root, active container/service, public URL, TLS/secure-context state, and deployed version. Don't infer that an upload or source directory is what the public URL serves.
2. **Trace capture end-to-end.** Inspect the page activation calling capture, video attributes (`autoplay`, `playsinline`, `muted`), `getUserMedia` constraints, stream attachment/playback, track state, and error handling. Check CSP/Permissions-Policy/iframe permissions and whether opened inside an in-app webview.
3. **Collect discriminating evidence.** Obtain exact client exception and console output when possible. Check `window.isSecureContext`, `navigator.mediaDevices`, effective site camera permission, selected input device, and whether another tab/app owns it. Don't claim the server can inspect the user's local camera.
4. **Rank falsifiable causes.** Examples: permission denied; insecure/non-top-level context; no camera; busy/unreadable device; stale/exact `deviceId`; iframe policy; JS flow failing before capture. Probe one cause at a time.
5. **Apply a minimal confirmed fix.** If evidence/code confirms pre-permission `enumerateDevices()` plus `{deviceId:{exact:...}}` failure, compare an initial `{video:true,audio:false}` request; enumerate/select devices only after permission. Do not assume this is universally faulty.
6. **Verify both layers.** Run syntax/tests; rebuild/restart if required; verify public JS/version and cache; then exercise capture in the affected browser/device. Backend `/health` checks only the server. Camera success requires active video tracks and nonzero video dimensions, not merely a permission prompt.
7. **Report plainly.** Separate confirmed cause from hypothesis, exact change, tested result, deployment-live status, and remaining user-side evidence. Keep advice concise and tailored to the named browser/platform.

## Common pitfalls
- Recommending another reset after the user said it was already tried.
- Assuming HTTPS/backend health means camera API works.
- Catching every error and showing only generic “camera unavailable”.
- Requiring a pre-permission enumerated ID as an exact constraint without a fallback.
- Swallowing `video.play()` rejection and reporting success while video is blank.
- Editing source but forgetting container rebuild, restart, static cache, or public route verification.
- Declaring a fix from static inspection without exercising the actual browser; state the boundary honestly if browser access isn't available.

## Reference
See `references/media-capture-diagnostics.md` for a concise error map and browser-side diagnostic snippet.