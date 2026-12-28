# Multi-Profile Studio Team Architecture & Git Worktree Isolation

## 1. Conceptor-Implementer Model
In a collaborative studio setup (e.g. Studio Lead, Frontend Lead, Backend Lead):
- **Humans are Conceptors & Auditors**: They define modular architecture, review diffs, and approve logic. They interact primarily via mobile/desktop Telegram or GitHub PR review UI.
- **Hermes Profiles are Implementers**: Each human lead is paired with a dedicated Hermes profile running an autonomous Telegram bot gateway.

```
[Telegram Supergroup (Topics)]
 ├── #general       (Team discussions)
 ├── #frontend-bot  (Frontend Lead <-> FE Hermes Bot)
 ├── #backend-bot   (Backend Lead  <-> BE Hermes Bot)
 └── #lead-orchestrator (Studio Lead <-> Lead Ujang)
```

## 2. Multi-Profile Setup on a Single Server
All profiles share a single local inference gateway (e.g. 9Router at `127.0.0.1:20128`) to pool subscriptions and tokens, but maintain completely isolated memory, sessions, and credentials.

1. **Create Profiles**:
   ```bash
   hermes profile create frontend-r
   hermes profile create backend-a
   ```
2. **Configure Dedicated Telegram Bots**:
   In `/home/agentops/.hermes/profiles/<profile>/.env`, specify unique `TELEGRAM_BOT_TOKEN` for each bot created via `@BotFather`.
3. **Start Profile Gateways Independently**:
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

## 4. Compute vs. Web Production Sizing
- **Dev / Builder Node (Hermes Server)**: Requires minimum **2 vCPU and 4 GB RAM** (e.g. Azure `Standard_B2s` / `B2ats_v2`). 1 vCPU / 1 GB RAM (e.g. B1s) fails during `npm run build` or heavy AST parsing due to Linux kernel OOM killer.
- **Production Web Apps**: Deploy static/SSR frontends (Next.js, Vue) to free edge serverless CDNs (Vercel, Cloudflare Pages). 500 MB RAM VMs cannot sustain concurrent traffic bursts if running monolithic Next.js SSR + background tasks.
