# Codex Account Limit Exhaustion & Multi-Provider Fallback Cascade

## Problem Statement

When using a local proxy gateway like 9Router that multiplexes multiple upstream accounts (e.g. personal ChatGPT Codex subscription under `cx/*` and Antigravity under `ag/*`), an upstream account can exhaust its usage limits (`429: The usage limit has been reached` or `503: Failed to convert streaming response to JSON`).

When this happens:
1. All models under that namespace (e.g., `cx/gpt-5.6-luna`, `cx/gpt-5.6-terra`, `cx/gpt-5.5`) fail in lockstep.
2. If `orchestrator_model` and `orchestrator_fallback_model` both reside in the `cx/*` namespace, the fallback will also fail immediately, causing loops, hangs, or 503 cascades.
3. If Hermes' `delegation.model` is pinned to a failing model (e.g., `cx/gpt-5.6-luna`), all delegated subagents crash immediately upon dispatch.

## Diagnostic Probe

Do not guess which model is alive. Test candidates directly via loopback HTTP curl with minimal token consumption:

```python
import urllib.request, json, os

key = os.environ.get("NINE_ROUTER_API_KEY")
test_models = ["cx/gpt-5.6-luna", "ag/claude-sonnet-4-6", "ag/gemini-3.8-flash-high"]

for model in test_models:
    req = urllib.request.Request(
        "http://127.0.0.1:20128/v1/chat/completions",
        data=json.dumps({"model": model, "messages": [{"role": "user", "content": "ping"}], "max_tokens": 5, "stream": False}).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"[{model}] OK: {data['choices'][0]['message']['content'].strip()!r}")
    except urllib.error.HTTPError as e:
        print(f"[{model}] HTTP {e.code}: {e.read().decode('utf-8')[:100]}")
```

## Remediation Workflow

1. **Verify Live Provider Health**: Identify which provider family is responsive (e.g. `ag/gemini-3.8-flash-high`, `ag/gemini-3.7-flash-high`).
2. **Reconfigure Hermes CLI / Gateway**:
   ```bash
   hermes config set model.default ag/gemini-3.8-flash-high
   hermes config set delegation.model ag/gemini-3.8-flash-high
   # For secondary profiles (e.g., paorchestrator):
   hermes config set --profile paorchestrator model.default ag/gemini-3.8-flash-high
   hermes config set --profile paorchestrator delegation.model ag/gemini-3.8-flash-high
   ```
3. **Cross-Provider Decoupling in Subsystems**:
   Ensure background job controllers (e.g., `research-controller/config/config.json`) do not configure primary and fallback models from the same vulnerable account:
   ```json
   {
     "orchestrator_model": "ag/gemini-3.8-flash-high",
     "orchestrator_fallback_model": "ag/gemini-3.7-flash-high",
     "worker_model": "ag/gemini-3.8-flash-high"
   }
   ```
4. **Preserve User Platform Settings**:
   Do not modify platform communication settings or channel configurations while switching model keys.
