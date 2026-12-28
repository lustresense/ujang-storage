# Antigravity CLI (`agy`) — Config & Integration

## Config Structure (`~/.gemini/antigravity-cli/settings.json`)

```json
{
  "theme": "dark",
  "renderingMode": "inline",
  "model": "gemini-3.6-flash-high",
  "effort": "medium",
  "mcpServers": {},
  "permissions": {
    "allow": ["Read", "Write", "Edit", "Bash", "Glob", "Grep"],
    "deny": []
  },
  "sandbox": false,
  "autoUpdate": true,
  "telemetry": false
}
```

## Key Config Keys

| Key | Type | Description |
|-----|------|-------------|
| `model` | string | Default model (from `agy models`) |
| `effort` | string | `low` \| `medium` \| `high` reasoning |
| `mcpServers` | object | MCP server definitions |
| `permissions.allow` | array | Tools allowed without prompt |
| `permissions.deny` | array | Tools always denied |
| `sandbox` | boolean | Enable sandbox isolation |
| `renderingMode` | string | `alt-screen` (TUI) \| `inline` (scrollback) |

## MCP Server Config (`mcp_config.json`)

```json
{
  "servers": {
    "server-name": {
      "command": "npx",
      "args": ["-y", "package-name", "arg1"],
      "env": { "KEY": "value" },
      "serverUrl": "http://localhost:3000"  // for remote servers
    }
  }
}
```

## Skills Directory Structure

```
~/.agents/skills/           # Global user skills
  <skill-name>/
    skill.md                # Skill definition (markdown)
    scripts/                # Optional scripts

Project/.agents/skills/     # Project-scoped skills
```

## Custom Agents (`~/.agents/agents/` or `.agents/agents/`)

```
agents/
  code-reviewer/
    agent.md                # Agent definition
```

```markdown
---
name: code-reviewer
description: Rigorous code review specialist focusing on edge cases and security.
---
You are an expert code reviewer. Analyze diffs carefully and verify edge cases.
```

## Plugin Structure

```
~/.gemini/antigravity-cli/plugins/
  <plugin-name>/
    plugin.json             # Manifest
    skills/                 # Bundled skills
    agents/                 # Bundled agents
    mcp/                    # Bundled MCP servers
```

## Environment Variables

| Variable | Purpose |
|----------|---------|
| `AGY_CONFIG_DIR` | Override config directory |
| `AGY_SKILLS_DIR` | Override skills directory |
| `AGY_AGENTS_DIR` | Override agents directory |

## Hermes Integration Notes

- Headless mode works best for automation: `agy -p "prompt" --output-format json`
- Long `/goal` runs: use `terminal(background=true, notify_on_complete=true)`
- Check quota before long tasks: `agy -p "/usage"`
- Config persists across sessions (file-based)
- Skills/agents are file-based, version-controllable