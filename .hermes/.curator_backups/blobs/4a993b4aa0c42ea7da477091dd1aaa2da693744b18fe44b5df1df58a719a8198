# REA Website Scenario Capture and Script Export

Validated with REA 6.8.0 on remote WSL (Ubuntu 26.04) running Chromium (Playwright cache) via SSH.

## Prerequisites and Remote SSH Environment
When invoking REA over non-interactive SSH (`ssh ... 'command'`), Node may not be in standard system PATH if installed via NVM/FNM:
```bash
# Required PATH prefix in remote commands
export PATH=/home/user_06/.nvm/versions/node/v22.23.4/bin:$PATH
REA=/home/user_06/projects/external/rea-runtime/node_modules/.bin/rea
```

Chromium binary location in Playwright cache:
`/home/user_06/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome`

## 1. Declarative Browser Scenario Capture
Create a declarative scenario JSON (`scenario.json`):
```json
{
  "browser": {
    "mode": "launch",
    "executable_path": "/home/user_06/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome"
  },
  "start_url": { "url": "https://example.com/target" },
  "actions": [
    { "step_id": "wait_load", "action": "wait_for_timeout", "duration_ms": 5000 }
  ],
  "capture": {
    "at_end": ["url", "screenshot", "dom"],
    "events": ["network", "console", "page-errors"],
    "network": {
      "request_body": true,
      "response_body": true,
      "header_values": true
    }
  }
}
```

Execute capture:
```bash
$REA capture-browser-scenario scenario.json --format json > capture.json
```
Output yields Evidence JSON containing steps, network transactions, DOM, console events, and Playwright response-body bytes.

## 2. Retained Website Script Export
Extract all client scripts (e.g., Nuxt, Webpack, Vite bundles) retained during the scenario:
```bash
$REA export-web-scripts capture.json /absolute/path/to/exported_scripts
```
Output:
- `files/origins/<origin_hash>/_nuxt/*.js`: Clean exported JavaScript modules organized by origin and path.
- `manifest.json`: Manifest recording SHA-256 digests, transaction IDs, URL mappings, and extraction status.

## 3. Analysis & Endpoint Extraction
Once exported, scripts can be analyzed statically:
- Locate router/page definitions (`pages/`, `_nuxt/*.js`).
- Search for API client base URLs and endpoints (`grep -rn "baseURL" files/`).
- Trace Vuex/Pinia state stores and mutation handlers.
- Identify asset storage paths (CDNs, file naming conventions).
