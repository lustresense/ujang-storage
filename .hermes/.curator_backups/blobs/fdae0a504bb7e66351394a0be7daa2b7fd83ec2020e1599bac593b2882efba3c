# Windows Desktop Duplication & Softbuffer Liquid Glass REA

Techniques extracted from Lumabar v1.2.17 for real-time background glass refraction on Windows.

## Win32 APIs & Architecture
- **Desktop Duplication API (`IDXGIOutputDuplication`):** Captures desktop surface behind the dock window at display refresh rate.
- **`softbuffer` crate:** Provides direct CPU framebuffer presentation without heavy GPU context overhead.
- **Resting state optimization:** When background frame CRC does not change, frame capture sleeps (`glass_backdrop_can_sleep`).
