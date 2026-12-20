# Low-Light Computer Vision & WebAssembly Cold-Start Optimization

Architecture and implementation patterns for real-time in-browser computer vision (MediaPipe, hand tracking, pose detection) under challenging illumination and startup constraints.

---

## 1. Client-Side vs Server-Side Vision Architecture

When designing real-time interactive applications (e.g. NUI games, gesture-controlled canvases):

### Why Real-Time Video Must NOT Be Streamed to Server:
1. **Network Round-Trip Latency:**
   - Real-time gesture interaction requires 30–60 FPS (16–33 ms budget per frame).
   - Uplink video streaming + server inference + downlink coordinates introduces 80–180 ms round-trip latency, causing severe cursor lag and breaking user agency.
2. **School / Mobile Bandwidth Saturation:**
   - A single 30 FPS webcam stream consumes 1.0–2.5 Mbps upstream.
   - A classroom of 30 concurrent students requires 30–75 Mbps continuous uplink, invariably collapsing standard institutional Wi-Fi networks.
3. **Server Compute Bottleneck:**
   - Concurrent video decoding and tensor inference for dozens of continuous streams saturates server GPUs/CPUs.
4. **Architectural Rule:**
   - **Computer vision & interactive tracking MUST execute entirely client-side (in-browser via WASM / WebGPU).**
   - The backend server should only receive discrete, synchronous REST payloads (e.g. completed stroke vectors, level results, telemetry batches).

---

## 2. Eliminating Browser WASM & Model Cold-Start Lag

Users often report that webcam applications "lag or freeze on camera start". This is caused by cold-start initialization, not real-time tracking overhead.

### Root Causes of Startup Freeze:
- Downloading large binary assets on camera toggle (`vision_wasm_internal.wasm` ~9.4 MB, `hand_landmarker.task` ~7.8 MB).
- WebAssembly module compilation and WebGL/WebGPU context initialization occurring on the React main thread simultaneously with video stream negotiation.

### Three-Step Cold-Start Elimination Pattern:
1. **Background Preload on Application Entry:**
   - Initiate WASM and model asset fetching during initial splash screens, book-flip animations, or onboarding dialogs before the user reaches the active camera screen.
   - Use a Web Worker or non-blocking async initializer so UI animations remain smooth.
2. **Single-Frame Dummy Warm-Up:**
   - Immediately after model compilation completes, feed a single 1x1 or blank canvas frame into `detectForVideo(dummyCanvas, performance.now())`.
   - This pre-warms the internal GPU pipeline and memory allocations, eliminating first-frame jank.
3. **Input Stream Resolution Optimization:**
   - Restrict `getUserMedia` constraints to `width: { ideal: 640 }, height: { ideal: 480 }` (or `480x360`).
   - Landmark models operate internally on downscaled inputs (e.g. 256x256). Streaming at 1080p wastes memory, heats device GPUs, and increases per-frame latency with zero tracking accuracy gain.

---

## 3. Low-Light Hand Tracking Enhancement (Standard RGB Webcams)

Standard webcams without active infrared sensors (e.g. Leap Motion) struggle under poor lighting (< 50 lux) due to high sensor noise and low edge contrast between fingers and background.

### Strategy 1: WebGL CLAHE Preprocessing (Zero Added Latency)
- Redirect video frames to an offscreen `<canvas>` before calling `detectForVideo()`.
- Execute a WebGL fragment shader for **Contrast Limited Adaptive Histogram Equalization (CLAHE)** or adaptive gamma correction:
  ```ts
  // Intercept video frame via offscreen canvas with shader enhancement
  enhancedContext.drawImage(videoElement, 0, 0);
  // Feed enhanced canvas directly into MediaPipe
  handLandmarker.detectForVideo(enhancedCanvas, performance.now());
  ```
- Sharpens finger edges and joint contours without amplifying global high-frequency noise.

### Strategy 2: Neural Low-Light Enhancement (Zero-DCE++ via WebGPU)
- Zero-Reference Deep Curve Estimation (Zero-DCE++) is an ultra-lightweight neural network (~10k parameters, < 1 MB ONNX model).
- Runs in 3–5 ms in-browser via `onnxruntime-web` (WebGPU). Dynamically estimates light enhancement curves for underexposed areas without overexposing brighter skin highlights.

### Strategy 3: Screen Fill-Light (Adaptive Hardware Trick)
- Calculate average frame luminance (luma) from sampled canvas pixels.
- If luma drops below threshold ($L < 40$), dynamically activate an on-screen white border / bright background on the student's display.
- The laptop monitor acts as an impromptu ring light, illuminating the student's hands directly in front of the screen.

### Academic / Governance Defense:
When a project title or research scope is locked to "MediaPipe", maintaining academic compliance while solving low-light failure is achieved by framing the solution as an **Adaptive Preprocessing Pipeline**:
> *"The tracking engine remains strictly MediaPipe Hands. To resolve ambient illumination variance in real-world classrooms, an adaptive image enhancement stage pre-normalizes edge contrast before hand landmark inference."*
