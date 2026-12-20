# fovene-moments-astro — Project Setup via SSH

## Project location
```
/home/user_06/projects/fovene-moments-astro/
```
Astro static site + Node API demo (port 4321 + 4322)

## Stack
- Astro v5.18.2 (static output, `npm run dev:web`)
- Node API server (`server/index.js` on port 4322)
- Combined dev: `npm run dev` spawns both via `scripts/dev.mjs`

## SSH workflow for dev server

### Start dev server (background, survives SSH disconnect)
```bash
ssh -i ~/.ssh/id_ed25519_ujang_wsl -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=8 -p 2222 user_06@10.252.173.211 '
  pkill -f "astro dev" 2>/dev/null; sleep 2
  export PATH="/home/user_06/.nvm/versions/node/v20.20.2/bin:$PATH"
  cd /home/user_06/projects/fovene-moments-astro
  nohup npm run dev > /tmp/fovene-dev.log 2>&1 & echo $!
'
```

### Check logs
```bash
ssh ... 'cat /tmp/fovene-dev.log'
```

### Kill cleanly
```bash
ssh ... 'pkill -f "astro dev" 2>/dev/null; pkill -f "node server/index.js" 2>/dev/null; sleep 2'
```

## Common issues & fixes

| Issue | Fix |
|-------|-----|
| `npm: command not found` | Prepend `export PATH="/home/user_06/.nvm/versions/node/v20.20.2/bin:$PATH"` |
| Port 4321 in use | Kill old Astro process first (`pkill -f "astro dev"`) |
| Port 4322 in use | Kill old Node API (`pkill -f "node server/index.js"`) |
| `astro.config.mjs` syntax error | Use double quotes in import, not single quotes: `import { defineConfig } from "astro/config";` |
| Vite proxy not working | Ensure `vite.server.proxy` in astro.config.mjs targets `http://127.0.0.1:4322` |

## Vite proxy for single-domain API
```js
// astro.config.mjs
vite: {
  server: {
    proxy: {
      "/api": { target: "http://127.0.0.1:4322", changeOrigin: true }
    }
  }
}
```

Allows `https://moments.lustresense.me/api/*` via Cloudflare tunnel → Vite dev → API port 4322.

## Git status
- Initialized locally: `git init`, commit `fc8019f`
- Remote: `https://github.com/lustresense/m0ments`
- Pushed with `--force` (overwrote remote `096aa2f`)