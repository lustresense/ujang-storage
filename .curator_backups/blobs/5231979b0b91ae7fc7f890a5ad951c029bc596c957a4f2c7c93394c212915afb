# Vibecoding Team Architecture & Resource Optimization

## 1. Studio Conceptor-Implementer Model
In multi-developer vibecoding workflows (e.g., Lead, Frontend, Backend):
- **Humans as Conceptors & Code Auditors**: Team leads define requirements, modular boundaries, and review diffs via PR review or IDEs. They do not write boilerplate manually.
- **Dedicated Hermes Profiles as Implementers**: Each human developer is paired with a distinct Hermes profile and dedicated Telegram bot token.

```
[Telegram Forum / Supergroup]
 ├── #general       (Team discussions)
 ├── #frontend-bot  (Frontend Lead <-> FE Hermes Bot)
 ├── #backend-bot   (Backend Lead  <-> BE Hermes Bot)
 └── #lead-orchestrator (Studio Lead <-> Lead Ujang)
```

## 2. Multi-Profile Setup with Shared AI Gateway
All profiles run on a single host machine, sharing one 9Router gateway (`127.0.0.1:20128`) to pool subscriptions and tokens, while maintaining fully isolated memory, sessions, and environment variables:
```bash
hermes profile create frontend-r
hermes profile create backend-a
```
Set unique Telegram bot tokens in `~/.hermes/profiles/<profile>/.env` and launch services independently:
```bash
hermes -p frontend-r gateway start
hermes -p backend-a gateway start
```

## 3. Git Identity & Collision Prevention
When multiple agents write code to the same repository, simultaneous writes to the same working directory cause index lock crashes (`fatal: Unable to create '.git/index.lock'`), fuzzy patch failures, and overwritten changes.

### Solutions:
1. **Per-Profile Git Identity**:
   Lock Git identity inside each profile's environment or system prompt:
   - Frontend Bot: `GIT_AUTHOR_NAME="Lead R" GIT_AUTHOR_EMAIL="r@studio.com"`
   - Backend Bot: `GIT_AUTHOR_NAME="Lead A" GIT_AUTHOR_EMAIL="a@studio.com"`
   Commits pushed to GitHub reflect the actual human contributor's avatar and commit history.
2. **Git Worktree Isolation**:
   Never let two agents share a single checked-out working directory.
   Use git worktrees for isolated branches:
   ```bash
   git worktree add /srv/worktrees/fe-task-123 -b fe/auth-modal
   git worktree add /srv/worktrees/be-task-456 -b be/auth-jwt
   ```
   Each agent works in its own physical folder, builds and tests without port or lock conflicts, commits, pushes, and removes the worktree (`git worktree remove`).
3. **Ephemeral Workspace Lifecycle**:
   Clone/branch on-demand -> implement & run linter/tests -> push PR to GitHub -> purge local temporary directory. Keeps server disk bounded (<40% usage).

## 4. Native delegate_task vs. External CLI Wrappers (Claude Code / AGY)
When orchestrating coding tasks, avoid invoking external interactive CLI binaries (`claude -p`, `agy`) inside terminal tool loops:
- **Double Context & Token Waste**: Terminal CLIs stream ANSI escape codes, progress animations, full file diffs, and conversational padding into stdout. When captured as tool output, this forces the parent agent to ingest thousands of redundant input tokens per round-trip.
- **Interactive Stdin Hangs**: CLI applications built for terminal users often prompt for directory trust (`Trust this folder? [y/n]`), bypass confirmations, or permission grants. Without continuous pseudo-terminal handling, these prompts block the subagent indefinitely.
- **Native delegate_task Advantage**: Spawns an isolated child subagent with a clean context window. The child uses direct native tools (`read_file`, `patch`, `terminal` for builds/tests) and returns only a compact, verified summary (e.g. branch name, test status, diff summary) back to the parent. Parent context remains pristine and token consumption is minimized.

## 5. Low-Resource Production Stack (React + Golang vs. Monolithic Next.js)
For budget VPS instances (e.g. 512 MB RAM):
- **Avoid Monolithic Next.js SSR**: Node.js runtime idles at ~150–180 MB RAM, and build/compilation easily spikes to 1.5–2 GB RAM, triggering the Linux kernel Out-Of-Memory (OOM) killer. Under traffic spikes, connection buffers exhaust memory instantly.
- **Golang API + React SPA**:
  - Go compiles to a single native binary with minimal runtime overhead (idle RAM ~15–30 MB, goroutines allocate ~2 KB per connection).
  - React (Vite SPA) outputs pure static assets hosted on free edge CDNs (Cloudflare Pages), offloading all rendering computation to client browsers.
- **Crawler OpenGraph (OG) Preview Handling**:
  - Social media and messaging crawlers (WhatsApp, Facebook, Telegram) do not execute JavaScript. A client-side SPA produces empty preview cards.
  - Solution: In the Go backend, inspect the `User-Agent` header for crawler signatures (`WhatsApp/`, `facebookexternalhit/`, `TelegramBot`). For crawler requests, serve a lightweight static HTML template containing relevant `<meta property="og:...">` tags fetched directly from the database; human visitors are routed to the SPA.
- **Database Selection on Low Tiers**:
  - Never use object storage APIs (Google Drive, Dropbox) as databases: lack of ACID row-locking causes data loss during concurrent writes (race conditions), download/upload round trips take 500ms–2s, and API quotas trigger HTTP 429 errors.
  - Prefer serverless distributed SQL (e.g. Cloudflare D1 with 5M reads/day, 100k writes/day, 5GB storage) or free managed PostgreSQL (Supabase, Neon). This completely removes database memory load from the 512 MB VPS.
