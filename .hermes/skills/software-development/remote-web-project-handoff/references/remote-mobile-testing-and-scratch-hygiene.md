# Remote Mobile-First Testing & Scratch Disambiguation

## Context
When a user is remote (directing work from a smartphone via messaging with no local laptop/IDE), the agent must act as the autonomous engineer, leaving the user strictly in the "director/evaluator" seat.

## Pattern: Stale Scratch vs Authoritative Remote Branch
In server environments where the working folder is not directly bound to `.git` (or has local drift), local files may contain stale, experimental, or conflicting scratch artifacts (e.g., placeholder landing pages, dummy camera providers, or dead test files) that break production builds or display the wrong user experience.

1. **Verify Remote Branch Authority**:
   - Check remote canonical branches (e.g. `gh api repos/<org>/<repo>/git/trees/<branch>?recursive=1`).
   - If user reports unexpected UI elements (e.g., "why does the landing look like X instead of onboarding Y?"), cross-reference local tree against remote tree before editing.
2. **Quarantine Scratch Files**:
   - Do NOT simply delete local uncommitted files if they might contain uncommitted work.
   - Move unreferenced scratch files to an archive/backup folder (e.g., `../leftover_backup/`).
   - Resync canonical modules (e.g., `src/components/onboarding/`, `CameraIntro.tsx`, `TutorialBrochure.tsx`).
3. **Verify Build & Local Port Handshake**:
   - Run typecheck and full test suites (`npm run typecheck`, `npm test`).
   - Clean stale next caches (`rm -rf .next out`).
   - Run `npm run build` to ensure static export finishes cleanly.
   - Clean stale listeners before spawning `npx serve -s out -l tcp://127.0.0.1:<port>`.
   - Probe localhost HTTP (`curl -sI http://127.0.0.1:<port>/`) to verify exact HTTP 200 and route headers.
4. **Quick Tunnel Verification**:
   - Spawn `cloudflared tunnel --url http://127.0.0.1:<port>`.
   - Read the generated `trycloudflare.com` URL from the log output.
   - Perform an external `curl -sI https://<subdomain>.trycloudflare.com/` probe.
   - Send the verified HTTPS link directly to the user for instant mobile evaluation.
