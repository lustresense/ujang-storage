# Public Demo Containers: Deployment and GPU Maintenance Notes

## Cloudflare named tunnel and app exposure

- A connector token only attaches `cloudflared` to a named tunnel. It does **not** publish an application by itself.
- In Zero Trust, add a Public Hostname ingress for the chosen domain/subdomain and map it to the host-local service, e.g. `http://127.0.0.1:<port>`.
- Keep the container port bound to `127.0.0.1` and have the tunnel target that local binding. Verify both local health and the exact public hostname after ingress propagation.
- Use a separate systemd user service and distinct credential file per tunnel. Secret token file mode must be `0600`; do not echo it in command lines, logs, or reports.

## Browser camera regression check for public demos

For a browser-delivered camera app, request the default camera directly before attempting device selection:

```js
await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
```

Privacy-oriented browsers can return redacted/unstable IDs from `enumerateDevices()` before permission is granted. Reusing a pre-permission ID with `deviceId: { exact: ... }` can fail even when a usable camera exists. Only enumerate/select an explicit device after access is already granted and only when device selection is actually needed.

Surface DOMException names in user-readable text, especially `NotAllowedError`, `NotFoundError`, `NotReadableError`, `OverconstrainedError`, and `SecurityError`. Verify the deployed static asset over the public origin after a rebuild; checking only the source tree is insufficient.

## GPU migration on a remote VM

Treat NVIDIA driver changes as a maintenance operation with a strict reboot gate:

1. Confirm the PCI device and its current kernel driver (`lspci -nnk`); do not assume that installing `nvidia-smi`/`nvidia-utils` makes a GPU usable.
2. Run `ubuntu-drivers devices` or `ubuntu-drivers list --gpgpu` and use the Ubuntu-recommended proprietary package. Never use a random NVIDIA `.run` installer.
3. Install the driver only after the user authorizes the maintenance window. Then **stop** and request explicit reboot approval.
4. After reboot, verify `nvidia-smi` reports the expected GPU and VRAM before installing/configuring NVIDIA Container Toolkit.
5. Configure Docker with `nvidia-ctk runtime configure --runtime=docker`, restart Docker, then verify a `--gpus all` container sees the GPU before modifying the application image.
6. Only then migrate ONNX Runtime to the requested GPU build and configure `CUDAExecutionProvider` with `CPUExecutionProvider` fallback. Verify providers *inside the running app container* and verify actual model initialization uses CUDA.
7. Preserve application recognition constants and algorithmic behavior during this infrastructure migration. Establish/retain a CPU baseline, then profile capture, upload, decode, inference, comparison/voting, database, and total latency after GPU enablement.
