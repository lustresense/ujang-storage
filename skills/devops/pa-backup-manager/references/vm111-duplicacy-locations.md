# VM111 Duplicacy locations (verified 2026-10-26)

- Working dir: `/home/agentops/vm111_backup` (config at `.duplicacy/preferences`, NOT `.duplicacy/config`).
- Snapshot id `vm111-prod`, storage `gcd://PA BACKUP/VM111`, unencrypted. Token via `DUPLICACY_GCD_TOKEN` path only; never read it.
- Script `/home/agentops/scripts/backup_vm111_prod.sh` rsyncs into `vm111_backup/{hermes,config,db_snapshots,scripts}` then runs `duplicacy backup`, then `duplicacy list` to verify.
- Log: `~/scratch/backup_vm111_cron.log`; grep `Snapshot vm111-prod revision` for latest revision.
- "No .duplicacy/config found" is not evidence that backup is missing; read preferences (redact keys) and the log.
- Before claiming new files are covered: confirm they exist under `vm111_backup/hermes/...` with matching sha256, wait for next hourly revision, then selective-restore into an isolated dir and compare SHA256.
