---
name: remote-web-project-handoff
description: Use for remote web preview, tunnel, and source handoff.
version: 1.0.0
author: Ujang
license: MIT
metadata:
  hermes:
    tags: [remote-development, web-preview, tunnel, source-handoff, nextjs, zip]
    related_skills: [visual-qa-playwright, containerized-gateway-deployment, github-repo-management]
---

# Remote Web Project Preview & Handoff

Use this skill when a web project lives on a remote Linux server but the user
needs to preview it from a laptop, demonstrate it to a supervisor, or receive a
clean copy without a local IDE.

## Core principle

**Inspect → recover → serve locally → tunnel safely → verify → hand off.**

Never claim a preview URL or a completed handoff from a process-start message
alone. Verify the origin endpoint and the externally reachable URL with real
HTTP requests.

## Establish the project and delivery mode

First determine whether the user needs preview only, live development, source
handoff, or remote editing. Inspect the project root, package scripts, build
output, current listeners, and available disk before mutating anything.

For remote editing, recommend code-server over a named authenticated tunnel;
do not expose an editor through a random quick tunnel for sustained use.

## Recover Next.js preview failures

For `Cannot find module './948.js'` from `.next/server/webpack-runtime.js`,
treat the `.next` development cache as the first hypothesis. Do not patch
generated chunks manually:

1. Stop the stale dev server.
2. Remove only the generated `.next` directory.
3. Run `npm run build`.
4. Verify affected routes locally with HTTP requests.
5. Prefer serving generated `out/` for a short supervisor demo when
   `output: "export"` is configured. Bind only to `127.0.0.1`.
6. Start `next dev` only if live hot reload is actually required.

A successful build is not enough: route-level HTTP checks must return the
expected status.

## Temporary preview tunnel

For a short laptop demo without domain/account credentials:

- Serve built static output on `127.0.0.1`.
- Create a separate Cloudflare Quick Tunnel to that localhost origin.
- Verify the exact generated `trycloudflare.com` URL over HTTPS.
- Tell the user the URL is ephemeral and changes after reboot or restart.
- Never open the raw application port to the LAN or internet as fallback.

Quick Tunnels are testing-only: not a permanent domain, admin editor, or
streaming OpenAI-compatible API. Use a Named Tunnel with a user-owned domain
and authentication for permanent access.

## Clean source archive

Archive the project directory rather than splitting source across unrelated
folders. Include `app/`, `src/`, `tests/`, `e2e/`, `public/`, `docs/`, package
manifests, build configs, README, and DESIGN.md. Exclude `node_modules/`,
`.next/`, `out/`, `dist/`, `.env`, `.env.*`, API keys, credentials, private
certificates, temporary archives, and machine-local caches.

After creating the archive, verify its size, entry count, and absence of secret
and generated paths. Prefer one archive; split only if the messaging
attachment limit rejects the single archive.

## User-side run instructions

Windows PowerShell:

```powershell
cd "$HOME\Downloads"
Expand-Archive .\project.zip -DestinationPath .\project -Force
cd .\project
npm ci
npm run dev
```

Linux/macOS:

```bash
cd ~/Downloads
unzip -o project.zip -d project
cd project
npm ci
npm run dev
```

Mention Node.js LTS if `npm` is unavailable. Never instruct the user to copy
server secrets.

## Truthful handoff

Separate verified HTTP/build/test output from synthetic test evidence, mock/seed
content, and HUMAN QA REQUIRED items. A dashboard containing seed metrics must
not be presented as empirical research results. When a DESIGN.md is supplied,
preserve it exactly, lint it when possible, and implement its tokens without
inventing new brand rules.

## Pitfalls

- A Quick Tunnel can remain running while localhost is dead; check both.
- A static server can serve stale `out/`; rebuild after source edits.
- `npm run build` can pass while a dev cache still fails; clean `.next`.
- Do not include `node_modules` merely because the user says “zip the folder”.
- Do not expose a code editor, admin dashboard, or API through a random URL
  without authentication.

## Support references

- `references/nextjs-recovery.md` — recovery and route verification recipe.
- `references/zip-handoff.md` — clean archive and extraction details.
