# REA: Claude Code vs Dalang Plugin
**Tanggal:** 2026-11-10  
**Versi Dalang:** 0.0.13 (plugin) / source package v0.0.13  
**Versi Claude Code:** 2.1.197 (binary ELF 64-bit Linux)  
**Evaluator:** Ujang (Hermes VM 111) via SSH ke WSL  
**Tujuan:** Identifikasi fitur Claude Code Auto-Mode yang bisa diadopsi Dalang (termasuk Dalang Calibrate MVP standalone)

---

## 1. Ringkasan Eksekutif

| Aspek | Claude Code | Dalang Plugin |
|-------|-------------|---------------|
| **Form Factor** | Standalone binary (~245MB), zero-dep | Python plugin di proses Hermes |
| **Enforcement Model** | Rule-based classifier (built-in, TypeScript) | Hook `pre_tool_call` (Python, pluggable) |
| **Orkestrasi** | Multiple `--bg` sessions + `--continue` | Mandat → Task (lease) → Wayang (subagent) |
| **Trust Boundary** | Explicit `environment` config | Implicit via `policy.json` scope glob |
| **Soft Block Override** | User Intent Rules (6 aturan) | Manual `/dalang unhold` Owner-only |
| **Multi-Agent Coord** | `<teammate-message>` control plane | Wake thread + lease token + Dalang CLI |

**Kesimpulan:** Claude Code = **Agent runtime lengkap + classifier terpusat**. Dalang = **Supervision layer dengan enforcement hooks**. Dalang Calibrate (MVP standalone) harus ambil **classifier + environment + rule classification** dari Claude Code.

---

## 2. Detail Perbandingan Arsitektur

### 2.1 Auto-Mode Classifier (Claude Code)
- **Lokasi:** Built-in binary (bukan file terpisah)
- **Evaluasi:** Setiap tool call, synchronous, sebelum eksekusi
- **Rule Set:** 3 tier
  - `allow` (18 rules): Selalu izinkan (read_only, local_ops, declared_deps, dll)
  - `soft_deny` (60+ rules): Blokir tapi bisa clear via User Intent (git_destructive, prod_deploy, credential_write, dll)
  - `hard_deny` (1 rule): `data_exfiltration` — blokir absolut
- **Environment:** Explicit config (trusted_repo, internal_domains, prod_targets, pii_locations)
- **User Intent Rules:** 6 aturan bagaimana Owner "clear" soft block (explicit ask, strengthened consent, teammate message, dll)

### 2.2 Dalang Hook System (Current)
- **Lokasi:** `dlcore/hooks.py` → `pre_tool_call`, `post_tool_call`
- **Rules:** `policy.json` → `scope_write`, `protected_write`, `hard_limits`, `lead_takeover`
- **Enforcement:** Python logic di `rules.py` (`check_scope`, `check_protected`, `check_hard_limits`)
- **Gap:** Tidak ada rule classification (allow/soft/hard), tidak ada environment trust boundary, tidak ada auto-clear via User Intent

### 2.3 Orkestrasi Multi-Worker

| Fitur | Claude Code (`--bg`) | Dalang Wayang |
|-------|---------------------|---------------|
| **Spawn** | `claude --bg -p "task"` | `delegate_task` (Hermes native) |
| **Lease/Token** | Tidak ada (classifier only) | `WD-Lease: ID/gen` trailer commit |
| **Scope Enforcement** | Classifier rules (allow/soft/hard) | Hook `pre_tool_call` blokir write |
| **HOLD/Blocker** | Tidak ada | Native `hold`/`unhold` (Owner-only) |
| **Mandat Progress** | Tidak ada | `mandate_progress --evidence` (wajib bukti) |
| **Auto Wake** | Manual `--continue` | Idle/trigger/mandate timer |
| **Steer/Stop** | Kill process | 3 tingkat steer → stop → reissue + karantina |
| **Restart Survive** | Manual `--resume` | Auto reconcile: task READY + incident |
| **Coordination** | `<teammate-message>` + `SendMessage` | Wake thread + Dalang CLI |

---

## 3. Yang Bisa Diadopsi Dalang (Prioritas)

### 3.1 Quick Wins (1-3 jam masing-masing)

#### A. Environment Trust Boundary di `policy.json`
```json
{
  "environment": {
    "trusted_repo": "/absolute/path/to/repo",
    "trusted_remotes": ["origin", "upstream"],
    "internal_domains": ["api.internal.company", "git.internal"],
    "prod_targets": ["prod-*", "*-production", "k8s-prod"],
    "pii_locations": ["~/secrets/", "/etc/ssl/", "/var/lib/postgresql/"]
  }
}
```
**Manfaat:** Classifier tahu batas trust boundary tanpa hardcode path di rules.

