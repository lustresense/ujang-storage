# OmniRoute Docker case notes (verified August 2026)

## Official upstream

- Repository: `diegosouzapw/OmniRoute`
- Tested release/image: `diegosouzapw/omniroute:3.8.50`
- Do not substitute `:latest` for a pinned release tag during initial deployment.

## Minimal isolated shape

- Persistent data: named Docker volume mounted at `/app/data`.
- Local-only ports used by the official image:
  - dashboard `127.0.0.1:20128 -> 20128`
  - OpenAI API bridge `127.0.0.1:20129 -> 20129`
  - live dashboard WS `127.0.0.1:20132 -> 20132`
- Use `--restart unless-stopped --stop-timeout 40` to let SQLite/WAL checkpoint gracefully.
- Compatible hardening verified: `--memory=2g --memory-reservation=1g --cpus=1.0 --pids-limit=512 --security-opt no-new-privileges:true --cap-drop ALL`.
- Runtime heap config verified: `OMNIROUTE_MEMORY_MB=1024` and `NODE_OPTIONS=--max-old-space-size=1024`.

## Required security env

Generate and protect: `JWT_SECRET`, `API_KEY_SECRET`, `STORAGE_ENCRYPTION_KEY`, `INITIAL_PASSWORD`, `OMNIROUTE_WS_BRIDGE_SECRET`, `MACHINE_ID_SALT`.

Set `REQUIRE_API_KEY=true` and `ALLOW_API_KEY_REVEAL=false`. Use `AUTH_COOKIE_SECURE=false` only while access is strictly local HTTP; change to `true` alongside a real HTTPS ingress.

## Test observations

- `/api/monitoring/health` returned a healthy JSON response.
- `/v1/models` without Bearer key returned `401`; with an API key created via `POST /api/auth/login` then `POST /api/keys`, it returned `200`.
- With no upstream provider/account configured, a completion cannot validate model routing. Report the resulting gateway response separately from a provider-backed completion test.
- Streaming request reached the gateway and emitted SSE frames even without provider configuration; that is not evidence of upstream streaming quality.
- Restarting only the OmniRoute container preserved `storage.sqlite` and the created API key.

## Concurrency caveat

The desired account concurrency cap is not a documented global env variable. OmniRoute holds per-account/connection concurrency in provider connection configuration. Set `maxConcurrent=2` on each connection after it is created and before traffic is enabled.

## Cloudflare evidence

Cloudflare’s current Quick Tunnel docs classify `trycloudflare.com` as testing/development only, state no production SLA, a random generated hostname, and no Server-Sent Events support. Do not use it as a primary OpenAI-compatible streaming endpoint. A Cloudflare Named Tunnel requires the user’s domain/zone and account authentication/token.
