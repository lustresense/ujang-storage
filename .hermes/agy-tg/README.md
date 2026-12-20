# agy-tg — AGY Native Telegram Bridge (Modular Go)

Single-binary Go bridge (`0% ACP`, `0% SQLite`) untuk mengakses AGY CLI (`--input-format stream-json --output-format stream-json`) langsung lewat Telegram, baik sebagai **standalone gateway tanpa Hermes** (`agy-tg serve`) maupun **dual-engine Unix socket daemon** bersama `hermes-gateway` (`agy-tg serve-socket`).

## Architecture

Modular packages under `cmd/` and `internal/` compile into one static Go binary (`CGO_ENABLED=0`, zero Python/Rust/SQLite dependencies; cross-platform Linux / macOS / Windows untuk mode `serve`):

- `cmd/agy-tg/main.go` — CLI entrypoint (`serve`, `serve-socket`, `hook-session-start`, `check`, `cron`, `version`) + single-instance `serve.lock`
- `internal/config/` — Cross-platform `.env` autoload (UTF-8 BOM safe), `HOME`/`USERPROFILE`, `AGY_ROUTER_BINARY` / Windows install path lookup, `AGY_TG_PROJECTS_DIR`, `AGY_TG_DIRECT_SLASH`, `AGY_TG_REASONING`
- `internal/telegram/` — Direct `net/http` Bot API client, long-poller with sleep/wake socket reset, owner/forum-General auth, `MEDIA:` handler (`C:\...`, `file://C:\...`, `file:///C:/...`), single-bubble progress + live Stop button + `SetMyCommands`
- `internal/streamcli/` — Persistent non-ACP `agy --dangerously-skip-permissions --input-format stream-json --output-format stream-json` session manager, live thinking & pre-tool narration events, FIFO queue, process-tree cleanup (`_unix.go` / `_windows.go`)
- `internal/redact/` — Secret & token scrubber (`Bearer`, JWT, API keys, Telegram bot tokens, URL credentials)
- `internal/router/` — Standalone dispatcher (`serve`), direct slash commands (`/menu`, `/status`, `/project`, `/cd`, `/new`, `/stop`, `/sessions`, `/resume`, `/model`, `/usage`, `/reasoning`, `/help` + `/agy ...`), Forum Topic <-> folder project binding, interactive inline keyboard UI, live diff-only `/usage`
- `internal/socket/` — Local Unix socket server (`serve-socket` on Linux/Unix for `hermes-gateway` + `plugins/agy-router`)
- `internal/state/` — Atomic JSON store (`state.json`, `0600`) menyimpan mapping chat/topic -> conversation UUID, model, folder project, preferensi reasoning, & anti-dobel (percakapan penuh tetap di storage AGY sendiri)
- `internal/fallback/` — Optional OpenAI-compatible 9Router client (`AGY_TG_FALLBACK_MODE=pause` when standalone)
- `internal/cron/` — Lightweight scheduler (`AGY_TG_CRON_ENABLED=false` when standalone)
- `internal/hook/` — Native Go `SessionStart` hook (`agy-tg hook-session-start`)

## Build & Test

```bash
export PATH="/home/agentops/.hermes/go-toolchain/go/bin:$PATH"
export GOPATH="/home/agentops/.hermes/go-toolchain/gopath"
export GOCACHE="/home/agentops/.hermes/go-toolchain/gocache"

go vet ./...
GOOS=windows GOARCH=amd64 CGO_ENABLED=0 go vet ./...
GOOS=darwin GOARCH=arm64 CGO_ENABLED=0 go vet ./...
go test -race ./...

# Windows standalone binary
GOOS=windows GOARCH=amd64 CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o bin/agy-tg-windows-amd64.exe ./cmd/agy-tg
```

## Standalone Laptop / Windows Setup (Tanpa Hermes)

Binary `agy-tg serve` otomatis membaca `.env` dari `AGY_TG_ENV_FILE`, `<folder executable>/.env`, atau `~/.agy-tg/.env` (tanpa menimpa env yang sudah diset OS/systemd).

Jalankan dengan **bot Telegram terpisah** dari `@BotFather` agar tidak bentrok `409 Conflict` dengan VM 111:

```env
TELEGRAM_BOT_TOKEN=<token-bot-baru-dari-BotFather>
AGY_TG_BOT_USERNAME=<username_bot_tanpa_at>
AGY_TG_OWNER_ID=<telegram-user-id-lu>
AGY_TG_ALLOWED_CHATS=<telegram-chat-id-dm-atau-grup>
AGY_TG_DEFAULT_ON=true
AGY_TG_DIRECT_SLASH=true
AGY_TG_REASONING=true
AGY_TG_FALLBACK_MODE=pause
AGY_TG_CRON_ENABLED=false
AGY_TG_RUNTIME_DIR=~/.agy-tg/runtime
AGY_TG_CACHE_DIR=~/.agy-tg/cache
```
