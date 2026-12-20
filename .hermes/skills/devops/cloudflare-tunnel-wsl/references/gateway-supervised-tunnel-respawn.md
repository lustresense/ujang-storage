# Gateway-Supervised Tunnel Respawn

## Symptom
A public hostname keeps serving the WRONG app intermittently (e.g. `moments.lustresense.me` randomly shows the Khatmine app). You `kill` the rogue cloudflared on the VM, it comes back ~10 min later with a NEW PID, and routing flaps again.

## Root cause
The rogue connector is not a plain process — it is spawned and supervised by the **Hermes gateway**:
```
ps -o pid,ppid,args -p <cloudflared-pid>
# PPID chain ends at:  hermes_cli.main gateway run
```
`kill <pid>` (SIGTERM) is reaped and respawned by the gateway. Even `kill -9` only delays it. The gateway's tunnel definition lives in `~/.cloudflared/config.yml` on the VM, and its `ingress:` still points the hostname at a stale origin (e.g. `http://localhost:4321` = the SSH-forwarded Khatmine port) instead of the real app port.

## Diagnosis
```bash
# On VM — find who owns the rogue cloudflared
ps aux | grep cloudflared | grep -v grep
ps -o pid,ppid,lstart,args -p <PID>     # walk parents until you see hermes gateway
cat ~/.cloudflared/config.yml           # read the ingress mapping
```
Confirm the CNAME: the DNS record for the hostname must point at the tunnel ID that owns the correct ingress. Two connectors (VM + WSL) both registered for the same tunnel = Cloudflare load-balances between them, so requests split and flap.

## Fix (make the gateway's connector harmless instead of killing it)
The gateway WILL respawn, so do not fight it. Instead make the VM-side connector serve the SAME origin the WSL-side connector serves — then whichever instance wins, the answer is correct.
```bash
# Edit the gateway's config.yml on the VM — repoint the hostname to the correct app port
# before:  - hostname: moments.lustresense.me
#            service: http://localhost:4321   (wrong = Khatmine)
# after:   - hostname: moments.lustresense.me
#            service: http://localhost:4322   (Fovene)
```
Then `kill -9` the connector so it respawns with the corrected config (a plain `kill` may not reap it). Verify with a loop, not a single request:
```bash
for i in $(seq 1 10); do curl -s -m 8 https://<host> | grep -o "<title>[^<]*</title>"; done
```
All iterations must return the SAME correct title. One correct response is not proof (the other connector still owns ~half the traffic).

## Prevention
- One canonical connector per tunnel. If the gateway supervises a tunnel, its `config.yml` ingress must match the WSL-side origin exactly.
- Add a cheap watchdog (cron `no_agent` script) that curls the public title every N minutes and alerts on mismatch — silent when healthy. Catches the next regression before the owner does.
- Never assume a killed tunnel stays dead when a supervisor (Hermes gateway, systemd `Restart=always`, docker) owns it — check the parent PID first.
