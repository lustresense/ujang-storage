# Khatmine Astro Project (WSL) — Session Notes

## Project Path
`/home/user_06/projects/khatmine-astrojs/khatmine-astrojs`

## Key Files Modified
- `src/layouts/BaseLayout.astro` — Server-rendered splash + inline GSAP animation
- `src/shared/components/ui/IntroLoader.tsx` — React hydration handshake only
- `proto/khatmine_dynamic_hybrid_loader.html` — Reference template (not found in this session)

## Dev Server
```bash
cd /home/user_06/projects/khatmine-astrojs/khatmine-astrojs
export PATH=/home/user_06/.nvm/versions/node/v20.20.2/bin:$PATH
npm run dev -- --host 0.0.0.0 --port 4321
```

## Cloudflare Tunnel
- Tunnel name: `khatmine-tunnel`
- Tunnel ID: `bc0d5e0d-673d-49cc-b5b9-538779ddada6`
- Config: `~/.cloudflared/config.yml` → `service: http://localhost:4321`
- Edge URL: `https://c69aacfd-9dcf-4481-9c90-469e76ab5d65.cfargotunnel.com/`
- DNS: `khatmine.lustresense.me` → CNAME to tunnel (added via `cloudflared tunnel route dns -f`)
- **DNS propagasi pending** — masih resolve ke Vercel A records (`104.21.13.131`, `172.67.132.213`)

## Animation Verification (Playwright)
Frame sequence verified on local dev server:
- T=300ms: 3 loading dots pulse staggered
- T=1300ms: Dots flying to letter positions
- T=2500ms: Letter reveal (write-on RTL via clip-path)
- T=3700ms: Full logo assembled (3 diamonds + crescent)
- T=5700ms: Fade out complete, landing page visible

## Remaining
- Wait for DNS propagation to complete
- Production `khatmine.lustresense.me` will then serve from tunnel origin (WSL dev server)