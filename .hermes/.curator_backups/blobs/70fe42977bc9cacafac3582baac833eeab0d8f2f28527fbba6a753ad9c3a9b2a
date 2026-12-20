# Antigravity CLI (`agy`) — Command Reference

## Core Commands

| Command | Description |
|---------|-------------|
| `agy` | Start interactive TUI |
| `agy -p "prompt"` | Headless mode, execute prompt and exit |
| `agy --conversation <id>` | Resume a previous conversation (no `--resume` flag in 1.5.13) |
| `agy install` | Configure shell environment (PATH, completions) |
| `agy update` | Update to latest version |
| `agy changelog` | Show release notes |
| `agy models` | List available models for current account |
| (auth) | No `login`/`logout`/`auth` subcommand in 1.5.13 — auth is slash commands `/login` `/logout` inside a session only |

## Slash Commands (Interactive Mode)

| Command | Description |
|---------|-------------|
| `/goal <prompt>` | Autonomous long-running execution with dynamic subagents |
| `/grill-me` | Interactive planning session |
| `/agents` | List/manage custom agents and subagents |
| `/usage` or `/quota` | Show current quota/usage |
| `/credits` | Show remaining credits |
| `/help` | Show all slash commands |

## Headless Flags

| Flag | Description |
|------|-------------|
| `-p, --prompt <string>` | Prompt to execute |
| `--output-format <json\|text>` | Output format (default: text) |
| `--json-schema <file>` | Validate output against JSON schema |
| `--dangerously-skip-permissions` | Skip permission prompts (headless) |
| `--model <name>` | Override model for this run |
| `--effort <low\|medium\|high>` | Reasoning effort tier |

## Config & State

| Path | Purpose |
|------|---------|
| `~/.gemini/antigravity-cli/` | Main config directory |
| `~/.gemini/antigravity-cli/settings.json` | User settings |
| `~/.gemini/antigravity-cli/mcp_config.json` | MCP server configs |
| `~/.gemini/antigravity-cli/plugins/` | Installed plugins |
| `~/.agents/skills/` | User skills (project: `.agents/skills/`) |
| `~/.agents/agents/` | Custom agents |

## MCP Server Config Example
```json
{
  "servers": {
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "/path/to/root"]
    }
  }
}
```

## Plugin Import
```bash
agy plugin import gemini  # Import Gemini CLI plugins
agy plugin import claude  # Import Claude Code plugins
```

## Permissions
- `allow` / `deny` lists in settings.json control tool access
- Sandbox: `--sandbox` flag for isolated execution