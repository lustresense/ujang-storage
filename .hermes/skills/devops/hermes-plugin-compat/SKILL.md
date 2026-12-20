---
name: hermes-plugin-compat
description: "Maintain Hermes plugin compat across v0.20.5→v0.21+ changes."
version: 0.1.0
author: Ujang
license: Apache-2.0
metadata:
  hermes:
    tags: [plugin, compatibility, hermes, dalang, breaking-changes, rea]
---

# Hermes Plugin Compatibility

**Trigger**: When developing, testing, or releasing a Hermes plugin that must work across Hermes versions (especially v0.20.5 → v0.21+ breaking changes), or when evaluating external CLI tools via REA (Remote Exploration/Analysis).

---

## 1. Known Breaking Changes (Hermes v0.21+)

| Old Import Path | New Import Path | Affected Plugin Code |
|-----------------|-----------------|----------------------|
| `model_tools` | `agent.tool_executor` | Any plugin importing `model_tools` directly |
| `run_agent` | `agent.run_agent` | Any plugin importing `run_agent` directly |

**Root cause in Dalang**: `dlcore/hpy.py:26` hardcodes `_CHECK = "import hermes_cli, model_tools; from hermes_cli import plugins; import run_agent"`

---

## 2. Graceful Import Fallback Pattern

```python
def _check_imports() -> bool:
    """Test if Hermes imports work. Returns True if compatible."""
    try:
        import agent.tool_executor
        import agent.run_agent
        return True
    except ImportError:
        pass
    try:
        import model_tools
        import run_agent
        return True
    except ImportError:
        return False
```

**Apply to**: Any plugin that uses `_CHECK` string or dynamic import validation against Hermes internals.

---

## 3. Plugin Architecture Checklist (Dalang v0.0.13 Reference)

| Layer | Module | Purpose |
|-------|--------|---------|
| **Entry** | `__init__.py` | `register(ctx)` — hooks into Hermes lifecycle |
| **Hooks** | `engine.py` | 13 hooks: pre/post tool, subagent start/stop, pre_llm, pre_verify, wake, restart reconcile |
| **Commands** | `commands.py` | CLI `dalang` + slash `/dalang` (mandat, task, lease, hold, incidents, policy) |
| **Storage** | `store.py` | SQLite `dalang.db` — leases, tasks, children, incidents, steers, roots, events |
| **Rules** | `rules.py` | Policy evaluation: scope_write, loop_block, error_streak, hold_dispatch, lease_deps, lead_takeover, protected_write, risky_cmd, push_block, hard_limits, unleased_dispatch |
| **Policy** | `policy.py` | Config: mode per rule (enforce/observe/off), thresholds, wake config |
| **Compat** | `hpy.py` | Hermes interpreter detection — **MUST patch for v0.21+** |
| **Runner** | `runner.py` | Subprocess execution helpers |

---

## 4. REA Methodology (Remote Exploration/Analysis)

**User correction**: "REA YA BUKAN RIE" — REA = Remote Exploration/Analysis, not RIE.

### REA Steps for CLI Tool Evaluation

1. **Binary Extraction** — Download native binary without full install (npm pack + tarball extract)
2. **Version & Help** — Run `--version`, `--help`, subcommand `--help` to map surface area
3. **Auth/Config Check** — Identify auth requirements, config files, env vars
4. **Feature Mapping** — Compare capabilities vs. target plugin (delegation, scope, persistence, etc.)
5. **Architecture Diff** — Document fundamental differences (binary vs. hook, trust vs. enforce)

### REA Output Template

| Dimension | Target Tool | Reference Plugin | Gap |
|-----------|-------------|------------------|-----|
| Delegation | `claude agents --bg` | `delegate_task` hook | No native scope enforcement |
| Persistence | `--resume/--continue` | `dalang.db` + wake thread | No auto restart reconcile |
| Enforcement | Permission modes | Policy rules (enforce/observe) | LLM honor system only |

---

## 5. SSH/WSL Remote Execution Pattern (Verified)

```bash
# VM111 → WSL (Windows LAN)
ssh -i ~/.ssh/id_ed25519_ujang_wsl \
    -o BatchMode=yes -o IdentitiesOnly=yes \
    -o StrictHostKeyChecking=yes -o ConnectTimeout=8 \
    -p 2222 user_06@10.252.173.211 'COMMAND'
```

**Verified working**: Node/NVM binary execution, npm pack, tar extract, binary execution.

**Path mappings**:
- WSL Node: `~/.nvm/versions/node/v20.20.2/bin/node`
- WSL npm: `~/.nvm/versions/node/v20.20.2/bin/npm`
- Windows user: `user_06` (UID 1000)
- Windows LAN IP: `10.252.173.211:2222` → WSL SSH port 22

---

## 6. Dalang-Specific Compatibility Fixes (Priority Order)

1. **`dlcore/hpy.py`** — Replace hardcoded `_CHECK` with graceful fallback (see §2)
2. **`dlcore/engine.py`** — Verify all dynamic imports use fallback pattern
3. **Test matrix** — Run plugin test suite on Hermes v0.20.5 AND v0.21+
4. **README** — Add compatibility matrix (v0.20.5 ✅, v0.21+ 🧪 experimental)

---

## 7. Release Checklist for Public Plugin

- [ ] Patch compatibility layer (`hpy.py` + any dynamic imports)
- [ ] `README.md` with compatibility matrix, 1-line install command
- [ ] `.gitignore` — `*.db`, `*.log`, `__pycache__/`, `.pytest_cache/`, `vendor/`
- [ ] `LICENSE` (Apache-2.0)
- [ ] Sanitize repo: remove `dalang.db`, cache, runtime logs
- [ ] Verify test suite passes on target Hermes versions
- [ ] Push to GitHub, tag release