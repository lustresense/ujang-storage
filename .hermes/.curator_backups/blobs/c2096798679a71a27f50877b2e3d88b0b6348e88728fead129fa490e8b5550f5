# Local GPU Inference with Ollama & Model Selection for Autonomous Agents

## Context & Architecture
When setting up local model inference on a shared GPU workstation (e.g., NVIDIA RTX A5000 24GB VRAM) for autonomous agent loops (such as Hermes or AI research pipelines) with zero API costs:

### 1. Userland Ollama Installation without Sudo
On servers where the agent account lacks passwordless sudo:
1. Extract `ollama-linux-amd64.tar.zst` directly to `~/.local/bin/ollama` and `~/.local/lib/ollama/`.
2. Configure a systemd user unit at `~/.config/systemd/user/ollama.service`:
   ```ini
   [Unit]
   Description=Ollama Service (User)
   After=network.target

   [Service]
   Type=simple
   ExecStart=%h/.local/bin/ollama serve
   Environment="OLLAMA_HOST=127.0.0.1:11434"
   Environment="OLLAMA_MODELS=%h/.ollama/models"
   Environment="PATH=%h/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
   Environment="LD_LIBRARY_PATH=%h/.local/lib/ollama:%h/.local/lib/ollama/cuda_v12"
   Restart=always
   RestartSec=3

   [Install]
   WantedBy=default.target
   ```
3. Enable and start: `systemctl --user daemon-reload && systemctl --user enable --now ollama.service`.

### 2. Disk Management Before Pulling Models
Model weights (e.g. 14B Q4/Q6) require 9–12 GB of free disk space.
If root partition `/` is constrained by Docker artifacts:
- Check disk: `df -h /` and `docker system df`.
- Safely reclaim space: `docker builder prune -f` reclaims build caches (often 10–15 GB) without touching running containers or downloaded base images.

### 3. Model Selection: Qwen2.5-Coder-14B vs. DeepSeek-R1 for Agents

#### Why DeepSeek-R1 Fails as an Autonomous Agent Driver:
- **No Native Function-Calling Training**: R1 was trained strictly for conversational reasoning via RL, not for AST structured tool calling.
- **Mental Simulation**: R1 often hallucinates executing tools in reasoning text (`"I will now run python script..."`) without actually emitting the required OpenAI JSON tool call.
- **Tag Collision & Empty Response Loops**: Hermes strips `<think>` blocks before processing. If R1 outputs its reasoning entirely inside `<think>` and fails to generate structured `tool_calls`, Hermes receives an empty response, triggers `_post_tool_empty_retried` nudge loops, and eventually halts.

#### Why Qwen2.5-Coder-14B-Instruct Wins:
- Trained on 5.5T tokens including code, math, Linux bash commands, and strict OpenAI JSON function calling schemas.
- Consistently outputs valid `tool_calls` without leaking thoughts into argument blocks.
- **VRAM Footprint**: At Q4_K_M (9.0 GB weights) + 32,768 context KV cache, it consumes **~14.8 GB VRAM**, fitting comfortably under a 15 GB ceiling on a 24 GB card.

### 4. Integration with Hermes
Ollama provides standard OpenAI-compatible endpoints at `http://127.0.0.1:11434/v1`.
In `~/.hermes/config.yaml`:
```yaml
custom_providers:
  - name: Ollama
    base_url: http://127.0.0.1:11434/v1
    model: qwen2.5-coder:14b
    models:
      - qwen2.5-coder:14b
    discover_models: true
    api_mode: chat_completions

model_aliases:
  qwen:
    model: qwen2.5-coder:14b
    provider: custom
```
