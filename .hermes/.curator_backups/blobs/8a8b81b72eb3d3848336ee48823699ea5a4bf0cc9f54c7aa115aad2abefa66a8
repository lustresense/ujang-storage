# Multiplex Profile Cleanup & Zombie Cron Loop Trap

## 1. The Running Gateway Regeneration Trap

When consolidating multiple Hermes profiles (e.g. `dadang`, `udin`, `paorchestrator`) down to a single `default` profile:
- **Symptom**: You delete the physical folders in `~/.hermes/profiles/` (via CLI or GUI file manager), but moments later directories like `~/.hermes/profiles/dadang/cron/`, `paorchestrator/cron/`, etc. reappear with `.tick.lock` and `ticker_heartbeat`.
- **Root Cause**: The running `hermes-gateway.service` process maintains the active multiplexed profiles in memory. Its internal cron/ticker loop fires periodically for each configured profile and automatically recreates missing state directories.

## 2. Complete Cleanup & De-multiplexing Sequence

To permanently remove profile branches without zombie directory regeneration:

1. **Unset Gateway Routing in `~/.hermes/config.yaml`**:
   ```bash
   hermes config unset gateway.profile_routes
   hermes config set gateway.multiplex_profiles false
   hermes config unset gateway.multiplex_profile_allowlist
   ```
2. **Restart the Gateway Service**:
   Apply the configuration changes so the gateway drops the secondary profiles from in-memory scheduling:
   ```bash
   export XDG_RUNTIME_DIR=/run/user/$(id -u)
   systemctl --user restart hermes-gateway.service
   ```
3. **Purge the Physical Directories**:
   Only after the gateway restarts with single-profile configuration, remove the leftover profile directories:
   ```bash
   rm -rf ~/.hermes/profiles/*
   ```

## 3. Team Bots Independence Rule

- **Do Not Conflate Server Profiles with Team Bots**: `dadang` and `udin` folders in `~/.hermes/profiles/` were historical personas on the Ujang bot. Real worker bots (Udin `@udinsensebot`, Dadang `@dadangsensebot`, Asep `@asepsensebot`) run independently on remote machines (e.g. PC kampus WSL) with their own dedicated bot tokens and Hermes sessions.
- Removing server-side profile directories does not affect the external worker bots.
