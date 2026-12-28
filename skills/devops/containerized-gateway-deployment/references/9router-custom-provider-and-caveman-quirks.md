# 9Router Custom Provider Passthrough, Token-Saver Quirks, & Fallback Drift

## 1. Custom Provider Passthrough & Caveman Filter Bypass
- **Behavior**: 9Router features an internal Token Saver / Caveman Mode (`⚙ CAVEMAN:ultra`) that injects terse telegraphic style instructions. However, this transformation primarily triggers during inter-protocol transforms (e.g. OpenAI to Responses or Antigravity).
- **The Quirk**: For custom OpenAI-compatible providers (such as xKiro nodes or generic proxy endpoints), 9Router handles requests as raw `openai -> openai` passthroughs. In this mode, the Caveman filter is skipped.
- **Consequence**: Models with default formal/verbose behavior (e.g. Qwen, deep reasoning models) emit lengthy, conversational output and over-analyze standard operations.
- **Rule**: Never rely solely on gateway-level Caveman injection for custom providers. The client agent (`SOUL.md` / system prompt) must enforce terse and telegraphic rules natively so behavior remains locked regardless of provider routing.

## 2. Quota Exhaustion & Silent Fallback Drift
- **Behavior**: Free or rate-limited custom provider accounts (e.g. xKiro free quota) trigger HTTP 429 errors upon reaching daily limits.
- **The Quirk**: 9Router auto-falls back to the next available provider in the chain (e.g. `ag/gemini-3.8-flash-high`).
- **Consequence**: In deep context sessions (>100k tokens), fallback models like Flash can suffer instruction drift, mimicking the verbosity of previous turns.
- **Rule**: Monitor gateway journal logs (`journalctl --user -u 9router`) to identify when 429 fallbacks occur, and re-anchor style constraints explicitly after failovers.
