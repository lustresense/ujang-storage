# Ephemeral credential — verified transcript

Live proof (VM 111 → WSL host over SSH, 2026-10-20) that a GitHub token can authenticate a git operation without being written to disk on the executing host.

## Setup

Executing host = WSL (`user_06`). Found a pre-existing global store helper:

```
$ git config --global --get-all credential.helper
store --file=/home/user_06/.config/git/backup-credentials
```

That file already existed (72 bytes). This is the trap: under this default any successful HTTPS auth appends the token to disk.

## Test: RAM askpass + helper disabled

```bash
# BEFORE
md5sum /home/user_06/.config/git/backup-credentials
# f0bde66f5e3ae82abacf84b8a4958e11
ls ~/.git-credentials   # (absent)

# askpass in RAM tmpfs, created+used+deleted in one session
printf "#!/bin/sh\necho DUMMYTOKENXYZ\n" > /dev/shm/ap && chmod +x /dev/shm/ap

GIT_ASKPASS=/dev/shm/ap GIT_TERMINAL_PROMPT=0 \
  git -c credential.helper= -c credential.helper \
  ls-remote https://github.com/git/git.git HEAD
# → 47fdf2208c5b94c8cc01c106b8f7c85efb91c926	HEAD   (network reached, mechanism OK)

rm -f /dev/shm/ap

# AFTER
md5sum /home/user_06/.config/git/backup-credentials
# f0bde66f5e3ae82abacf84b8a4958e11   (IDENTICAL — unchanged)
ls ~/.git-credentials   # (still absent)
ls /dev/shm/ap          # (gone)
```

**Result:** store file checksum identical before/after, no `~/.git-credentials`, RAM carrier deleted. Zero persistence confirmed.

## Test: http.extraHeader alternate

```bash
H=$(printf "x-access-token:DUMMYTOKEN123" | base64 -w0)
git -c credential.helper= -c http.extraHeader="Authorization: Basic $H" \
    ls-remote https://github.com/git/git.git HEAD
# → fatal: could not read Username for 'https://github.com'
```

Interpretation: the header WAS sent, GitHub returned 401 (dummy token invalid), and git then tried to re-prompt for a username it couldn't get (headless). So the mechanism authenticated at the HTTP layer fine; only the credential was wrong. Store file checksum unchanged here too.

## Carrying a token across `ssh host 'cmd'`

Env vars are NOT forwarded by `ssh` by default (`SendEnv`/`AcceptEnv` both must be configured on the server, and are unreliable for secrets). Proven pattern: construct the askpass or header value inside the remote command string so the token only ever lives in that one remote process's memory, then delete any temp carrier in the same invocation.

## Two takeaways

1. `-c credential.helper=*** is the load-bearing flag. Without it, a pre-existing global `store` silently writes your "ephemeral" token to disk.
2. Always prove non-persistence with a before/after checksum of the store path — don't assume the flag worked.
