# Local Agent Model Selection & Gateway STT Architecture

## 1. Local Model Selection for Hermes Agentic Workflows (<= 14GB VRAM)

When selecting local open-weight models for autonomous agents requiring multi-step tool execution (terminal, file edits, git workflows), reasoning-focused models and instruction-following models exhibit vastly different reliability profiles.

### Pitfalls of Pure Reasoning Models (e.g. DeepSeek-R1 Distill) for Agent Driving
1. **Mental Simulation (Tool Call Omission)**:
   Reinforcement-learning tuned reasoning models frequently simulate execution within `<thought>` blocks (e.g., imagining file contents or assuming test results) instead of emitting valid JSON function calls to the runtime.
2. **Tag Leaks & Parser Invalidation**:
   `<thought>` tokens or markdown narrative frequently wrap or leak into raw tool argument payloads, breaking strict JSON parsers and inducing agent retry loops.
3. **Best Use Case**: Pure algorithmic reasoning, architectural design, and chat-only consultations (Tier 0). Do not use as the primary operational driver for Hermes tool loops.

### The Agentic Winner: Qwen2.5-Coder-14B-Instruct
- **Berkeley Function-Calling Leaderboard (BFCL)**: Native AST-matched tool calling with >94% JSON schema adherence.
- **HumanEval**: 88.4% Pass@1.
- **System Tool Understanding**: Pretrained on massive Linux, bash, and JSON corpora, preventing hallucinations on flags and filesystem paths.
- **Language Versatility**: Retains Qwen2.5 base conversational fluency, including natural colloquial Indonesian.

### VRAM & Context Sizing (RTX A5000 / 14GB VRAM Target)
Agent loops require long context windows (system prompts, tool definitions, and turn histories):
- **Model Weights (Q6_K GGUF)**: ~11.4 GB
- **KV Cache (16,384 tokens)**: ~1.8 GB
- **Runtime & CUDA Overhead**: ~0.4 GB
- **Total Peak VRAM**: **~13.6 GB** (Safely within 14 GB constraint, leaving headroom on a 24GB GPU).

---

## 2. Inbound Voice Notes (STT) & Token Accounting

### Architectural Flow in Gateway
When a user sends an audio voice note (`.ogg` / `.oga`) to Hermes via Telegram:
1. The Telegram adapter downloads and caches the audio file locally.
2. The runtime invokes the configured STT engine (`tools/transcription_tools.py`) before the agent loop begins.
3. The server runs **`faster-whisper`** locally (`stt.provider: local`, default model: `base` ~140 MB) or routes to a configured cloud STT (e.g. Groq Whisper / OpenAI).
4. Audio is transcribed to plain text.
5. The raw audio is **NOT** sent to the LLM. Only the resulting transcript string is injected into the user turn.

### Token Consumption Truth
- **Audio Token Consumption**: **0 tokens**.
- **LLM Cost**: Exactly equal to typing the transcript manually (~1.3 tokens per word). A 30-second voice note typically consumes only 15–25 input tokens.
