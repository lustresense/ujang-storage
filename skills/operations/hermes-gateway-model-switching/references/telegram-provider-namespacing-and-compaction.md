# Telegram Provider Namespacing and Context Compaction Lessons

## 1. Provider Display Name Namespacing
- In `config.yaml`, bare `provider: custom` causes Hermes gateway to render the fallback label `Provider: Custom endpoint`.
- To render the actual provider name (e.g. `9Router`), specify namespaced strings:
  - `custom_providers`: `name: 9Router`
  - `model_aliases`: `provider: custom:9Router`
  - `model.provider`: `custom:9Router`

## 2. Mid-Session Model Switch & Context Compaction Stall
- Switching from a high-context model (e.g. 272K–1M) to a small-context model (e.g. 32K/64K) in an active session with >20K tokens immediately trips the compaction threshold (`threshold_tokens = context_length * 0.75`).
- During compaction, the agent loop blocks. Incoming Telegram messages are buffered and flushed simultaneously when compaction finishes, creating a false appearance of a message burst.
