# Context Window Cache vs. Upstream Limits in Hermes

## Symptoms
When switching to newly released or custom models (e.g. `cx/gpt-6-luna-high` which officially features 1,000,000+ context window), users or client logs may report that the active context length is capped at a much smaller number (e.g. 200k or 272k tokens).

## Architecture & Root Cause

The active context length is governed by three distinct layers:

1. **Hermes Client Context Cache (`~/.hermes/context_length_cache.yaml`)**:
   Hermes caches discovered or probed model context lengths per endpoint:
   ```yaml
   context_lengths:
     cx/gpt-6-luna-high@http://100.115.156.202:20128/v1: 272000
   ```
   If a model was first probed when 9Router or an upstream provider advertised 272k, or if Hermes fell back to a heuristic token window, that number remains permanently cached in `context_length_cache.yaml` until manually updated or invalidated.

2. **9Router Bundled Hardcoded Limits vs. SQLite Metadata**:
   In older 9Router builds (e.g. `<= 0.5.69`), compiled Next.js server chunks (such as `chunks/24.js` and `chunks/8236.js`) hardcode predefined model context windows (e.g. 272k for certain Codex/GPT variants), ignoring custom model settings stored in `~/.9router/db/data.sqlite`.

3. **Client-Side Truncation (Roo / VS Code / Claude Code)**:
   Agentic IDE extensions read the advertised context window from `GET /v1/models` and will self-limit prompt assembly to the advertised size.

## Verification & Remediation Checklist

1. **Inspect Local Hermes Cache**:
   ```bash
   grep -n "gpt-6-luna" ~/.hermes/context_length_cache.yaml ~/.hermes/profiles/*/context_length_cache.yaml
   ```
2. **Inspect Upstream / 9Router Advertised Limits**:
   Query `/v1/models` on the active gateway endpoint and inspect the `context_length` or `contextWindow` field in the model object.
3. **Update 9Router**:
   In 9Router `>= 0.5.80`, custom model metadata and toggle switches for extended context windows (e.g. 1M toggles) are properly respected without requiring manual bundle patching.
4. **Invalidate Stale Hermes Cache**:
   If the upstream model is verified to accept 1M tokens, update or delete the stale entry in `~/.hermes/context_length_cache.yaml` so Hermes can re-probe the updated gateway capabilities.
