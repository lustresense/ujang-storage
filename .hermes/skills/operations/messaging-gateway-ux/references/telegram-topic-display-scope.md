# Telegram Topic Display Scope Limitation

## Architecture Finding

In Hermes messaging gateway (`gateway/display_config.py` and `gateway/run.py`), display settings are strictly resolved per-platform, not per-topic or per-session:

```python
resolve_display_setting(user_config, platform_key, setting)
```

The resolver accepts `platform_key` (`"telegram"`), reading:
1. `display.platforms.<platform>.<key>`
2. `display.<key>`
3. Platform built-in defaults (`_PLATFORM_DEFAULTS`)
4. Global built-in defaults (`_GLOBAL_DEFAULTS`)

## Operational Consequence

1. Setting quiet mode or changing progress settings (`tool_progress: off`, `interim_assistant_messages: false`, `notifications: important`) in `~/.hermes/config.yaml` applies **globally** across all Telegram chats, topics, and channels.
2. An attempt to silence background orchestration in one topic (e.g. Projects) will inadvertently silence live tool progress and interim assistant updates in user-facing interactive topics (e.g. Daily Assistant).
3. To achieve true per-topic display divergence without modifying gateway source code, separate the workflows across Hermes profiles using **Profile Routing** (`gateway.profile_routes`).
