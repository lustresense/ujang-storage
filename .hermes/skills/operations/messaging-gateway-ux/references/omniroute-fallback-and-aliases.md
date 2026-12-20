# Custom Aggregator Fallback & Direct Aliases

## Background & Problem
When using an OpenAI-compatible aggregator (such as OmniRoute or LiteLLM):
1. Aggregator endpoints often expose hundreds of models and multiple upstream provider accounts (e.g. Codex, Antigravity, ChatGPT Web, DeepSeek).
2. Upstream quotas or rate limits (429) and server busy capacity errors (503) cause requests to fail intermittently.
3. Users do not want to manually switch models every time a rate limit occurs.

## Solution 1: Automated Fallback Chain
Configure `fallback_providers` in `~/.hermes/config.yaml` with an ordered sequence of fallback models sharing the same aggregator endpoint:

```yaml
fallback_providers:
  - provider: custom
    model: agy/claude-sonnet-4-6
    base_url: http://<AGGREGATOR_IP>:<PORT>/v1
    key_env: HERMES_CUSTOM_<KEY_NAME>
  - provider: custom
    model: agy/gemini-3.1-pro-low
    base_url: http://<AGGREGATOR_IP>:<PORT>/v1
    key_env: HERMES_CUSTOM_<KEY_NAME>
  - provider: custom
    model: agy/gemini-3.7-flash-high
    base_url: http://<AGGREGATOR_IP>:<PORT>/v1
    key_env: HERMES_CUSTOM_<KEY_NAME>
  - provider: custom
    model: chatgpt-web/gpt-5.6-sol-high
    base_url: http://<AGGREGATOR_IP>:<PORT>/v1
    key_env: HERMES_CUSTOM_<KEY_NAME>
  - provider: custom
    model: deepseek-web/deepseek-v4-pro
    base_url: http://<AGGREGATOR_IP>:<PORT>/v1
    key_env: HERMES_CUSTOM_<KEY_NAME>
```

### Invariants:
- Hermes compares backend identity on `(provider, model, base_url)`. Distinct models on the same custom base URL are recognized as valid fallback targets and are not skipped.
- When primary model encounters 429 / 503 / connection errors, Hermes cascades down the chain automatically without stopping the turn.

## Solution 2: Direct Model Aliases (`model_aliases`)
Define short aliases in `config.yaml` to allow instantaneous typed model switching (`/model <alias>`) without waiting for Telegram inline picker UI roundtrips:

```yaml
model_aliases:
  sol:
    model: codex/gpt-5.6-sol-high
    provider: custom
  sonnet:
    model: agy/claude-sonnet-4-6
    provider: custom
  gemini:
    model: agy/gemini-3.7-flash-high
    provider: custom
  opus:
    model: agy/claude-opus-4-6-thinking
    provider: custom
  deepseek:
    model: deepseek-web/deepseek-v4-pro
    provider: custom
```
