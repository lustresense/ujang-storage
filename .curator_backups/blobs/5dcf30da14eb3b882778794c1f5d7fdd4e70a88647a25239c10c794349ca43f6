---
name: lan-browser-file-transfer
description: Use when building LAN browser uploads to a local PC.
version: 1.0.0
metadata:
  hermes:
    tags: [lan, browser, upload, file-transfer, windows, http, qa]
---

# LAN Browser File Transfer

Use when a user wants a browser page on a local network to send files/folders directly to a PC disk, including from another account on the PC or a VM.

## Workflow

1. **Identify the actual browser client and storage host.** Decide where Chrome runs, which OS serves HTTP, and the exact destination drive/path. If the destination is a Windows drive, run the receiver on native Windows, not WSL, unless explicitly requested. Confirm free space and filesystem constraints read-only.
2. **Inspect reachability separately from authorization.** Verify the server binds to the intended interface and the exact client can reach its port. A VM-to-PC test does not prove Windows-local Chrome access. A server that listens on `0.0.0.0` can still be blocked by Windows Firewall.
3. **Scope firewall rules narrowly.** Permit only the required TCP port and trusted source addresses/subnet. Include the local browser client's source when needed; a rule allowing only the VM will reject Chrome on Windows. Do not expose an unauthenticated write endpoint to arbitrary networks. If the user explicitly requests no token, limit the firewall to the trusted LAN and explain the exposure briefly.
4. **Implement both picker and drag/drop.** Use native visible `<label>` controls for file/folder selection. Folder picker: `<input type="file" webkitdirectory directory multiple>`. Drag/drop must enumerate directory entries recursively and preserve each file's relative path. Show selected file count before starting.
5. **Keep the upload contract exact.** Send raw file bytes per request with `Content-Length` and a relative-path header; server must decode/normalize the path and reject traversal (`..`, drive prefixes, absolute paths). Preserve subdirectories under the configured destination. Never overwrite existing files silently; choose collision-safe names or ask.
6. **Make progress and errors visible.** Show per-file percentage and bytes from `XMLHttpRequest.upload.onprogress`; also show queue count, current path, HTTP error body/status, and final succeeded/failed totals. Never leave a nonfunctional progress element that stays invisible without text.
7. **Test the full route, not just source or VM curl.** Verify page delivery, picker/drop event, POST from the actual browser client, destination path/content, nested folder preservation, large-file behavior, duplicate filename behavior, and error reporting. A `curl` POST from the VM proves only the VM-to-server route. Clearly label it as a probe, not browser acceptance.
8. **Keep runtime credentials coherent.** If tokens are used, generate once per server instance and make the current token available to the intended client without stale hardcoded HTML. Never rotate/restart the server during active uploads. Prefer an explicit token entry or session handshake; do not embed a secret in a public page by default.
9. **Respect active transfers.** Before replacing server code or restarting, inspect active connections and ask/avoid interruption if upload is in progress. Deploy static page-only changes without restarting the receiver where possible. Verify the currently serving process, working directory, file version, firewall rule, and fresh GET after deploy.
10. **Report concise evidence.** Separate browser-tested, VM-probed, and unverified behavior. Include URL, destination, and precise remaining manual action. Do not claim transfer success from `GET 200` or a server listener alone.

## Pitfalls

- Changed UI does not establish functioning upload. The browser may select files but never dispatch POST; inspect server POST logs and rendered status.
- A browser picker opened through a script click can fail in some contexts; visible native label/input is more reliable.
- `webkitdirectory` selection and directory drag/drop are distinct paths; test both.
- `X-File-Path` encoding/decoding must be consistent. Decode each component once, normalize separators, then enforce destination containment.
- No size cap in application code does not mean unlimited transfer: disk free space, browser memory, reverse proxies, server timeouts, and request handling still constrain it. Use streamed/chunked uploads only if genuinely required and tested.
- Dynamic per-process tokens can invalidate a cached page after restart. A stale token produces 403 before any file write.
- Windows firewall remote-address scoping can allow VM tests while blocking a browser on the same PC. Check the client source and inspect the rule's address filter.
- Protect user data during acceptance tests: use unique tiny fixture paths and remove only the exact test files created by the test.

## Reference

See `references/acceptance-checklist.md` for a compact end-to-end test matrix and evidence template.
