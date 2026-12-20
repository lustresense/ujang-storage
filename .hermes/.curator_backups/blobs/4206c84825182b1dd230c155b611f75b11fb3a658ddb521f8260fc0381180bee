# Media Capture Diagnostics

## Browser-side probe
Run in the affected page's DevTools console (do not ask users to expose unrelated data):

```js
({
  secure: window.isSecureContext,
  mediaDevices: !!navigator.mediaDevices,
  getUserMedia: !!navigator.mediaDevices?.getUserMedia,
  permissionsAPI: !!navigator.permissions?.query
})
```

Permission query support/behavior varies by browser; a query result is supplementary, not a substitute for actually requesting capture. On a user-approved test gesture:

```js
const stream = await navigator.mediaDevices.getUserMedia({video:true, audio:false});
({tracks: stream.getVideoTracks().map(t => ({readyState:t.readyState, settings:t.getSettings()}))});
```

Stop test tracks after checking: `stream.getTracks().forEach(t => t.stop())`. Do not log images, frames, device labels, or other sensitive user content.

## Common DOMException interpretation

- `NotAllowedError`: browser/site/OS permission denied, or policy blocks request.
- `NotFoundError`: no matching camera/device available.
- `NotReadableError`: device exists but cannot be opened, often busy or OS/driver failure.
- `OverconstrainedError`: requested constraints cannot be met; inspect `.constraint` and retry with relaxed constraints only if appropriate.
- `SecurityError` or missing `navigator.mediaDevices`: insecure context, origin restriction, or browser policy. Camera normally requires HTTPS, except trusted localhost.
- `AbortError`: capture failed during device initialization; inspect OS/browser/device state.

## Device-selection pattern
Before permission, `enumerateDevices()` may expose empty labels and privacy-restricted device identifiers. Prefer an initial unconstrained request (`{video:true}`) when app intent is simply to use the default camera. After grant, enumerate devices if a picker is actually needed. If the user selects a camera, try its ID with a recoverable fallback rather than making a stale ID an unrecoverable exact constraint.

## HTML and embedding checks
- Use a top-level HTTPS page for diagnosis; embedded frames need suitable `allow="camera"` and an allowing Permissions-Policy.
- Video preview generally needs `autoplay playsinline muted` for predictable mobile behavior.
- Check stream tracks (`readyState`, `enabled`) and `video.videoWidth/videoHeight`; a resolved permission call alone does not prove preview works.
- Surface the exact exception name plus a friendly explanation; don't erase diagnostics in a generic catch handler.
- Verify static JS and actual deployment after rebuild, and account for cache/versioning.