# Continue IDE, Anthropic Protocol, and 9Router Gateway Quirks

## 1. Continue IDE (VS Code) Configuration with 9Router

### Auto-Detection of Models (Recommended)
Instead of defining all models manually, Continue supports `"model": "AUTODETECT"`. When configured with provider `openai` pointing to a 9Router endpoint (`/v1`), Continue queries `GET /v1/models` and automatically exposes all upstream models in the picker:

```json
{
  "models": [
    {
      "title": "9Router Auto Models",
      "provider": "openai",
      "model": "AUTODETECT",
      "apiBase": "https://<subdomain>.<domain>/v1",
      "apiKey": "sk-..."
    }
  ],
  "tabAutocompleteModel": {
    "title": "Gemini 3.8 Flash (Autocomplete)",
    "provider": "openai",
    "model": "ag/gemini-3.8-flash",
    "apiBase": "https://<subdomain>.<domain>/v1",
    "apiKey": "sk-..."
  },
  "allowAnonymousTelemetry": false
}
```

### YAML Anchor Pattern (for `config.yaml`)
In Continue v1+ `config.yaml`, common connection parameters can be declared once using YAML anchors:

```yaml
name: 9Router Config
version: 0.0.1
schema: v1

model_defaults: &defaults
  provider: openai
  apiBase: https://<subdomain>.<domain>/v1
  apiKey: sk-...

models:
  - name: GPT-6 Luna
    model: cx/gpt-6-luna
    <<: *defaults
  - name: Gemini 3.8 Flash
    model: ag/gemini-3.8-flash-high
    <<: *defaults
```

---

## 2. Anthropic Protocol & SDK Compatibility in 9Router

- 9Router exposes an Anthropic-compatible Messages endpoint at `POST /v1/messages`.
- Authentication uses the exact same gateway API key generated in 9Router dashboard (`sk-...`). It accepts both `Authorization: Bearer <key>` and `x-api-key: <key>`.
- Client SDKs (such as `@anthropic-ai/sdk` or Python `anthropic`) do NOT require an official `sk-ant-...` key format; the 9Router key works directly.
- Provider prefixing (`cx/...` for Codex, `ag/...` for Antigravity) remains active in the `model` parameter even when calling `/v1/messages`.

---

## 3. Caveman / Token-Saver Passthrough Bypass on Custom Provider Nodes

### Problem
When routing through custom OpenAI-compatible provider nodes (e.g. `xkiro/qwen/*` or local proxies), 9Router does not log or execute `⚙ CAVEMAN:ultra` / token-saver compression, resulting in verbose, formal responses and higher token usage.

### Root Cause
9Router's token-saver / caveman prompt injector operates inside request translation middleware (e.g., OpenAI → Responses or Antigravity format conversions). For direct passthrough nodes (`openai → openai`), the request payload is forwarded without transform, bypassing gateway-level style injection.

### Mitigation
- Do not rely solely on gateway-level `CAVEMAN` injection when using custom third-party OpenAI-compatible nodes.
- Enforce concise, telegraphic style constraints directly in the client system prompt / `SOUL.md`.
