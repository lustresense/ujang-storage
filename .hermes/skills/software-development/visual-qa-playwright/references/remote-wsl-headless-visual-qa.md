# Remote WSL Headless Visual QA Pattern

Use when performing visual verification and screenshot audits of web applications running on a remote WSL PC from a headless VM over SSH.

## Workflow

1. **Verify Headless Chromium**:
   Check if Chromium is pre-cached on WSL:
   ```bash
   ls ~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome
   ```

2. **Serve Application Locally on WSL**:
   Build production bundle and run preview:
   ```bash
   export NVM_DIR="$HOME/.nvm" && [ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"
   npm run build
   nohup npx vite preview --host 127.0.0.1 --port 1420 > /tmp/vite_preview.log 2>&1 &
   ```

3. **Drive Browser via Playwright-Core**:
   Run a standalone node script on WSL using `playwright-core` and the cached Chrome binary:
   ```javascript
   const { chromium } = require("playwright-core");
   const browser = await chromium.launch({
     executablePath: "/home/user_06/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome",
     headless: true,
     args: ["--no-sandbox", "--disable-gpu"]
   });
   const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
   await page.goto("http://127.0.0.1:1420/");
   await page.screenshot({ path: "artifacts/ui-v3-parity/react-home.png" });
   ```

4. **Sync Screenshots to VM Cache**:
   Never place screenshots directly in `$HOME` (VM workspace hygiene). Copy to `~/.hermes/cache/screenshots/<topic>/`:
   ```bash
   mkdir -p ~/.hermes/cache/screenshots/ui-v3-parity/
   scp -P 2222 user_06@10.252.173.211:.../artifacts/*.png ~/.hermes/cache/screenshots/ui-v3-parity/
   ```

5. **Visual Audit via Multimodal Model**:
   Always use `ag/gemini-3.8-flash-high` for visual inspection:
   Call `vision_analyze` on reference prototype vs React build to verify parity across tabs, cards, and modal states.
