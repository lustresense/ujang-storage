# Sketchbook dev stack — verified 2026-12-17 (session notes)

## Route chain (who serves what)
- Public: `https://dev.momominum.tech` → Cloudflare named tunnel **`cloudflared-dev`** (`systemctl --user ... cloudflared-dev.service`, circle name `sketchbook-dev`).
- Ingress: `~/.cloudflared/config-dev.yml` → `dev.momominum.tech` → `http://localhost:5555`.
- Port 5555 = **Caddy**, not python/node: `caddy run --config /home/user_06/.cache/sketchbook-dias/Caddyfile-main-20261126`.
- Caddy root for the SPA: `root * /home/user_06/projects/sketchbook-dev-main-20261126/frontend/implementation/out` (with `try_files {path} {path}.html {path}/index.html /index.html`), plus reverse_proxy: `/predict /health /api/*` → `127.0.0.1:5800` (uvicorn), `/admin*` → `5802`, `/stt-lab*` → `5877`.

## Rebuild/deploy to dev (this checkout is served directly)
In `/home/user_06/projects/sketchbook-dev-main-20261126/frontend/implementation`:
```
nvm use / source "$HOME/.nvm/nvm.sh"; npm run build   # prebuild copies ORT wasm into public/ort
```
Caddy serves `out/` straight off disk — no restart needed; just rebuild. Verify freshness by `stat -c %y out/index.html` and that the CSS hashes in `out/index.html` equal what `curl http://127.0.0.1:5555/` returns.

## Do NOT confuse with other out dirs
- `/home/user_06/app-sketchbook/out` (served by `serve_static.py` on :3000) is a **stale Nov build** — NOT what dev serves. Don't "fix" that.
- `/home/user_06/projects/sketchbook-style2-039` is a detached mirror (same SHA); its `out/` is fresh but not served. Served checkout is the richer `sketchbook-dev-main-20261126`.

## Transient tunnel failure — don't panic
- Public `curl` returning `error code: 1033` / `HTTP 530` = Cloudflare edge dropped the connection (`WRN Serve tunnel error ... connection with edge closed` in `journalctl --user -u cloudflared-dev`). cloudflared auto-reconnects in seconds (`Registered tunnel connection ... protocol=http2`). The **app/server is not broken**. Re-curl after a few seconds before touching anything.

## Long WSL runs that must survive SSH drops
Full vitest under an SSH `timeout` dies mid-suite when the SSH channel breaks (exit 124/255, no final summary). Launch inside WSL detached, then poll the log:
```bash
cd <checkout>/frontend/implementation && source "$HOME/.nvm/nvm.sh"
rm -f /tmp/vt-fin.log
(nohup setsid bash -c "npx vitest run > /tmp/vt-fin.log 2>&1; echo RUN_EXIT=\$? >> /tmp/vt-fin.log" >/dev/null 2>&1 &)
```
Reconnect later: `tail /tmp/vt-fin.log`, grep `RUN_EXIT`, and read the final `Test Files ... / Tests ...` summary lines. Works because setsid detaches from the SSH session's process tree.

## Baseline / regression triage (this project)
- Full suite snapshot 2026-12-17: 213 files, 1825 tests → 1784 pass / 41 fail (19 files); fails concentrated in eraser-radius/two-hand (jsdom canvas), YOLO ONNX SHA (`monui7-yolo`), gsap tween. All failing test files were `SAME` vs HEAD `e784c36` with 0 `src/` diff → pre-existing, not regressions.
- Active branch: `exp/style-2-on-0.39`; origin remote = `github.com/lustresense/hitl-momo.git` (only remote; no local mirror upstream — "push ke lokal" = local commit + dev sync, NOT origin push).
