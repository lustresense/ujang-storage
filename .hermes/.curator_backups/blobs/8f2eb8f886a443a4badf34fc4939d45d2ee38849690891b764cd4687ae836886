---
name: containerized-gateway-deployment
description: "Use when securely deploying a persistent local API gateway."
version: 1.0.0
---

# Containerized Gateway Deployment

Deploy a self-hosted API gateway as an isolated, persistent Docker service without disturbing existing workloads.

## Preconditions and safety boundary

1. Audit before installing or mutating anything:
   - OS, available RAM/CPU/disk, Docker daemon + Compose availability.
   - port conflicts on every planned published port.
   - existing containers, listening services, firewall state, tunnel processes, and relevant systemd services.
2. Do not stop, restart, or reconfigure unrelated services to make room. Treat existing tunnels and private-network agents as owned workloads unless the user explicitly scopes them in.
3. Verify Docker access using the exact process context that will run deployment commands. If the current agent process lacks a newly granted supplemental `docker` group, do not restart the agent/service. A minimal, reversible `sg docker -c '…'` child shell can run Docker operations after NSS shows the user in the group.
4. Pin an immutable/explicit upstream release tag. Do not use `latest` when a versioned official release is available. Verify the official upstream repository and deployment documentation first.

## Secure deployment baseline

- Bind gateway ports to `127.0.0.1` until a deliberately designed public ingress exists.
- Use a dedicated named volume for application data; mount no host project, agent, credential, or Docker-socket paths unless expressly required and risk-reviewed.
- Set `restart: unless-stopped` / equivalent restart policy and a graceful stop timeout appropriate for SQLite/WAL shutdown.
- Apply a hard memory ceiling and a smaller runtime heap ceiling. Also consider CPU and PID caps.
- Do not use privileged mode; drop capabilities and set `no-new-privileges` where compatible.
- Generate all documented required secrets with cryptographic randomness. Store them in a dedicated `0700` directory and `0600` secret file; never print values in commands or reports.
- Require API authentication and disable key reveal where supported.
- Set secure auth cookies only after an HTTPS ingress is actually used; local HTTP needs a compatible temporary setting.

## Verify, do not infer

After start, verify using real outputs:

1. Container is running and healthy; inspect effective image, restart policy, port maps, cgroup limits, privileged/capability state.
2. Health/dashboard endpoint works locally.
3. API endpoint rejects an unauthenticated request when API auth is required.
4. Create a test API key through the application’s documented management flow, save it permission-restricted, and verify authenticated API access. Never return the raw key to chat.
5. Run non-streaming and streaming completion tests when an upstream provider is configured. If no provider exists, distinguish gateway-path success from an actual upstream completion; do not connect providers or alter routing/quota policy without user authorization.
6. Restart only the new gateway container; confirm database persistence and continued authentication after restart.
7. Measure actual runtime RAM from container stats, not configured limits alone.

## Tunnels and public access

Research the current official tunnel provider documentation before exposing anything. Do not expose raw local ports as a fallback.

For Cloudflare Quick Tunnels specifically, treat them as testing-only unless current docs explicitly change this: their hostname is random/ephemeral, they have no production SLA, and Cloudflare documents no SSE support. Therefore they are not suitable as a primary streaming LLM/OpenAI-compatible API endpoint. Prefer a named, authenticated tunnel tied to a domain/zone, or retain private networking until the user supplies necessary domain/account credentials.

## Provider concurrency

Do not invent environment variables from a desired policy. Verify whether the gateway implements concurrency as global, per-provider, or per-connection settings. If concurrency is per connection/account, configure the requested cap on each newly created connection before it receives traffic; document that it cannot be applied before a provider account exists.

## Report template

Report only verified values:
- installation method and exact version/image
- local/public URL and binding scope
- health/container status, configured limits, and actual RAM
- API-auth state
- concurrency setting/status and any prerequisite
- non-streaming and streaming result, separating gateway-only from upstream-tested results
- tunnel suitability verdict
- created files, volume, and service/container names
- secrets omitted

## Reference

- `references/omniroute-docker-case.md` — verified OmniRoute-specific environment, validation, and Cloudflare evidence from an August 2026 deployment.
