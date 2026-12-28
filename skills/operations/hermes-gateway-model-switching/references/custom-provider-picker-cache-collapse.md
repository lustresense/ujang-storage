# Custom Provider Model Picker Cache Collapse

When using custom OpenAI-compatible endpoints (e.g. 9Router, OmniRoute) in Hermes, the Telegram `/model` inline keyboard may display only a fraction of the available models (e.g., 42 models instead of 182+ models).

## Root Cause

1. **Non-blocking Picker Design:** To keep Telegram inline buttons snappy and avoid stalling the asyncio gateway event loop on offline/slow custom endpoints, `list_picker_providers()` runs with `probe_custom_providers=False` and `probe_current_custom_provider=False`.
2. **Cache-Only Lookup:** It delegates to `hermes_cli.models.cached_fetch_api_models(..., cache_only=True)`. This queries `~/.hermes/provider_models_cache.json` keyed by `custom:<base_url>`.
3. **Fingerprint Sensitivity:** The cache entry validates against `_custom_endpoint_fingerprint(api_key, api_mode, extra_headers)`. If:
   - The endpoint has never been probed live (new port/URL, e.g. switching port 20129 to 20128); or
   - `api_mode` differs (e.g. probed without `api_mode` vs config specifying `api_mode: chat_completions`);
   then the cache lookup misses (`return None`).
4. **Fallback to Static Config Subset:** On a cache miss in `cache_only` mode, Hermes falls back to the literal `models:` list configured under `custom_providers` in `config.yaml`. If that list was pinned or generated from a legacy setup, only those hardcoded entries (e.g. 42 models) appear in the picker.

## Diagnosis

Check the live models count vs cache and config:

```python
import json, yaml, os, requests

with open(os.path.expanduser('~/.hermes/config.yaml')) as f:
    cfg = yaml.safe_load(f)

# 1. Check static config models count
cp = cfg.get('custom_providers', [{}])[0]
print("Config static models count:", len(cp.get('models', [])))

# 2. Check provider_models_cache.json
with open(os.path.expanduser('~/.hermes/provider_models_cache.json')) as f:
    cache = json.load(f)
cache_key = f"custom:{cp.get('base_url', '').rstrip('/')}"
entry = cache.get(cache_key)
print("Cache entry present:", entry is not None)
if entry:
    print("Cache models count:", len(entry.get('models', [])))
```

## Resolution (Cache Warmup)

To populate `provider_models_cache.json` with the full live catalog without restarting the gateway or modifying the gateway process:

```python
import os, yaml
from hermes_cli.models import cached_fetch_api_models
from hermes_cli.config import get_compatible_custom_providers

with open(os.path.expanduser('~/.hermes/config.yaml')) as f:
    cfg = yaml.safe_load(f)

custom_provs = get_compatible_custom_providers(cfg)
for grp in custom_provs:
    key = os.environ.get(grp.get('key_env', ''), '')
    models = cached_fetch_api_models(
        key,
        grp['base_url'],
        api_mode=grp.get('api_mode'),
        headers=grp.get('extra_headers') or None,
        force_refresh=True,
    )
    print(f"Updated {grp.get('name')} cache with {len(models) if models else 0} models.")
```

Once executed, future invocations of `/model` in Telegram immediately display the full live catalog (180+ models) from disk cache without network latency.
