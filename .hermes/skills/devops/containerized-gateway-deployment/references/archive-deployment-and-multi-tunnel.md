# Archive Deployment + Multi-App Cloudflare Tunnel Reference

## ZIP delivery workflow

1. Inspect ZIP size, member listing, integrity, absolute paths, `..` traversal, and symlinks before extraction. Treat project scripts/config as untrusted.
2. Read README/deployment docs, compose files, Dockerfiles, env examples, entrypoint, runtime code, data/privacy notes, and volume declarations.
3. Check disk, RAM/CPU, Docker/Compose access in the exact execution context, port conflicts, and GPU availability. A Compose GPU reservation is not proof of hardware support; test host tools and Docker `--gpus all` separately.
4. Extract into a fresh path; do not overwrite another project. Validate any archive manifest. A manifest can list generated files absent from the ZIP; report missing entries rather than claiming full verification.
5. Preserve vendor compose/Dockerfiles. If the target lacks a prerequisite such as GPU, make an explicit local variant with distinct image/container, loopback port, resource limits, and persistent volume. Adjust dependencies too, then validate Compose.
6. Build and start only the new service. Verify container health, logs, port binding, restart/resource limits, HTTP health, actual memory, and volumes. Build success and local health do not prove public reachability.

## Adding an app to Cloudflare Tunnel

- Treat tunnel tokens as secrets. Store in a dedicated file with `0600` permissions and use `cloudflared tunnel run --token-file ...`; never put raw token text in a unit file, shell history, logs, or report.
- Compare tunnel UUID metadata without printing tokens before creating another connector. Keep existing app connectors untouched; use a separate systemd user service if the supplied token belongs to another tunnel.
- Connector registration proves only connector connectivity. Cloudflare dashboard must also have a public hostname route. With host-level cloudflared, route to `http://127.0.0.1:<host-port>` when the app is loopback-bound. If cloudflared shares a Docker network, route to service name/container port.
- Verify configured route, public DNS, and an external HTTP(S) request before claiming the app is online. If dashboard ingress isn't accessible, stop at verified local app + active connector and state that public routing remains unconfigured.
- Before publishing apps that accept faces, camera frames, health/patient data, or uploads, explain sensitive input handling and authentication status. Non-persistent processing is still exposure. If user explicitly authorizes a public demo, proceed without inventing protections; suggest Cloudflare Access for private use.

## Case-specific notes (AIRS demo)

- If a VM lacks `nvidia-smi` and Docker returns `could not select device driver ... [[gpu]]`, use an explicit CPU variant only after removing `onnxruntime-gpu` from dependency installation and installing CPU `onnxruntime`.
- Keep app bound to loopback and route only the intended hostname through a distinct connector.
- AIRS local `/api/health` returned 200 with `CPUExecutionProvider` and its container was healthy; this did not prove the public hostname/DNS route existed.
- Browser-session data does not mean frames never leave the browser: backend face inference receives frames transiently. An unauthenticated public route can expose processing endpoints.

## Report each status separately

State whether archive inspected, staged, Compose validated, image built, container running/healthy, health endpoint verified, GPU available, connector active, public hostname configured, and public DNS/HTTP tested. Omit every tunnel-token value.