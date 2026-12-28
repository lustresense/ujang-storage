# Local GPU Worker Inference & 24GB VRAM Sizing Guide

This reference provides model sizing, VRAM budgets, and gateway integration patterns for running local coding/logic inference on 24GB GPUs (e.g., NVIDIA RTX A5000) alongside existing server workloads.

---

## 1. 24GB VRAM Tier Matrix (Coding & Logic Focus)

When dedicating a single 24GB GPU to local worker inference (e.g., code generation, debugging, refactoring), select model weights and quantization based on required context length:

| Model | Quantization | Model Weight VRAM | Context Headroom (KV Cache) | Best Use Case |
|---|---|---|---|---|
| **Qwen2.5-Coder-32B-Instruct** | `Q4_K_M` (~20 GB) | ~19.8 GB | ~3–4 GB (4K–8K context) | Top-tier code accuracy, complex logic, deep refactoring. |
| **Mistral-Small-24B-Instruct-2501** | `Q4_K_M` / `Q5_K_M` | ~14.3–16.8 GB | ~7–9 GB (up to 32K context) | Agentic reasoning, tool calling, precise script execution. |
| **Qwen2.5-Coder-14B-Instruct** | `Q8_0` (~15 GB) or `Q6_K` (~12 GB) | ~12.0–15.0 GB | ~9–12 GB (32K–64K context) | **Optimal Sweet Spot**: high generation speed, long file context, low VRAM footprint. |
| **DeepSeek-Coder-V2-Lite-Instruct** | `Q8_0` (~17 GB) or `Q5_K_M` (~11 GB) | ~11.0–17.0 GB | ~7–12 GB (32K context) | MoE architecture (16B total, 2.4B active); low compute overhead, fast dependency tracking. |
| **Qwen2.5-Coder-7B-Instruct** | `FP16` (~15 GB) or `Q8_0` (~8 GB) | ~8.0–15.0 GB | 9–16 GB (can co-exist with other models) | Rapid linting, unit inspection, scratchpad verification (>80 tok/s). |

---

## 2. Co-existence with Server Workloads

On multi-GPU nodes (e.g. 2x RTX A5000):
- **Isolate GPU Devices:** Restrict local LLM engines (`CUDA_VISIBLE_DEVICES=0` or `1`) so remaining GPUs handle vision/multimodal pipelines (e.g., MobileNet, InsightFace, Kaplay dev servers) without VRAM contention.
- **KV Cache Allocation:** Set bounded context windows (e.g., `n_ctx: 16384`) in `llama-server` or `OLLAMA_NUM_PARALLEL` to avoid out-of-memory (OOM) aborts during concurrent prompt processing.

---

## 3. Gateway Integration (9Router Custom Node & Fallback)

To expose local GPU inference to worker processes:

1. **Serve Local OpenAI-Compatible API:**
   - **Ollama:** `OLLAMA_HOST=127.0.0.1:11434 ollama serve`
   - **llama-server:** `llama-server -m <path-to-gguf> --port 11434 --ctx-size 16384 -ngl 99`
2. **Register in 9Router:**
   - Add Custom Provider pointing to `http://127.0.0.1:11434/v1`.
   - Expose model alias: e.g., `local/qwen2.5-coder-32b`.
3. **Configure Cascade Combo:**
   - In 9Router dashboard (`/dashboard/combos`), create a `worker-logic` combo with `fallback` strategy:
     ```json
     ["local/qwen2.5-coder-32b", "cx/gpt-5.6-luna", "ag/claude-sonnet"]
     ```
   - Normal operation uses 100% free, unlimited local tokens.
   - On local GPU busy/timeout/failure, requests cascade seamlessly to cloud pools.
