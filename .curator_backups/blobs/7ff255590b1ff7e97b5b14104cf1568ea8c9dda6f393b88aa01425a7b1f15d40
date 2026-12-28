# 9Router Zed AI & External Client Integration

## Overview
How to export and configure 9Router model catalogs for downstream OpenAI-compatible developer clients (specifically Zed Editor / Zed AI).

## 1. Querying 9Router Remote Catalog
- **Endpoint:** `http://9router.momominum.tech/v1/models` (or internal LAN `http://100.115.156.202:20128/v1/models`)
- **Authentication:** `Authorization: Bearer <key>` required for remote calls.
- **User-Agent Requirement:** 9Router/upstream proxy returns `403 Forbidden` for standard Python `urllib` requests. Always pass an explicit User-Agent header (e.g., `User-Agent: curl/7.88.1`).

## 2. Zed Editor Configuration (`language_models.openai_compatible`)
Zed configuration lives in:
- Linux / macOS: `~/.config/zed/settings.json`
- Windows: `%APPDATA%\Zed\settings.json`

### Schema:
```json
{
  "language_models": {
    "openai_compatible": {
      "9router": {
        "api_url": "http://9router.momominum.tech/v1",
        "available_models": [
          {
            "name": "ag/gemini-3.8-flash-high",
            "max_tokens": 200000,
            "max_output_tokens": 32000,
            "max_completion_tokens": 200000,
            "capabilities": {
              "tools": true,
              "images": false,
              "parallel_tool_calls": false,
              "prompt_cache_key": false,
              "chat_completions": true,
              "interleaved_reasoning": false,
              "max_tokens_parameter": false
            }
          }
        ]
      }
    }
  }
}
```

### 9Router Zed-Specific Models:
9Router exposes optimized aliases prefixed with `zd/` specifically designed for Zed editor interactions:
- `zd/claude-sonnet-5-5`, `zd/claude-sonnet-5`, `zd/claude-sonnet-4-6`
- `zd/gpt-6.1-sol`, `zd/gpt-6-sol`, `zd/gpt-5.6-terra`, `zd/gpt-5.6-luna`
- `zd/gemini-4-argon`, `zd/gemini-3.8-flash`, `zd/gemini-3.5-flash`

## 3. Large Config Telegram Delivery Hygiene
- Exporting the full 9Router catalog (>200 models) produces >100KB JSON, far exceeding Telegram's 4096-character limit.
- **Hygiene rule:** Write generated files to `~/.hermes/cache/<topic>/<filename>.json` (never root `$HOME`).
- Deliver to user using `MEDIA:/absolute/path/to/file` so Telegram sends it as a downloadable native document attachment instead of multi-message text flooding.
