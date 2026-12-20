---
name: zero-persistence-git-auth
description: Git/gh auth that never persists the token to disk.
version: 1.0.0
author: Hermes Agent
category: github
metadata:
  hermes:
    tags: [git, github, credential, ephemeral, security, ssh, headless]
    related_skills: [github-auth]
---

# Zero-Persistence Git Auth

Authenticate a git operation (push/fetch/ls-remote) so the token is alive only for that one invocation and is never written to any file on the executing host.

**When to use:** pushing from a shared or remote host (CI box, a jump VM driving another machine over SSH, a borrowed laptop) where you do NOT want your GitHub credential left behind. Different from normal `github-auth` skill, which *intentionally stores* the token.

## Core recipe

Feed the token in-memory via `GIT_ASKPASS` pointing at a RAM tmpfs script, and disable the credential helper for that single command:

```bash
printf '#!/bin/sh\necho "$EPHEMERAL_TOKEN"\n' > /dev/shm/ap
chmod +x /dev/shm/ap

GIT_ASKPASS=/dev/shm/ap GIT_TERMINAL_PROMPT=0 \
  git -c credential.helper= \
      -c credential.https://github.com.helper= \
  push origin HEAD

rm -f /dev/shm/ap
```

## The load-bearing flag

`-c credential.helper=*** is mandatory, not optional.

**PITFALL — a pre-existing global `store` helper silently persists your token.** Hosts often already configure a default store (found live on a WSL host: `git config --global credential.helper` → `store --file=~/.config/git/backup-credentials`). Under that default, any successful HTTPS auth writes the token to that file even though you never told it to. Passing `-c credential.helper=*** (plus the `credential.https://github.com.helper=` per-host override) nulls it for the invocation.

**Always verify, never assume:** checksum the store file before and after. Proven result: md5 identical across the operation, `~/.git-credentials` absent, RAM askpass deleted. See `references/ephemeral-credential.md` for the full transcript.

## Alternate path: http.extraHeader

```bash
H=$(printf 'x-access-token:TOKEN' | base64 -w0)
git -c credential.helper= \
    -c http.extraHeader="Authorization: Basic $H" \
    ls-remote https://github.com/owner/repo.git HEAD
```

Zero disk writes, no askpass file needed. A `401 → "could not read Username"` means the request reached GitHub and the token was rejected — mechanism worked, credential wrong. Good for read-only calls; for `push` prefer the askpass path, which handles git's multi-step auth negotiation (credential helper is consulted more than once).

## Passing a token across an SSH hop

`ssh host 'cmd'` does NOT forward environment variables by default. Two proven ways to carry the token to the remote side without persisting it:

- **stdin/inline:** build the askpass or header value inside the remote command string (token appears only in that process's memory).
- **`ssh -o SendEnv`** is unreliable for secrets; prefer constructing the value on the remote side from an argument or heredoc, then delete in the same invocation — or keep it in `/dev/shm` and remove it inline.

## Scope note

A PAT is per-GitHub-**account**, not per-device. The same token authenticates from any host; "different device" is never a reason to mint a second token. What differs per host is only *where (or whether) it gets stored* — which is exactly what this skill controls.
