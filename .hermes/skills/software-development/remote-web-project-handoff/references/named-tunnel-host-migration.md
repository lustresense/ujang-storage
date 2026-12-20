# Named-Tunnel Host Migration (multi-connector cutover)

Proven: moving `app.momominum.tech` origin from VM 111 to WSL PC (2026-10-20), zero downtime.

## Key fact
Cloudflare Named Tunnel tokens support MULTI-CONNECTOR: the same token can run
`cloudflared` on 2+ machines simultaneously; Cloudflare load-balances between them.
No DNS/ingress change needed — the ingress config lives remotely on Cloudflare's side.

## Steps (order matters)
1. **Copy build** to new host, same-relative layout:
   `tar -C /src/implementation -cf - out | ssh <target> 'tar -C /dst -xf -'`
   Verify: `du -sh <dst>/out` + `ls` entry list matches source.
2. **Serve on the origin port the ingress expects** (decode token to check —
   ingress hostname→service pair is inside the tunnel token JSON: base64 segment
   between dots, keys `a`/`t`/`s`; ingress is NOT in the local token file itself,
   read it from cloudflared logs: `journalctl -u cloudflared-<name> | grep ingress`).
   Systemd user service on the new host. For a static Next.js export with no Node
   on target: Python `ThreadingHTTPServer` + SPA fallback (no-extension unknown
   path → index.html), bind 127.0.0.1 only.
3. **Copy credentials directly VM→WSL via SSH pipe**, never through chat:
   `cat /src/pa.tunnel-token | ssh <target> 'cat > ~/.cloudflared/pa.tunnel-token && chmod 600 ...'`
   Same for the `cloudflared` binary (`chmod +x`). Same-arch (x86_64→x86_64) binary copy works.
4. **Start second connector** on new host; wait for
   `Registered tunnel connection connIndex=N ... location=xxx protocol=quic`.
5. **Verify externally** (curl public URL, check 200 + content fingerprint) —
   must come from NEW host (prove it: stop old connector first, still 200).
6. **Stop old connector** (`systemctl --user stop cloudflared-<name>.service`).
   Reversible rollback: `systemctl --user start` brings the old origin back instantly.
   Keep old unit files + token untouched on the old host until Owner confirms.

## Pitfalls
- `web_extract` on the public URL may hit Tavily rate limits — use `curl -w "%{http_code}"` directly.
- WSL systemd user units need `XDG_RUNTIME_DIR=/run/user/$(id -u)` in the SSH session; check `systemctl --user status` first (works on this WSL).
- Static export served by a homegrown Python server will NOT hot-reload: after app updates, re-copy `out/` or rebuild on target.
