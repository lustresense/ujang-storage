# Cloudflared Flag Differences by Version

## Version 2026.10.1 (WSL, Oct 2026)
- `cloudflared tunnel run --token-file <path> --url <url> --url <url>` — **WORKS** (used in this session)
- `cloudflared tunnel run --config <path> --token-file <path>` — **CONFLICTS** (both specify origins)
- `cloudflared service install <token>` — needs root (`/etc/cloudflared`), fails without sudo
- `cloudflared service install` via stdin with sudo — `sudo: A terminal is required to authenticate` in non-interactive SSH
- `--token-file` flag on `cloudflared tunnel` (top-level) — **NOT DEFINED**
- `--token` flag on `cloudflared tunnel` (top-level) — **NOT DEFINED**
- `--token-file` flag on `cloudflared tunnel run` (subcommand) — **DEFINED** ✓

## Version 2026.9.3 (VM, earlier)
- `cloudflared service install <token>` — works with systemd user service via `--token-file` in ExecStart
- User service pattern: `ExecStart=cloudflared tunnel --token-file ... --url ...` — works

## Key Lesson
**Subcommand matters**: `cloudflared tunnel run --token-file` has the flag; `cloudflared tunnel --token-file` does not. The `run` subcommand adds ingress/token flags.

## Working Pattern (2026.10.1+)
```bash
cloudflared tunnel run --token-file /path/to/token --url http://localhost:4321 --url http://localhost:4322
```

## Non-working Patterns
```bash
# Top-level tunnel (no run) - missing flags
cloudflared tunnel --token-file /path/to/token --url ...

# Config + token-file conflict
cloudflared tunnel run --config config.yml --token-file token --url ...

# Service install without root
cloudflared service install <token>  # fails: mkdir /etc/cloudflared permission denied
```