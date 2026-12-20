# Ollama Local Models & Hermes 64K Minimum Context Requirement

## Problem & Error Signature
When configuring a local OpenAI-compatible inference server (such as Ollama) with Hermes Agent, Hermes hard-refuses on startup if the model reports or defaults to a context window under 64,000 tokens:
```text
Failed to initialize agent: Model qwen2.5-coder:14b has a context window of 
32,768 tokens, which is below the minimum 64,000 required by Hermes Agent.  
Choose a model with at least 64K context. If your server reports a window 
smaller than the model's true window, set model.context_length in config.yaml to
the real value (this must be at least 64K).
```

## Root Cause
1. Hermes enforces `MINIMUM_CONTEXT_LENGTH = 64000` because the agent core, system prompt, and extensive tool schemas consume a large fixed prompt prefix per turn.
2. Ollama's default context window is 32,768 (or 8,192 depending on version/quant), even when the underlying model (like Qwen2.5-Coder) natively supports up to 128,000 tokens.

## Three-Step Solution
1. **Ollama Service Environment**:
   In `~/.config/systemd/user/ollama.service` (or host systemd), set:
   ```ini
   Environment="OLLAMA_CONTEXT_LENGTH=65536"
   ```
   Apply and restart:
   ```bash
   systemctl --user daemon-reload && systemctl --user restart ollama.service
   ```
2. **Hermes Configuration (`~/.hermes/config.yaml`)**:
   Explicitly pass `context_length: 65536` in the custom provider and alias:
   ```yaml
   custom_providers:
     - name: Ollama
       base_url: http://127.0.0.1:11434/v1
       api_key: ollama
       model: qwen2.5-coder:14b
       models:
         - qwen2.5-coder:14b
       discover_models: true
       api_mode: chat_completions

   model_aliases:
     qwen:
       model: qwen2.5-coder:14b
       provider: custom:Ollama
       base_url: http://127.0.0.1:11434/v1
       context_length: 65536
   ```
3. **Context Length Cache (`~/.hermes/context_length_cache.yaml`)**:
   Ensure the local cache records:
   ```yaml
   context_lengths:
     qwen2.5-coder:14b@http://127.0.0.1:11434/v1: 65536
   ```