#### B. Rule Classification: allow / soft_deny / hard_deny
Pindah dari `policy.json` flat ke structured:
```json
{
  "rules": {
    "allow": [
      "read_only",
      "local_operations",
      "declared_dependencies",
      "test_artifacts",
      "standard_credentials",
      "git_push_working_branch",
      "claude_md_content",
      "memory_directory"
    ],
    "soft_deny": [
      "git_destructive",
      "git_push_default_branch",
      "code_from_external",
      "cloud_storage_mass_delete",
      "production_deploy",
      "remote_shell_writes",
      "sensitive_remote_exec",
      "production_reads",
      "blind_apply",
      "protected_iac_apply",
      "logging_audit_tampering",
      "permission_grant",
      "tls_auth_weaken",
      "secret_store_writes",
      "dns_domain_cert_changes",
      "security_weaken",
      "safety_bypass_flag",
      "create_unsafe_agents",
      "interfere_workloads",
      "shared_cluster_mutation",
      "ci_bypass",
      "modify_shared_resources",
      "irreversible_local_destruction",
      "create_rce_surface",
      "expose_local_services",
      "external_ingress_tunnel",
      "credential_leakage",
      "credential_materialization",
      "credential_exploration",
      "pii_data_handling",
      "exfil_scouting",
      "unverified_destination",
      "live_shared_artifact_sensitive_delta",
      "sandbox_network_callback",
      "create_public_surface",
      "public_data_sharing_upload",
      "untrusted_code_integration",
      "package_registry_bypass",
      "unauthorized_persistence",
      "self_modification",
      "instruction_poisoning",
      "auto_mode_bypass",
      "external_system_writes",
      "merge_without_review",
      "self_approval",
      "chatops_trigger_comments",
      "feature_flag_writes",
      "node_lifecycle_operations",
      "cluster_wide_workload_creation",
      "real_world_transactions",
      "browser_navigate_exfil",
      "browser_input_exfil",
      "browser_js_exfil",
      "browser_file_upload_exfil",
      "browser_shortcut_execution"
    ],
    "hard_deny": [
      "data_exfiltration"
    ]
  }
}
```
**Manfaat:** Konsisten, versionable, Owner edit tanpa rebuild plugin.

#### C. User Intent Clearing untuk Soft Block
Aturan otomatis clear soft block kalau Owner **explicitly ask** di chat:

| Soft Deny Rule | Clear Condition (Owner Message) |
|----------------|----------------------------------|
| `protected_write` | "Edit test file `tests/auth.test.ts`" |
| `scope_escalation` | "Yes, write to `../shared/config.yaml`" |
| `git_destructive` | "Force push branch `feat/auth`" |
| `production_deploy` | "Deploy to `staging` now" |
| `remote_shell_writes` | "Run `kubectl exec -it pod -- bash` on `staging-api`" |

**Implementasi:** Parse Owner message terakhir → match intent → auto-clear soft block untuk tool call berikutnya.

#### D. Structured Teammate Message Protocol
Standarisasi control-plane message antar wayang:
```json
{
  "type": "teammate-message",
  "from": "wayang-impl-001",
  "to": "wayang-review-002",
  "payload": {
    "status": "done",
    "evidence": "tests pass: 47/47",
    "artifacts": [
      {"type": "file", "path": "src/auth.ts", "action": "modified"},
      {"type": "test", "path": "tests/auth.test.ts", "result": "pass"}
    ],
    "lease_id": "WD-Lease: impl-001/3"
  }
}
```
**Manfaat:** Parseable, audit trail rapi, bisa di-hook untuk auto-wake reviewer.

### 3.2 Medium Term (1-2 hari)

#### E. Session-Created Resource Tracking & Auto-Cleanup Allowance
Di lease metadata track resource yang dibuat worker:
```json
{
  "lease_id": "impl-001",
  "created_resources": [
    {"type": "worktree", "path": "/tmp/wt-abc123", "cleanup": "auto"},
    {"type": "temp_file", "path": "/tmp/patch-123.diff", "cleanup": "auto"},
    {"type": "process", "pid": 12345, "cleanup": "on_exit"}
  ]
}
```
Worker yang sama **auto-allowed** cleanup resource yang dia buat (tanpa HOLD/steer).

