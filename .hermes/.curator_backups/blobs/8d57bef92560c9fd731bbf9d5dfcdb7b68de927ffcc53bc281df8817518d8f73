# Upgrading npm-installed gateways: `-g` is mandatory

Verified 2026-12-03 on VM111, 9Router 0.5.116 → 0.5.123.

## The silent no-op

The systemd unit execs a wrapper (`~/.local/bin/9router-server`) which in turn runs:

```
~/.local/lib/node_modules/9router/app/server.js
```

So the canonical install root is the **global** prefix. Running a local install from `$HOME`:

```bash
npm install 9router@0.5.123      # WRONG for a global-prefix service
```

returns exit 0 and `changed 11 packages in 7s`. The service restart also succeeds and reports
healthy. But `~/.local/lib/node_modules/9router/package.json` still shows the old version —
nothing the service consumes was replaced. Only `~/node_modules` changed.

Correct:

```bash
npm i -g 9router@latest --prefer-online
```

Then confirm the on-disk version of the path the service actually executes, not the CLI banner:

```bash
python3 -c "import json;print(json.load(open('/home/agentops/.local/lib/node_modules/9router/package.json'))['version'])"
```

## Determine the real install root before upgrading

Read the ExecStart target instead of guessing:

```bash
cat ~/.config/systemd/user/9router.service
# then read the wrapper it points to, e.g. ~/.local/bin/9router-server
```

The wrapper reveals the true entrypoint, `DATA_DIR`, `PORT`, and `NODE_PATH`. Upgrade the tree
that path lives in.

## `--prefer-online`

Prevents resolving a stale cached packument once the registry already has a newer version. Cost
is a registry round-trip; worth it for a gateway you are about to restart.

## Diffing what actually changed between two versions

Marketing/changelog data is often absent for npm-only releases. Diff the tarballs directly:

```bash
cd /tmp && npm pack 9router@<old> && npm pack 9router@<new>
tar -xzf 9router-<old>.tgz && mv package package_old
tar -xzf 9router-<new>.tgz
diff -ur package_old/src package/src     # real source changes
diff -ur package_old/hooks package/hooks
diff -u  package_old/cli.js package/cli.js
```

Findings worth reporting to the Owner rather than a vague "updated to latest":

- changed `dependencies` in `package.json` (e.g. `node-forge 1.3.3 → 1.4.3`)
- whether `src/`, `hooks/`, `cli.js` are byte-identical
- `.next-cli-build/` differences are build artifacts only, not behaviour changes

In the 0.5.116 → 0.5.123 case `src/`, `hooks/`, and `cli.js` were identical; the only real change
was the `node-forge` bump. Say that plainly instead of implying new routing/auth/provider logic.

## Do not promise ban protection from a version bump

When the Owner asks "will this stop my account getting banned", answer from evidence:

- a patch release that does not touch Antigravity verify flow, MITM, token rotation, backoff, or
  fingerprinting cannot change ban exposure
- ban risk drivers are account/credential hygiene, request rate, request shape, IP reputation

State that no version bump is a guarantee. Never let an upgrade report imply safety it did not buy.

## Post-upgrade verification (minimum)

1. version on disk at the executed path
2. `systemctl --user restart` → `active (running)`
3. local `/api/health` (or equivalent) returns ok
4. config/data untouched — no setup wizard, no re-auth, no DB reset
