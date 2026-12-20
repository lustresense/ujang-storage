---
name: wsl-vm-release-pipeline
description: Use when WSL source is built or released from VM 111.
version: 1.0.0
metadata:
  hermes:
    tags: [wsl, vm, build, release, cloudflare, staging, production]
---

# WSL-to-VM Build and Release Pipeline

Use when the Owner develops on WSL/PC and wants VM 111 to build, stage, or promote an application to public hostnames. Governs source lineage and separation of candidate (`dev`) from production (`app`). Pair with `web-application-delivery` for app acceptance and `cloudflare-tunnel-wsl` for tunnel operations.

## Non-negotiable workflow

1. **Recover context before asking.** If project, domain, tunnel, origin, or prior release is implied, search native session history for exact hostnames, project names, and decisions. Read the relevant deployment messages. History identifies likely intent; live files/runtime verify present state.
2. **Inspect both hosts.** Source checkout belongs to WSL unless Owner says otherwise. Inspect actual repository, branch, SHA, dirty state, build command, artifact path. On VM inspect build workspace, deploy mechanism, listener, tunnel ingress, active artifact separately. Never infer Git status from a folder name or shared source from matching names.
3. **Preserve one mutable source of truth.** WSL is development source. VM gets a clearly designated build workspace or immutable build artifact, not a second independently edited checkout. Record source identity (commit SHA or manifest) and artifact hash.
4. **Keep candidate and production distinct.** `dev` is preview/candidate; `app` is production. Validate at dev first. Promote the exact same verified artifact to app; do not rebuild a different artifact during promotion unless revalidated. Keep prior production artifact for rollback. New dev builds must not mutate app.
5. **Verify end-to-end.** Check build exit, output contents/hash, serving process/origin, tunnel connector, hostname ingress, public DNS/HTTP, actual app/API behavior. Tunnel-active or generic HTTP 200 is not sufficient proof of correct content.
6. **Protect external routing.** Do not change DNS, public hostname routes, production origin, credentials, or release state without explicit scope and verified rollback. Never request Cloudflare login details/tokens in chat; provide a safe dashboard URL when an authenticated action is needed.
7. **Report with evidence, then continue.** State source commit/dirty status, build command/result, artifact identity/path, dev checks, production promotion status, rollback artifact, unknowns. A milestone report is not a stopping condition; continue authorized safe steps until done or genuinely blocked.

## Verification checklist

- [ ] Existing domain/cutover recovered from session history; current mapping verified.
- [ ] WSL source checkout/Git state confirmed; dirty work preserved.
- [ ] VM build workspace is dedicated, not canonical mutable source.
- [ ] Candidate build checks pass; artifact hash/manifest recorded.
- [ ] `dev` serves candidate artifact and intended APIs.
- [ ] Promotion uses same artifact identity; prior production artifact retained.
- [ ] `app` serves promoted release and expected routes.
- [ ] Tunnel/origin/public reachability tested independently.

## Failure handling

- If WSL SSH fails but Windows SSH works, use Windows-side `wsl.exe` under the distro owner for administration. Do not let WSL portproxy failure block independent work; distinguish host-control SSH from SSH into distro.
- Diagnose DNS failure separately from connector/origin health. For HTTP 502, correlate ingress with local listener and app health before changing routes.
- Do not duplicate build/deploy/migration after timeout. Reconnect and inspect the same job process, log, status, and output.
- If production rollback is unclear, stop before production change; continue safe read-only and candidate work.
