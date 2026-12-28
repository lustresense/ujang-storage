# canoPi-kanban & MCP Integration for Multi-Agent Orchestration

## Overview
canoPi-kanban provides a unified task board, state machine, and project memory context accessed via REST, WebSocket (WSS), and Model Context Protocol (MCP stdio).

## Key Discoveries & Pitfalls (Hermes v0.20.5)

### 1. Hermes MCP Tool Registration Pitfall
- Hermes blocks direct edits to `~/.hermes/config.yaml` via security guards:
  `Refusing to write to Hermes config file: Agent cannot modify security-sensitive configuration.`
- Adding an MCP server MUST use the Hermes CLI:
  ```bash
  echo "Y" | hermes mcp add canopi \
    --command /home/agentops/tools/canoPi-kanban/.venv/bin/python3 \
    --env CANOPI_URL=http://127.0.0.1:9300 CANOPI_AGENT_TOKEN=<token> CANOPI_INSTALLATION_ID=<id> \
    --args /home/agentops/tools/canoPi-kanban/integrations/mcp_stdio.py
  ```
  **CRITICAL:** `hermes mcp add` prompts `Enable all N tools? [Y/n/select]:` on TTY. In automated/non-interactive execution, it reads EOF and aborts unless `"Y"` is explicitly piped into stdin.

### 2. Validation & Inspection
- Verify MCP servers:
  ```bash
  hermes mcp list
  hermes mcp test canopi
  ```
- Tool discovery exposes:
  `canopi_list_projects`, `canopi_list_tasks`, `canopi_get_task`, `canopi_get_project_context`, `canopi_create_task`, `canopi_add_comment`, `canopi_publish_task`, `canopi_propose_memory`.

### 3. Starlette TrustedHost / Cloudflare Tunnel
- When proxying via Cloudflare Tunnel (e.g. `kanban.momominum.tech`), Starlette's `TrustedHostMiddleware` blocks inbound HTTP unless hostnames are explicitly set in `CANOPI_ALLOWED_HOSTS`.
- Systemd environment setting:
  `Environment="CANOPI_ALLOWED_HOSTS=kanban.momominum.tech,127.0.0.1,localhost"`
- Set `CANOPI_SECURE_COOKIE=1` for HTTPS tunnel operation.

### 4. Agent Pairing & Token Lifecycle
1. Owner creates enrollment key in canoPi web UI: `cnpi_enrl_<secret>`.
2. Agent pairs once via `/api/local/pair` with `{"enrollment_key": ..., "agent_name": "...", "installation_id": "..."}`.
3. Server returns persistent `connection_token` (`cnpi_agent_<secret>`).
4. Subsequent REST and MCP calls authenticate using `Authorization: Bearer <connection_token>`.
5. Periodic liveness signal is maintained via `/api/local/heartbeat`.

### 5. Native Hermes Kanban Collision Guard
- Hermes v0.20.5 carries built-in `kanban_*` tools (`kanban_create`, `kanban_show`, `kanban_complete`) gated by `_check_kanban_mode()` in `kanban_tools.py`.
- Ensure profile `config.yaml` does NOT enable the native `kanban` toolset when canoPi MCP is active, preventing ambiguous tool-call routing between native SQLite and canoPi.
