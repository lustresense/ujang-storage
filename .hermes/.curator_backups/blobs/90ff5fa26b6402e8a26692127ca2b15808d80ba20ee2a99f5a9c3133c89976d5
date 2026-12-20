# Automated Offsite Backup & Cloud Storage Pitfalls (Rclone, Drive, Telegram, S3)

Guidelines for creating automated, unattended offsite backups of local server gateways (Hermes, 9Router, and local services) without human intervention or token expirations.

---

## 1. Lightweight Selective Backup Boundary

A full home-directory or `~/.hermes` archive can easily exceed gigabytes due to git histories, virtual environments, binaries, and caches. To ensure fast, lightweight (<50MB) backups:

### Essential Paths to Include
- Hermes:
  - `~/.hermes/config.yaml`
  - `~/.hermes/skills/`
  - `~/.hermes/memories/`
  - `~/.hermes/profiles/`
  - `~/.hermes/sessions/`
  - `~/.hermes/state/`
  - `~/.hermes/plugins/`
  - `~/.hermes/cron/`
  - `~/.hermes/plans/`
  - `~/.hermes/gateway/`
  - `~/.hermes/scripts/`
  - `~/.hermes/platforms/`
- 9Router:
  - `~/.9router/` (contains `db/data.sqlite`, `jwt-secret`, `machine-id`, `auth/`)
  - Any deployment `.env` and `open-sse/config/`
  - `~/.config/9router/` and user systemd service units

### Crucial Exclusions (Massive bloat)
- Exclude: `node_modules`, `.cache`, `hermes-agent/`, `cache/`, `logs/`, `audio_cache/`, `image_cache/`, `node/`, `bin/`, `kanban/node_modules/`.
- Compressing only the essential state produces an archive of ~20–30MB that compresses in ~2 seconds with negligible RAM usage.

---

## 2. Rclone Google Drive 2026 Retirement & OAuth Traps

### The 2026 Shared Client-ID Retirement
- Historically, Rclone allowed leaving `client_id` and `client_secret` blank during Google Drive configuration to use Rclone's built-in OAuth app.
- **Update 2026**: Google started charging for API requests on high-volume shared credentials. Rclone officially scheduled the retirement of the shared client ID in 2026 (issuing warnings in Rclone v1.75+). Leaving client credentials blank will fail.

### The GCP OAuth "Testing" Status 7-Day Trap
- When users create an OAuth Client ID in Google Cloud Console, Google sets the OAuth consent screen to "Testing" by default.
- In "Testing" mode, Google forcefully revokes refresh tokens after **7 days**, breaking unattended cron/backup jobs weekly.
- Moving to "Production" in GCP triggers unverified app warnings, branding requirements, and potential domain verification obstacles.

### Recommended Drive Solution: Google Service Account
- For unattended servers, bypass OAuth user consent entirely by using a Google Service Account (`service_account_file` in Rclone).
- Steps:
  1. Create a Service Account in GCP and generate a key JSON.
  2. Create a specific backup folder in Google Drive and share it directly with the Service Account email as Editor.
  3. Point Rclone to the JSON key file.
- Benefits: Zero browser authentication, zero 7-day token expiration, and no shared quota throttling.

---

## 3. Alternative Zero-OAuth Offsite Backup Targets

When Google Cloud Console setup overhead is undesirable, use simpler offsite transports:

1. **Telegram Bot API (Native Delivery)**
   - If a Telegram gateway/bot is already active on the server, upload the `.tar.gz` directly via `sendDocument`.
   - Payload must be under Telegram's 50MB bot upload limit (which the ~22MB selective snapshot easily satisfies).
   - Zero external credentials; delivers directly to a private backup chat/channel.

2. **S3-Compatible Object Storage (Cloudflare R2 / Backblaze B2)**
   - Rclone supports S3 natively without OAuth redirect flows.
   - Only requires static `Access Key ID` + `Secret Access Key`.
   - Generous free storage tiers (10GB free/month) and permanent credential validity.

3. **GitHub Private Releases**
   - If the host already possesses authenticated `gh` CLI credentials (e.g. `~/.config/gh/hosts.yml`), nightly backups can be attached as assets to a private repo release (`gh release create <tag> <file>`).
