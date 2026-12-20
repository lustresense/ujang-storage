# WSL2 Playwright Headless Browser Execution Quirks

## 1. Problem: Windows Browser via WSL Interop Fails
When Playwright running in Node.js on WSL attempts to launch the Windows Edge/Chrome executable (`/mnt/c/.../msedge.exe`):
1. **Remote Debugging Pipe Failure**:
   ```
   [ERROR:chrome_main_delegate.cc] Remote debugging pipe file descriptors are not open.
   ```
   Playwright by default uses `--remote-debugging-pipe` (pipes 3 & 4), which do NOT cross the WSL interop boundary into Windows processes.
2. **ProcessSingleton Profile Lock**:
   ```
   [ERROR:process_singleton_win.cc:732] Lock file can not be created! Error code: 32
   ```
   If Edge/Chrome is already running on the Windows host, launching another instance without an isolated `--user-data-dir` hits profile lock collisions.

## 2. Solution: Run Native Linux Chromium Inside WSL
Rather than bridging to Windows `.exe`, run native Linux Chromium from the Playwright cache (`~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome`).

### Required System Dependencies (Ubuntu 24.04+ / Resolute / Noble)
Playwright's bundled Linux Chromium requires native libraries often absent on minimal WSL images:
```bash
# If running as root or via Windows host:
wsl -u root -e apt-get update
wsl -u root -e apt-get install -y libnspr4 libnss3 libasound2t64 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libpango-1.0-0 libcairo2
```

### Verification
```bash
/home/user_06/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome --version
# Output: Google Chrome for Testing 156.0.8078.4
```

### Invocation in E2E scripts
Point `executablePath` directly to the Linux binary:
```bash
EDGE_PATH="/home/user_06/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome" node e2e/run.mjs
```
