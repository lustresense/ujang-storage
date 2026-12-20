#!/usr/bin/env bash
set -euo pipefail
export DA_MAX_ACTIVE_TASKS=25
exec /usr/bin/env python3 /home/agentops/.hermes/skills/productivity/daily-assistant/scripts/da_run.py morning "$@"