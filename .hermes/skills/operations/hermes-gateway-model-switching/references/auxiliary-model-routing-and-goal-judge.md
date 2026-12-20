# Auxiliary Model Routing & Goal Judge Configuration on Custom Gateways

## The Goal Judge Auto-Pause Issue
When using `/goal` in Hermes, progress evaluation is handled by an auxiliary LLM judge (`task="goal_judge"` in `hermes_cli/goals.py`).

By default, Hermes resolves `auxiliary.goal_judge` to:
```yaml
auxiliary:
  goal_judge:
    provider: deepseek
    model: deepseek-v4-flash
```

In private, isolated, or custom gateway environments (such as 9Router) where no public DeepSeek API key is present:
1. Every judge check fails with transport errors (`HTTP 401: Unauthorized` or network unreachable).
2. After `DEFAULT_MAX_CONSECUTIVE_TRANSPORT_FAILURES` (7 consecutive turns), Hermes automatically pauses the goal:
   ```text
   ⏸ Goal paused — judge API returned errors (7 turns). Check the goal_judge provider/key in ~/.hermes/config.yaml:
     auxiliary:
       goal_judge:
         provider: deepseek
         model: deepseek-v4-flash
   Then /goal resume to continue.
   ```

## The Solution
Explicitly wire `auxiliary.goal_judge` in `~/.hermes/config.yaml` to the custom router using a fast, always-available model (e.g. Gemini 3.8 Flash High):

```yaml
auxiliary:
  goal_judge:
    provider: custom
    model: ag/gemini-3.8-flash-high
    base_url: http://100.115.156.202:20128/v1
    key_env: HERMES_CUSTOM_100_115_156_202_20128_API_KEY
```

Once configured, resume the goal with `/goal resume`.
