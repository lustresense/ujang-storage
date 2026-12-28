# 9Router Model Catalog Sync, Context Metadata, and Direct Aliases

When upstream proxy routers like 9Router introduce new models or model pools (e.g., `zd/*` Zed AI models, `cc/*` Claude Code models), three distinct layers must be updated in Hermes to achieve full functionality.

---

## 1. Context Length & Capabilities in `custom_providers`

By default, Hermes stubs discovered custom models as empty mappings (`model_id: {}`). When `context_length` is missing:
- `get_custom_provider_context_length()` returns `None`.
- Hermes falls back to a 128K default context window, severely handicapping 1M-context models (such as `cc/claude-sonnet-5-5`, `cc/claude-opus-5-5`).
- Capabilities such as `vision`, `tools`, and `reasoning` remain unflagged.

### Syncing Metadata from `/v1/models`

9Router returns `context_length` and `capabilities` in its `/v1/models` payload:

```python
import os, json, urllib.request
from hermes_cli.config import load_config, save_config

url = "http://100.115.156.202:20128/v1/models"
api_key = os.environ.get("HERMES_CUSTOM_100_115_156_202_20128_API_KEY", "")

req = urllib.request.Request(url, headers={"Authorization": f"Bearer {api_key}"})
with urllib.request.urlopen(req) as resp:
    data = json.loads(resp.read().decode())

models_data = data.get("data", [])
cfg = load_config()

for p in cfg.get("custom_providers", []):
    if "20128" in p.get("base_url", ""):
        models_dict = {}
        for m in models_data:
            mid = m["id"]
            entry = {}
            if m.get("context_length"):
                entry["context_length"] = m["context_length"]
            caps = m.get("capabilities", {})
            if isinstance(caps, dict):
                for k in ("vision", "tools", "reasoning"):
                    if caps.get(k) is not None:
                        entry[k] = bool(caps[k])
            models_dict[mid] = entry
        p["models"] = models_dict
        p["models_discovered"] = True

save_config(cfg)
```

---

## 2. Direct Aliases for Custom Provider Models

Built-in Hermes aliases (`sonnet`, `opus`, `haiku`, `claude`, etc.) resolve only against catalog providers, returning `None` on `custom:<name>` endpoints. To allow instant switching via `/model sonnet`:

Define nested entries under `model_aliases` in `~/.hermes/config.yaml`:

```yaml
model_aliases:
  sonnet:
    api_key: ${HERMES_CUSTOM_100_115_156_202_20128_API_KEY}
    base_url: http://100.115.156.202:20128/v1
    model: cc/claude-sonnet-5-5
    provider: custom:9Router
  opus:
    api_key: ${HERMES_CUSTOM_100_115_156_202_20128_API_KEY}
    base_url: http://100.115.156.202:20128/v1
    model: cc/claude-opus-5-5
    provider: custom:9Router
  haiku:
    api_key: ${HERMES_CUSTOM_100_115_156_202_20128_API_KEY}
    base_url: http://100.115.156.202:20128/v1
    model: cc/claude-haiku-4-5-20251001
    provider: custom:9Router
  fable:
    api_key: ${HERMES_CUSTOM_100_115_156_202_20128_API_KEY}
    base_url: http://100.115.156.202:20128/v1
    model: cc/claude-fable-5-1
    provider: custom:9Router
```

---

## 3. Refreshing `provider_models_cache.json`

The Telegram inline picker reads `provider_models_cache.json` without probing network. After discovering new models:

```python
import json, time

cache_file = "/home/agentops/.hermes/provider_models_cache.json"
with open(cache_file) as f:
    cache = json.load(f)

key = "custom:http://100.115.156.202:20128/v1"
if key in cache:
    cache[key]["models"] = [m["id"] for m in models_data]
    cache[key]["at"] = time.time()
    with open(cache_file, "w") as f:
        json.dump(cache, f, indent=2)
```
