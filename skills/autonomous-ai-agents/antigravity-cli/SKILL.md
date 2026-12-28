---
name: antigravity-cli
description: Use Google Antigravity CLI (`agy`) for agentic coding tasks.
---

# Antigravity CLI (`agy`) Delegation

Google's agentic coding CLI. Go binary, replaced Gemini CLI for individual accounts (18 Jun 2026).

## Install
```bash
curl -fsSL https://antigravity.google/cli/install.sh | bash
# or: winget install Google.AntigravityCLI (Windows)
```
Binary: `agy` → `~/.local/bin/agy`
Config: `~/.gemini/antigravity-cli/`

## Key Capabilities
- **Models**: Gemini 3.6 Flash/Pro, Claude Sonnet/Opus 4.6, gpt-oss-120b (via `agy models`)
- **Modes**: Interactive TUI, headless (`agy -p "prompt"`), JSON output (`--output-format json`)
- **Slash commands**: `/goal` (autonomous long-run), `/grill-me` (interactive planning), `/agents` (subagent management), `/usage` (quota)
- **Dynamic subagents**: Parallel execution, orchestration
- **MCP servers**, skills, plugins
- **Sandboxing**, permissions system

## Delegation Patterns

### Headless (for automation)
```bash
agy -p "Refactor auth module to use JWT, add tests" --output-format json
```

### With schema validation
```bash
agy -p "Generate OpenAPI spec for /api/users" --json-schema spec.schema.json
```

### Resume conversation
```bash
agy --resume <conversation-id>
```

## Integration with Hermes
- Spawn via `delegate_task` with goal + context, or run `agy -p` directly via `terminal`
- For long `/goal` runs: use background process with `notify_on_complete=true`
- Check quota first: `agy -p "/usage"`

## User Preferences (from memory)
- User: Farchan Deano
- Wants ultra-casual Indonesian communication
- Prefers proactive action on reversible tasks
- Hates corporate speak, unnecessary confirmations
- Uses Nemotron 3 Ultra (1M context) via OpenRouter

## References
- `references/antigravity-cli-commands.md` — full command reference
- `references/antigravity-cli-config.md` — config structure, MCP, skills, plugins
- `references/agy-pa-patterns.md` — PA orchestration invocation patterns, flags, prompt structure, verification loop