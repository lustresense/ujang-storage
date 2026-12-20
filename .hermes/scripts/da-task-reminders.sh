#!/usr/bin/env bash
set -euo pipefail
exec /usr/bin/python3 /home/agentops/.hermes/skills/productivity/daily-assistant/scripts/task_reminders.py "$@"
