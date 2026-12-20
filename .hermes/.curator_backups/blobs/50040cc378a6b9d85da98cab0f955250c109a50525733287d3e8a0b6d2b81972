# 9Router Context Window Hardcoding and Upstream Pricing Surfacing

## Problem
In 9Router (Next.js-based local AI gateway), model context windows for certain models (such as `cx/gpt-5.6-sol`, `cx/gpt-5.6-terra`, `cx/gpt-5.6-luna`) may appear clamped in `/v1/models` and in the dashboard (e.g. showing 272,000 or 372,000 tokens instead of the native 1,050,000 / 1.05M tokens).

## Root Cause
1. **Pricing Cap vs Native Window**: OpenAI documentation specifies that GPT-5.6 family models have a native 1.05M context window, but requests exceeding 272,000 tokens incur a 2x long-context surcharge. Upstream tools and 9Router bundle developers often adopt the lower tier threshold (272k / 372k) as the default model capability/context window ceiling.
2. **Hardcoded Bundles in Next.js Server**: 9Router ships compiled chunks in `.next-cli-build/server/chunks/` (specifically `24.js` and `8236.js`) where `contextWindow: 272e3`, `372e3`, or `contextLength: 272e3` are directly hardcoded in the built-in model tables for `codex` / `cx`.
3. **Database Precedence**: Injecting records into `customModels` in `data.sqlite` does not override built-in model definitions if the application logic gives compiled bundle definitions precedence for existing model IDs.

## Remediation Workflow
1. Inspect the compiled chunks:
   ```bash
   grep -rn '272e3' /path/to/9router/app/.next-cli-build/server/chunks/
   ```
2. Patch hardcoded context window values in `24.js` and `8236.js` to `1050e3` (or `1050000`) for the target model family.
3. Restart the 9Router server process (e.g. systemd user service or node runner) to reload the updated chunks into memory.
4. Verify by querying `/v1/models` with authorization header and verifying that `context_length` and `capabilities.contextWindow` return `1050000`.
