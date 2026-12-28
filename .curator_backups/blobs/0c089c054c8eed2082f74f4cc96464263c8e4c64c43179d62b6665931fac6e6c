# REA (Remote Exploration/Analysis) Methodology

**User-defined term**: "REA YA BUKAN RIE" — REA = Remote Exploration/Analysis, not RIE.

## Origin

Dalang session `dalang-orch` (Telegram thread 1874, 2026-11-10): Evaluation of **Claude Code CLI v2.1.197** on Windows WSL via SSH from VM111.

## REA Scope

Evaluating an **external CLI tool** (binary, not API) for adoption patterns into a plugin/agent:
- No auth/account required for binary analysis
- Direct binary execution and help system exploration
- Feature mapping against target plugin architecture
- Architecture diff documentation

---

## REA Execution Steps (Verified on VM111 → WSL)

### 1. Binary Acquisition Without Full Install

```bash
# On WSL via SSH from VM
~/.nvm/versions/node/v20.20.2/bin/npm pack @anthropic-ai/claude-code@2.1.197
tar -xzf *.tgz
# Binary at: package/lib/cli.js (wrapper) + package/claude (native ELF 64-bit, ~245MB)
```

### 2. Version & Help Mapping

```bash
./claude --version          # 2.1.197
./claude --help             # Full CLI surface
./claude agents --help      # Auto-Mode (agent team)
./claude plugin --help      # Plugin system
./claude mcp --help         # MCP integration
./claude project --help     # Project config
./claude ultrareview --help # Review feature
```

### 3. Auth/Config Discovery

```bash
./claude --print "test"     # "Not logged in · Please run /login"
cat ~/.claude.json          # Config file location
./claude auth status        # If available
```

### 4. Feature Execution & Mapping

| Capability | Claude Code | Dalang Equivalent | Gap |
|------------|-------------|-------------------|-----|
| Parallel workers | `claude --bg` (headless sessions) | `delegate_task` + leases | No scope enforcement |
| Coordination | `--continue` + `<teammessage>` | Wake thread + steer/stop | No auto-restart reconcile |
| Enforcement | 3-tier (allow/soft_deny/hard_deny) | Policy rules (enforce/observe/off) | Trust vs. enforce |
| Persistence | Session resume via `--continue` | `dalang.db` + lease generations | No DB-level reconciliation |
| Trust boundary | Workspace allowlist (`allowed_dirs`) | Lease scope + root detection | Different models |
| Config format | JSON (auto-mode config) | YAML/JSON policy | Structured rules |
| Marketplace | Plugins + skills | Calibrate harness | External extensibility |

### 5. Key Architectural Differences

| Dimension | Claude Code (Monolithic) | Dalang (Hook-Based Supervision) |
|-----------|--------------------------|----------------------------------|
| **Trust model** | LLM + classifier honor system | Deterministic rules + hooks worker cannot bypass |
| **Enforcement** | Permissions evaluated per-call | Hooks intercept every tool call |
| **Scope control** | Directory allowlist | Lease (repo + glob scope + generation) |
| **Worker lifecycle** | `--bg` spawns new PID, transcript | `subagent_start/stop` hooks + DB |
| **Restart survival** | `--continue` restores transcript | `wake_once` + dead-man check |
| **Steering** | `<teammessage>` control plane | `steer` + `stop` via hook events |
| **Hold/gate** | None (user in chat) | HOLD review (mandate/owner) |

---

## REA Output Artifacts (Dalang Release)

All placed in `docs/plan/`:

| File | Purpose |
|------|---------|
| `REA-CLAUDE-CODE.md` | Full REA report with 7 adoption items, 4-phase roadmap |
| `REVISI-2026-11-10.md` | Architecture revision plan (baseline → Calibrate) |
| `MILESTONE-2-2026-11-10.md` | Decisions distilled from Watchdog session |
| `CLAUDE-WATCHDOG-SESSION-20261110.md` | Full 40K-char source session |

---

## SSH/WSL Execution Pattern (Reusable)

```bash
# VM111 → WSL (verified working)
ssh -i ~/.ssh/id_ed25519_ujang_wsl \
    -o BatchMode=yes -o IdentitiesOnly=yes \
    -o StrictHostKeyChecking=yes -o ConnectTimeout=8 \
    -p 2222 user_06@10.252.173.211 'COMMAND'
```

- WSL Node: `~/.nvm/versions/node/v20.20.2/bin/node`
- WSL npm: `~/.nvm/versions/node/v20.20.2/bin/npm`
- Windows LAN: `10.252.173.211:2222` → WSL port 22
- Key: `~/.ssh/id_ed25519_ujang_wsl` (VM only, never leaves VM)

---

## Dalang Calibrate Concept (From Watchdog Session)

> **"Dalang Calibrate itu MVP dari Dalang, adalah bisa di semua harness. Nggak wajib orang install Hermes."**

Standalone harness concept:
- Tiered watchdog architecture (supervision without Hermes)
- Works as independent binary/script
- Plugin/skill marketplace for Calibrate modules
- REA finding: Claude Code plugins/skills map to Calibrate marketplace

---

## Quick-Start Template for New REA

```markdown
# REA: <Tool Name> v<version>

## Binary Acquisition
- Source: 
- Method: 
- Binary path: 

## Surface Area
- Version: 
- Help commands run: 
- Auth required: 

## Feature Mapping vs. <Target Plugin>
| Capability | Tool | Target | Gap |
|------------|------|--------|-----|

## Architecture Diff
| Dimension | Tool | Target | Note |
|-----------|------|--------|------|

## Adoption Items
1. 
2. 

## Artifacts
- 
```

---

## References

- Dalang session: `dalang-orch` (Telegram thread 1874)
- Binary analyzed: `/tmp/package/claude` (Claude Code v2.1.197, ELF 64-bit)
- REA output: `docs/plan/REA-CLAUDE-CODE.md`
- Revision plan: `docs/plan/REVISI-2026-11-10.md`
- Milestone: `docs/plan/MILESTONE-2-2026-11-10.md`
- Watchdog source: `docs/plan/CLAUDE-WATCHDOG-SESSION-20261110.md`