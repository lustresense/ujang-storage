# Local Ollama GPU Inference on RTX A5000 for Hermes

## Overview
For local, zero-token-cost autonomous agent loops (e.g. AI research, batch coding, automated refactoring), local models run on the host's NVIDIA RTX A5000 (24 GB VRAM) under an explicit target budget (<14 GB VRAM).

## Architecture & Service Setup
- **Binary:** Ollama standalone installed in userland (`~/.local/bin/ollama`) with bundled CUDA 13.2 runtime libraries in `~/.local/lib/ollama/cuda_v12`.
- **Systemd User Service:** `~/.config/systemd/user/ollama.service`
  - `Environment="OLLAMA_HOST=127.0.0.1:11434"`
  - `Environment="OLLAMA_MODELS=/home/agentops/.ollama/models"`
  - `Environment="LD_LIBRARY_PATH=/home/agentops/.local/lib/ollama:/home/agentops/.local/lib/ollama/cuda_v12"`
  - Runs in background and restarts automatically on host reboot.
- **Port:** Exposes OpenAI-compatible endpoints at `http://127.0.0.1:11434/v1`.

## Model Selection for Agent vs. Pure Reasoning
1. **Agent Driver (Hermes Primary): `Qwen2.5-Coder-14B-Instruct` (Q4_K_M or Q6_K)**
   - VRAM usage: ~10.5 GB (Q4_K_M) to ~13.2 GB (Q6_K) including 16k context KV cache.
   - Strictly conforms to OpenAI-style JSON tool calling / function calling.
   - Does not leak thinking tokens into tool execution blocks.
2. **DeepSeek-R1 Limitation in Hermes Tool Loops:**
   - DeepSeek-R1 (and distill variants) are trained purely for chain-of-thought (`<think>...</think>`), not native function calling.
   - In Hermes `agent/conversation_loop.py`, `<think>` and raw `<tool_call>` XML tags are stripped by regex (`_strip_think_blocks`).
   - If R1 outputs only reasoning without structured JSON `assistant_message.tool_calls`, Hermes interprets the response as empty, triggering the 3-strike nudge loop and session halt.
   - **Recommended Pattern:** Use `Qwen2.5-Coder-14B` as the tool-calling executor (Hermes driver), and optionally delegate pure logic/planning subtasks to R1 without tool definitions.

## Hermes Integration
Add to `~/.hermes/config.yaml`:
```yaml
custom_providers:
  - name: Ollama
    base_url: http://127.0.0.1:11434/v1
    api_key: ollama
    model: qwen2.5-coder:14b
    models:
      - qwen2.5-coder:14b
    api_mode: chat_completions

model_aliases:
  qwen:
    model: qwen2.5-coder:14b
    provider: custom
```
