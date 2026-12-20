# Selective Restore Verification Recipe — VM111 Backup (Rev 28–32)

*Session: 2026-10-26 — captured for future autonomous verification*

## Purpose
Quick, isolated verification that a specific Duplicacy revision on `gcd://PA BACKUP/VM111` contains the expected files with matching SHA256, without restoring 335 MB.

## Prerequisites
- `DUPLICACY_GCD_TOKEN` set to `/home/agentops/gcd-token.json`
- `duplicacy` binary at `/home/agentops/bin/duplicacy`
- Empty temp directory (e.g., `/tmp/verify_rXX`)

## Procedure (copy-paste runnable)

```bash
# 1. Create isolated restore directory
mkdir -p /tmp/verify_rXX
cd /tmp/verify_rXX

# 2. Initialize repository connection (once per dir)
export DUPLICACY_GCD_TOKEN=/home/agentops/gcd-token.json
/home/agentops/bin/duplicacy init vm111-prod gcd://PA\ BACKUP/VM111

# 3. Selective restore ONLY the files you need to verify
# Example: INDEX.md + one NOW file from revision 32
/home/agentops/bin/duplicacy restore -r 32 \
    hermes/project-notes/INDEX.md \
    hermes/project-notes/NOW/sketchbook-universe.md

# 4. Verify SHA256 matches live source
sha256sum /tmp/verify_rXX/hermes/project-notes/INDEX.md \
          /home/agentops/.hermes/project-notes/INDEX.md

sha256sum /tmp/verify_rXX/hermes/project-notes/NOW/sketchbook-universe.md \
          /home/agentops/.hermes/project-notes/NOW/sketchbook-universe.md
```

## Expected Hashes (Rev 32 — 2026-10-26 16:03)

| File | SHA256 |
|---|---|
| `hermes/project-notes/INDEX.md` | `2a2270e4338f903ff4faff909bbbbba6659c0c5a616efaf095f4e66586ad2596` |
| `hermes/project-notes/NOW/sketchbook-universe.md` | `dec088f57e83150a5488e0edff03a434241e0b5d4425cfcefbb502b1904406c4` |
| `hermes/SOUL.md` | `364495638c0a9e0c3c607842188ada0db197dc65659787214549c95bdb3f541e` (rev 28+) |
| `hermes/skills/devops/remote-access-safety/SKILL.md` | `296525cc8821c80f1151dc8a468131db7c400f7fec7e2b819deb63d087a892de` (rev 31+) |

## Verification Log (Session Evidence)

| Revision | Time (WIB) | Files Restored | Hash Match |
|---|---|---|---|
| 29 | 13:57 | INDEX.md, sketchbook-universe.md | ✅ |
| 31 | 14:09 | SOUL.md, remote-access-safety/SKILL.md | ✅ |
| 32 | 16:03 | INDEX.md, sketchbook-universe.md | ✅ |

## Key Learnings (do not repeat these mistakes)

1. **`duplicacy list` + upload log ≠ proof of remote integrity.** Only selective restore + hash match proves the revision contains the correct bytes.
2. **Restoring to staging dir (`/home/agentops/vm111_backup`) does nothing** — it's the source of backup, not a clean test. Always restore to a fresh temp directory.
3. **Full 335 MB restore is unnecessary and slow.** Use file-path arguments to `duplicacy restore` for targeted verification.
4. **Revision timestamps matter.** Rev 28 (13:57) had SOUL.md + initial skill; Rev 31 (14:09) had updated skill; Rev 32 (16:03) had updated SOUL.md + project-notes. Match hash to the revision that actually contains the version you're verifying.
5. **Staging hash match is necessary but not sufficient.** Source→staging hash match + remote revision listed + selective restore hash match = full chain verified.

## Integration with pa-backup-manager Workflow

After any backup script change that adds new paths (e.g., `project-notes/`), run this verification on the NEXT scheduled revision (or trigger one manually) before claiming "backup coverage extended."

```bash
# Quick one-liner for CI-style check (exit 0 on match, 1 on mismatch)
verify_rev() {
    local rev=$1
    local dir=$(mktemp -d /tmp/verify_XXXXXX)
    cd "$dir"
    export DUPLICACY_GCD_TOKEN=/home/agentops/gcd-token.json
    /home/agentops/bin/duplicacy init vm111-prod gcd://PA\ BACKUP/VM111 >/dev/null 2>&1
    /home/agentops/bin/duplicacy restore -r "$rev" hermes/project-notes/INDEX.md hermes/project-notes/NOW/sketchbook-universe.md >/dev/null 2>&1 || return 1
    sha256sum -c <<EOF || return 1
2a2270e4338f903ff4faff909bbbbba6659c0c5a616efaf095f4e66586ad2596  hermes/project-notes/INDEX.md
dec088f57e83150a5488e0edff03a434241e0b5d4425cfcefbb502b1904406c4  hermes/project-notes/NOW/sketchbook-universe.md
EOF
    rm -rf "$dir"
    return 0
}
```

---

*Add new revision hashes here as they are verified. Keep this recipe focused on the minimal commands needed for proof.*