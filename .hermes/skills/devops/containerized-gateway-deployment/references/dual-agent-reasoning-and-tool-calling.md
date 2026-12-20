# Local Agent Loops: DeepSeek-R1 Reasoning vs. Tool-Calling Execution

## Problem: R1 in Autonomous Agent Loops
When developers deploy autonomous multi-step loops (e.g., automated AI research, repo refactoring, SWE-bench agent loops), they often attempt to use DeepSeek-R1 or its distillations (`DeepSeek-R1-Distill-Qwen-14B/32B`) because of their superior Chain-of-Thought (CoT) reasoning.

However, using DeepSeek-R1 directly as the primary tool-calling driver consistently fails:
1. **Lack of Native Function Calling Training**: R1 was trained via reinforcement learning for pure CoT reasoning, not for OpenAI/Hermes tool-calling schemas.
2. **Mental Simulation of Tool Execution**: R1 frequently describes in prose what a tool would return (e.g., *"I will read file X and assume it contains Y"*), bypassing real system execution.
3. **`<think>` Tag Leaks**: CoT tokens wrap or corrupt JSON payloads, causing agent tool parsers to throw syntax errors or enter retry loops.

## Community-Proven Solution: The Dual-Agent Pattern

In open-source agent frameworks (e.g. AgenticSeek, BoundaryML/BAML, r/LocalLLaMA), the standard solution is separating planning/reasoning from tool execution:

- **Planner / Reasoner**: DeepSeek-R1 (Q4_K_M or Q5_K_M). Given high-level tasks without tool schemas, it outputs architectural plans, code diffs, or analytical deductions.
- **Worker / Tool Executor**: An Instruct model fine-tuned for native tool use, such as `Qwen2.5-Coder-7B/14B-Instruct` (Q6_K). It takes the plan and invokes `read_file`, `patch`, `terminal`, etc.

## Hardware & VRAM Allocation (Single 24GB GPU e.g. RTX A5000)

Running both models locally on a single 24GB GPU achieves a zero-cost autonomous loop:
- `DeepSeek-R1-Distill-14B` (Q4_K_M): ~9.0 GB VRAM.
- `Qwen2.5-Coder-7B` (Q6_K): ~6.0 GB VRAM.
- Combined weights: ~15.0 GB VRAM.
- Remaining ~9.0 GB VRAM accommodates KV cache for long context (16k–32k tokens) across both models concurrently.

## Serving Flags for Tool Calling (vLLM)
```bash
vllm serve Qwen/Qwen2.5-Coder-14B-Instruct \
  --enable-auto-tool-choice \
  --tool-call-parser hermes \
  --gpu-memory-utilization 0.55 \
  --max-model-len 16384
```
`--tool-call-parser hermes` enforces AST-level parameter validation aligned with Berkeley Function-Calling Leaderboard (BFCL) standards.
