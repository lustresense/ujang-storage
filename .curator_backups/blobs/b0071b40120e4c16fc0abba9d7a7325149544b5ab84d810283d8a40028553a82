# 9Router v0.5.109: Web Provider Executors & Browser Pool

## Overview
9Router v0.5.109 introduced native Web Provider Executors (`chatgpt-web`, `deepseek-web`, `gemini-web`, `muse-web`, `uc-web`) categorized under `category: "webCookie"`.

## Architecture & Authentication
- **Authentication**: Uses raw session tokens/cookies, not standard API keys or OAuth credentials.
  - `chatgpt-web` (`cg`): Accepts `__Secure-next-auth.session-token` or Playwright `storageState` JSON.
  - `deepseek-web` (`ds-web`): Accepts `userToken` from chat.deepseek.com `localStorage`.
- **Browser Pool Engine (`browserPool`)**:
  - Headless background runtime engine located in `open-sse`.
  - Supports stealth browser drivers: `obscura` -> `cloakbrowser` -> `playwright-core` (Chromium).
  - Automatically provisions cleanroom browser contexts (`chatgpt-web-cleanroom:<hash>`) with injected storage states.
  - Automatically evicts idle contexts after 10 minutes (600s) of inactivity.
  - Browser pool is disabled if `NINEROUTER_BROWSER_POOL=off`.

## Usage
Add as a new provider under **Dashboard -> Providers -> Add New Provider**, select the corresponding Web provider, paste the required session cookie/token, and save. Models can then be targeted via standard completions: e.g. `chatgpt-web/gpt-5-6`, `deepseek-web/deepseek-v4-pro`.
