# Replacing a Docker app from an uploaded ZIP

Use this workflow when a user uploads a revised application archive and asks to replace the server deployment.

1. Inspect before extraction: list archive members, check ZIP integrity, reject absolute/traversal paths and symlinks, inspect README/deployment docs/Compose/Dockerfile/env examples, and validate any SHA256 manifest. Do not execute archive scripts on the host.
2. Stage the new version in a fresh sibling directory under the deployment root. Keep the old service running while reviewing the new version, validating Compose config, and building the image. Generate a cryptographically random app secret in a private `.env` file with mode `0600`; never use an example/default secret or print it.
3. Check host GPU and Docker GPU support separately (`nvidia-smi`, then a `docker run --gpus all ... nvidia-smi` probe). If unavailable, assess a compatible CPU configuration; bind to loopback and apply explicit CPU, memory, and PID limits. State that CPU deployment changes performance/runtime, not the model's claimed provider.
4. If both versions need the same host port, only stop the old container after the new image has built and its configuration is ready. Remove old container, project directory, cached ZIP, and named volume only when the user explicitly requested deletion. A named volume may hold databases or model data; verify its exact name and scope before deletion.
5. Start the replacement and verify container health, local UI and health endpoints, model/engine status endpoint, restart policy, effective port binding, mounted volume persistence, and actual runtime resource use. A generic health endpoint alone may not verify model initialization.
6. Tunnel connector startup is not hostname routing. Confirm the connector's live logs show the intended public hostname and local service, then resolve the hostname and request the public health/model/UI endpoints. For a distinct named tunnel, use a separate systemd connector and a `0600` token file; never alter an existing tunnel service or print tokens. Treat a token pasted into chat as exposed and recommend rotation after setup.
7. Public exhibition mode can expose unauthenticated admin actions and biometric/PII APIs. State this clearly, verify the intended hostname/port, and avoid real personal data. Follow explicit user authorization for public exposure.
8. Distinguish deleting a downloaded attachment cache from deleting the original chat attachment/message. Never claim the platform message is deleted unless a platform action confirms it.

## Proven AIRS v6→v7 notes

- v7 uses Flask/SQLite server-side patient + embedding data, with a 300-second TTL; `EXHIBITION_MODE=1` bypasses admin login.
- A CPU deployment on a GPU-less host used a named runtime/model volume. The app's `/health` returned 200 while InsightFace initialized lazily; the model endpoint `/api/engine/status` triggered/confirmed actual `buffalo_l` loading and returned CPU provider.
- Cloudflare tunnel ingress was confirmed only after connector log reported `hostname: airs-demo.lustresense.me` mapped to `http://127.0.0.1:8081`, and public HTTPS health plus engine-status requests returned 200.
- Cloudflare token is a credential; store it outside the project, file mode 0600, use systemd with `--token-file`, redact all reports/log excerpts.
- Telegram attachment message could not be deleted with local file operations; only its cached local copy is within host file-system scope.
