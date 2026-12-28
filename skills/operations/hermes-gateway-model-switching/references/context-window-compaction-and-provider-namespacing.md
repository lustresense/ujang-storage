# Context Window, Compaction Freezes, and Custom Provider Namespacing

## 1. Provider Display Name Namespacing
In `hermes_cli/model_switch.py`:
- When an alias or target provider is set to bare `custom` (`provider: custom`), Hermes displays:
  `Provider: Custom endpoint`
- To display a recognizable name (e.g. `Provider: 9Router` or `Provider: Ollama`), the alias must namespace the provider:
  ```yaml
  model_aliases:
    terra:
      model: cx/gpt-5.6-terra
      provider: custom:9Router
      base_url: http://100.115.156.202:20128/v1
    qwen:
      model: qwen2.5-coder:14b
      provider: custom:Ollama
      base_url: http://127.0.0.1:11434/v1
      context_length: 65536
  ```
  The namespace after `custom:` must match an entry's `name` in `custom_providers`.

## 2. Context Window Mismatch & Emergency Compaction Freezes
In long-lived sessions with large message histories (>20k-40k tokens):
- Switching from high-context cloud models (e.g. Terra 272k, Luna Max 400k, Gemini Flash 1M) to small local context models (e.g. Ollama 32k or 64k) triggers Hermes's compaction threshold immediately:
  `threshold_tokens = context_length * 0.75`
  For a 32,768 window, threshold is only 24,576 tokens.
- When an over-threshold session loads the smaller model, Hermes halts normal turn processing to run emergency context compression (`ContextCompressor`).
- Local models on consumer GPUs may struggle or timeout on massive prompt summarization, freezing the turn.
- While the agent loop is frozen compressing context, incoming user messages (e.g. Telegram chat replies) are held in the gateway's debounce buffer.
- When compression finishes, all buffered messages are ingested at once, presenting as merged/rapid turns ("pesan beruntun").
- Returning to a high-context model (Terra/Flash) immediately restores responsiveness because current session tokens remain well below the 75% compaction threshold.
