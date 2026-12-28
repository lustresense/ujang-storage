# AI Warmup & Model Preloading in Web Applications

## Problem
In AI-powered web applications featuring client-side perception (e.g. MediaPipe WASM, WebGL/WebGPU) and server-side ML models (e.g. ONNX Runtime with CUDA/TensorRT), user-perceived latency during initial user interaction is dominated by cold-start penalties:
1. **Client-side WASM/Model Downloads:** Libraries such as `@mediapipe/tasks-vision` load WASM runtimes (~10MB) and task models (`face_landmarker.task`, ~30MB) from CDNs. If initialized only when the user enters the verification/camera page, the page stalls for 2-4 seconds with "Menyiapkan..." or blank video states.
2. **Server-side CUDA Lazy Initialization:** Frameworks often defer ONNX inference session memory allocation or cuBLAS/cuDNN kernel compiling until the very first request arrives. The first real inference request suffers a 500-1000ms delay.

## Pattern: Ceremony-Time Warmup
Take advantage of unavoidable introductory steps to parallelize cold-starts:
- **Splash / Progress Loaders:** Many applications feature an intentional 1-2 second loading animation (e.g. 00% to 100% progress bar).
- **Consent / Disclaimer Screens:** Users take 2-5 seconds reading and checking agreement terms before clicking enter.

### Implementation Checklist
1. **Client Preloading:**
   - Expose a `preloadMediaPipe()` function that starts importing the vision module, fetching the wasm root, and calling `createFromOptions` in the background during page `boot()`.
   - When the user transitions to the camera page, check if the preloaded instance is already resolved. If ready, attach directly without waiting for a fresh network roundtrip.
2. **Backend Warmup Route:**
   - Expose a lightweight `/api/warmup` endpoint.
   - On application startup or when pinged by the frontend during the loader animation, execute a single dummy forward pass with a blank/zero tensor matching the input shape (e.g. `np.zeros((640, 640, 3), dtype=np.uint8)`).
   - This forces ONNX Runtime to initialize the CUDA execution provider, compile execution graphs, and allocate scratch VRAM before any real user payload arrives.
3. **Graceful Fallback:**
   - If preloading fails due to network issues, fall back to on-demand initialization with visible retry cues rather than crashing or freezing the app.
