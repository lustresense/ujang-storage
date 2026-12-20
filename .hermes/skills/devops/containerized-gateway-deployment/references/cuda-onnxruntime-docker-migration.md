# CUDA ONNX Runtime Migration & Missing Dynamic Shared Libraries in Docker

## Context & Symptoms
When migrating an ONNX Runtime service (e.g., InsightFace, embedding models, CV models) from CPU to GPU inside a lightweight Docker base image (e.g. `python:3.11-slim` or Debian/Ubuntu slim):
- Installing `onnxruntime-gpu` and running `ort.get_available_providers()` may report `['CUDAExecutionProvider', 'CPUExecutionProvider']`.
- However, when the inference session actually initializes on CUDA, ONNX Runtime dynamically loads provider libraries via `dlopen`.
- If CUDA 12 shared libraries are not present in the container system path, `TryGetProviderInfo_CUDA` fails:
  ```text
  [E:onnxruntime:Default, provider_bridge_ort.cc:1992 TryGetProviderInfo_CUDA] FAIL : Failed to load library libonnxruntime_providers_cuda.so with error: libcublasLt.so.12: cannot open shared object file: No such file or directory
  Applied providers: ['CPUExecutionProvider']
  ```
- The application silently falls back to CPU without crashing, completely defeating GPU acceleration while remaining unnoticed unless logs are inspected.

---

## Root Cause
`onnxruntime-gpu` Linux wheels link against CUDA 12 shared objects:
- `libcublasLt.so.12`
- `libcublas.so.12`
- `libcudnn.so.9`
- `libcurand.so.10`
- `libcufft.so.11`
- `libcudart.so.12`

Minimal Python base images do not include full CUDA development environments or cuDNN libraries.

---

## Verified Solution Pattern

### 1. PyPI NVIDIA Runtime Packages
Add the official NVIDIA CUDA 12 runtime wheels to `requirements.txt`:
```text
onnxruntime-gpu==1.19.2
nvidia-cuda-runtime-cu12
nvidia-cublas-cu12
nvidia-cudnn-cu12
nvidia-curand-cu12
nvidia-cufft-cu12
```

### 2. Dynamic Linker Registration in `entrypoint.sh`
Python wheels place shared libraries in `/usr/local/lib/python3*/site-packages/nvidia/*/lib/`. The default dynamic linker cache does not search these directories. Register them before launching the service:

```bash
# Register NVIDIA CUDA pip libraries in dynamic linker if present
python3 -c '
import glob, subprocess
paths = glob.glob("/usr/local/lib/python3*/site-packages/nvidia/*/lib")
if paths:
    with open("/etc/ld.so.conf.d/nvidia.conf", "w") as f:
        f.write("\n".join(paths) + "\n")
    subprocess.run(["ldconfig"])
' 2>/dev/null || true
```

### 3. Docker Compose GPU Reservation
In `docker-compose.yml`, grant container access to the host GPU:
```yaml
services:
  app:
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: all
              capabilities: [gpu]
```

---

## Verification Checklist
1. **Dynamic Linker Resolution**:
   Run `ldd` on the provider library inside the container:
   ```bash
   docker exec <container> ldd /usr/local/lib/python3.11/site-packages/onnxruntime/capi/libonnxruntime_providers_cuda.so
   ```
   Ensure zero `not found` symbols.
2. **Provider Availability**:
   ```bash
   docker exec <container> python -c "import onnxruntime as ort; print(ort.get_available_providers())"
   ```
   Must contain `'CUDAExecutionProvider'`.
3. **Engine Startup Logs**:
   Trigger model load and verify:
   ```text
   Applied providers: ['CUDAExecutionProvider', 'CPUExecutionProvider']
   ```
   Ensure no `FAIL : Failed to load library` errors appear.
4. **Host VRAM Consumption**:
   Run `nvidia-smi` on the host to confirm the container's python process has allocated VRAM.