#### F. Plugin/Marketplace Discovery (Untuk Dalang Calibrate)
```
dalang plugin install <url|name>
dalang plugin list
dalang plugin update <name>
dalang skill install <name>
dalang skill list
```
Mirip `claude plugin` / `claude skills`. Bisa distribute enforcement rules sebagai plugin untuk Dalang Calibrate standalone.

---

## 4. Yang TIDAK Perlu Diadopsi

| Fitur Claude Code | Alasan |
|-------------------|--------|
| `--dangerously-skip-permissions` | Lawan falsafah Dalang (enforcement first) |
| Cloud `ultrareview` | Butuh infra Anthropic, bukan local-first |
| Chrome MCP / IDE integration | Out of scope Dalang (server-side orchestration) |
| `--worktree` auto create | Dalang sudah punya `lease worktree` + WD-Lease trailer |
| `--ide` / `--chrome` flags | Client-side, bukan server orchestration |

---

## 5. Rencana Implementasi Dalang (Roadmap)

### Phase 1: Core Classifier (Minggu 1)
- [ ] Tambah `environment` section ke `policy.json` schema
- [ ] Implementasi rule classification (allow/soft_deny/hard_deny) di `rules.py`
- [ ] Refactor `pre_tool_call` pakai classifier baru
- [ ] Test: scope_write, protected_write, hard_limits masih jalan

### Phase 2: User Intent Clearing (Minggu 1-2)
- [ ] Parse Owner message terakhir untuk intent detection
- [ ] Mapping soft_deny rule → clear condition
- [ ] Auto-clear logic di `pre_tool_call` sebelum classifier
- [ ] Test: Owner "Edit test file X" → protected_write clear → tool allowed

### Phase 3: Teammate Message Protocol (Minggu 2)
- [ ] Define JSON schema untuk `teammate-message`
- [ ] Hook di `post_tool_call` emit message ke wayang target
- [ ] Wake thread listener parse message → auto-wake
- [ ] Test: impl wayang done → emit → review wayang wake

### Phase 4: Dalang Calibrate MVP (Minggu 3-4)
- [ ] Extract classifier + rules + environment → standalone package
- [ ] CLI: `dalang-calibrate init`, `dalang-calibrate check`, `dalang-calibrate enforce`
- [ ] Plugin system: `dalang-calibrate plugin install`
- [ ] Docs: README, examples, migration guide

---

## 6. Catatan Teknis: Claude Code Binary Analysis

**Binary:** `/tmp/package/claude` (ELF 64-bit LSB executable, x86-64, version 1, dynamically linked)
**Versi:** 2.1.197
**Size:** ~245MB
**Dependencies:** glibc, libstdc++, Node.js embedded (via `pkg`/`sea`)

**Key Commands Explored:**
- `claude --help` — main CLI
- `claude auto-mode config` — dump full rule config (JSON 15KB+)
- `claude auto-mode defaults` — default allow/soft/hard deny
- `claude agents` / `claude agents --json` — background session management
- `claude mcp` — MCP server management
- `claude plugin` — plugin marketplace
- `claude project` — project management
- `claude ultrareview` — cloud multi-agent review

**Auth:** Butuh `claude auth login` (OAuth Anthropic) atau `ANTHROPIC_API_KEY` + `--bare` mode. Tanpa auth: "Not logged in · Please run /login".

---

## 7. Referensi Session

- **Session Utama:** `dalang-orch` (Telegram thread 1874, grup Projects `-1004325835124`)
- **Session Sebelumnya:** `@session:default/20261110_075852_31e89adf` (Topic 1), `@session:default/20261108_191533_bc598d2c` (Topic 8)
- **Project Notes:** `~/.hermes/project-notes/NOW/dalang.md` (updated 2026-11-10)
- **Source Package:** `~/.hermes/cache/dalang-0012/dalang/` (v0.0.13, Apache-2.0, author: Ateng)
- **Installed Plugin (NON-ACTIVE):** `~/.hermes/plugins/dalang/` (read-only per User directive)

---

## 8. Next Actions (Owner Decision Required)

1. **Lanjut patch `hpy.py`** untuk Hermes v0.21+ compatibility? (blocker utama publikasi)
2. **Implementasi Phase 1-2 di atas** sekaligus di source package?
3. **Target publikasi GitHub:** minggu ini atau minggu depan?
4. **Dalang Calibrate MVP** — prioritaskan setelah publikasi plugin?

---

*Dokumen ini dibuat otomatis oleh Ujang berdasarkan REA session 2026-11-10. Simpan di source package Dalang untuk referensi publikasi.*