# Khatmine Bun Monorepo (WSL) — Current Architecture

## Project Path
`/home/user_06/projects/khatmine/`

> **Replaces legacy `khatmine-astrojs` (Astro 5 + React 19).** Reference file `references/khatmine-astro-project.md` is obsolete.

## Stack
| Layer | Technology |
|-------|------------|
| **Runtime / Workspace** | **Bun v1.4+** (native test runner, package manager, HTTP server) |
| **Frontend / Mobile** | **Preact 10** + **Vite 6** + **Capacitor 8** + **React Router 7** |
| **Styling / Motion** | CSS Variables (Design Tokens) + **GSAP 3** — 999px pill geometry, dark/light theme |
| **Backend API** | **Bun HTTP Server** (port 4000) — REST `/api/profile`, `/api/progress`, `/api/sync`, `/api/health` |
| **Database** | **PostgreSQL** (`pg`) — Compare-and-swap (CAS), TLS mandatory (`rejectUnauthorized: true`) |
| **Domain Logic** | `@khatmine/domain` — Hisab trigonometri bola (Qibla), 25 metode jadwal salat, KHGT kalender, 604 pages Mushaf engine, Kemenag waqf |

## Monorepo Structure
```
khatmine/
├── apps/
│   ├── client/          # Preact SPA, Vite build, Capacitor sync
│   └── api/             # Bun HTTP server, PostgreSQL CAS
├── packages/
│   └── domain/          # Pure TS business logic (zero external deps)
├── docs/
│   ├── plan/            # Dated technical/optical plans (revisi UI, fitur baru)
│   └── report/          # Audit execution reports + visual verification
├── scripts/
│   └── serve-web.ts     # Bun production server (port 4321, SPA + /api/* proxy)
└── package.json         # Bun workspace scripts
```

## Key Workspace Scripts (`package.json`)
```json
{
  "scripts": {
    "start": "bun run scripts/serve-web.ts",
    "dev:client": "npm --prefix apps/client run dev",
    "dev:api": "bun --filter @khatmine/api dev",
    "build:client": "npm --prefix apps/client run build",
    "cap:sync": "npm --prefix apps/client run cap:sync",
    "test:api": "bun --filter @khatmine/api test",
    "test:domain": "bun test packages/domain",
    "typecheck": "tsc --noEmit -p tsconfig.json"
  }
}
```

## Production Deployment
- **Systemd Service:** `khatmine-web.service` (user `user_06`)
  - `ExecStart=/home/user_06/.nvm/versions/node/v20.20.2/bin/bun run scripts/serve-web.ts`
  - Port 4321 (client dist + API proxy)
- **Cloudflare Tunnel:** `https://khatmine.lustresense.me/` → local port 4321
- **Build:** `npm --prefix apps/client run build` → `apps/client/dist/`

## Test Gates (All Pass)
- **API:** 131 tests (CAS idempotency, token validation, Content-Type strict, TLS verify)
- **Domain:** 50 tests (Adhan-js parity, waqf markers, 604 pages Mushaf)
- **Typecheck:** `tsc --noEmit` exit 0

## SSH Access (VM 111 → WSL)
```bash
ssh wsl-khatmine 'COMMAND'
# Alias expands to: ssh -i ~/.ssh/id_ed25519_ujang_wsl -o BatchMode=yes -p 2222 user_06@10.252.173.211
```

## Common Commands
```bash
# Build & deploy
ssh wsl-khatmine 'cd /home/user_06/projects/khatmine && npm --prefix apps/client run build'
ssh wsl-khatmine 'systemctl --user restart khatmine-web.service'

# Test
ssh wsl-khatmine 'cd /home/user_06/projects/khatmine && bun run test:api'
ssh wsl-khatmine 'cd /home/user_06/projects/khatmine && bun run test:domain'

# Git sync
ssh wsl-khatmine 'cd /home/user_06/projects/khatmine && git pull origin can'
```

## Visual QA (Playwright Mobile 390x844)
- Live audit script: `~/.hermes/cache/khatmine-test/run_interactive_test.py`
- Video output: `~/.hermes/cache/khatmine-test/khatmine_mobile_demo.mp4`
- Verified flows: Dashboard, Quick Settings, Jadwal, Mushaf Reader, Prayer/Qibla