# Final attestation — PARTIAL

Audit outputs are in `/home/agentops/research/khatmine-forensic-2026-11-02-ujang-final/`, outside the WSL source repo. The source/data examination was read-only to the best evidence available.

**Important integrity exception:** During this audit, the WSL repo was observed with untracked `audit-reports/khatmine-data-audit.json` (258,054 bytes, mtime 2026-11-02 20:10:54 WIB; embedded timestamp 13:10:54Z). Its content describes a read-only data audit. Later review of `/home/agentops/.hermes/cache/delegation/live/deleg_8e0fd327/task-0.log` strongly supports that subagent as creator: its completion summary explicitly says it saved this exact path, and file time/title/method/tree digest align. The transcript does not preserve the exact file-write command, so attribution is strongly supported, not proven at syscall level. It was not modified or deleted by the final audit. I therefore cannot attest that no write occurred anywhere in the repository during the full audit period.

At the last source check, `git status --short --branch` showed `## can...origin/can`, `?? audit-reports/`, `?? khatmine-data/`; HEAD `79fecd2995b41f65f7fd67d8df8109b514cc6fd5`. Dataset `du -sb` was 382,825,303 bytes. No claim of backup restore, rights clearance, canonical text correctness, complete UI behavior or full security is made.

Status remains **PARTIAL** because full PNG decode, canonical text cross-source validation, complete rights chain, Realm record parsing, external visual equivalence, backup/restore, full ASVS/security and production runtime checks remain NOT TESTED.
