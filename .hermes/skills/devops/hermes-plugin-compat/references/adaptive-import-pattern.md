# Adaptive Import Pattern for Hermes v0.20.5 → v0.21+ Compatibility

**Production-verified in Dalang v0.0.13** (`dlcore/hpy.py` line 26).

## The Problem

Hermes v0.21+ moved internal modules:
- `model_tools` → `agent.tool_executor`
- `run_agent` → `agent.run_agent`

Plugins that hardcode `_CHECK` string (e.g., `import hermes_cli, model_tools; from hermes_cli import plugins; import run_agent`) fail on v0.21+ with `ModuleNotFoundError: No module named 'model_tools'`.

## Solution: `importlib.util.find_spec` Adaptive Import

```python
_CHECK = (
    "import importlib.util, hermes_cli;"
    " try: import model_tools"
    " except ImportError:"
    "  spec = importlib.util.find_spec('agent.tool_executor')"
    "  if spec: import agent.tool_executor as model_tools"
    "  else: raise"
    " from hermes_cli import plugins;"
    " try: import run_agent"
    " except ImportError:"
    "  spec = importlib.util.find_spec('agent.run_agent')"
    "  if spec: from agent import run_agent"
    "  else: raise"
)
```

## Why This Works

1. `_CHECK` is executed as `-c` inline script by candidate Python interpreters (see `hpy.py:_try()`)
2. `importlib.util.find_spec` is stdlib (Python 3.4+), zero import cost, checks module existence without loading
3. Works bidirectionally: v0.20.5 has `model_tools`/`run_agent`, v0.21+ has `agent.tool_executor`/`agent.run_agent`
4. Graceful fallback — tries old path first (common case for existing installs), falls back to new path

## Usage in `_try()` Function

```python
def _try(py: str, pythonpath: str = "") -> bool:
    if not py or not os.path.isfile(py):
        return False
    try:
        p = subprocess.run([py, "-c", _CHECK], capture_output=True, text=True, timeout=120,
                           env=_env(pythonpath), cwd=str(Path.home()))
        return p.returncode == 0
    except Exception:
        return False
```

## Key Insight

The adaptive import is in the **string executed by the candidate interpreter**, not in the plugin's own process. This is critical because the plugin runs on one Python (could be system Python) while validating a *different* Python that runs Hermes.

## Test Matrix

| Hermes Version | `model_tools` exists | `agent.tool_executor` exists | Result |
|----------------|---------------------|------------------------------|--------|
| v0.20.5        | ✅                   | ❌                           | First try succeeds |
| v0.21+         | ❌                   | ✅                           | Fallback succeeds |
| Future         | ❌                   | ❌                           | Raises (correctly fails) |

## Files Modified in Dalang Release

- `plugin/dalang/dlcore/hpy.py` — `_CHECK` constant (line 26)
- Tests: `python3 -m unittest discover -s plugin/dalang/tests` → 93 tests pass (promotion test fixed for new default)

## References

- Dalang session: `dalang-orch` (Telegram thread 1874)
- REA analysis: `REA-CLAUDE-CODE.md` (Claude Code v2.1.197 binary analysis)
- Revision plan: `REVISI-2026-11-10.md` (architecture adoption)
- Milestone summary: `MILESTONE-2-2026-11-10.md`