# Khatmine Rearchitecture & Brand Kit Integration (2026-11-15)

## Session Summary
- **Trigger**: Owner requested audit of redundant folders and extraction of brand-kit zip
- **Key Finding**: 5 overlapping data folders (`data/`, `khatmine-data/`, `khatmine-datascrapping/`, `khatmine/`, `khatmine-automation/`)
- **Resolution**: Consolidation plan documented, brand-kit extracted and committed to `brand-kit/` at repo root

## Brand Kit Contents
Extracted from `khatmine-brand-kit (1).zip`:
```
brand-kit/
├── BACA-DULU.txt           # Palette & usage notes
├── khatmine-landing.html   # Landing page with new logo + both mascots
├── logo/                   # 7 SVG variants (icon/cream/dark/green, mono light/dark, color on dark/light)
├── mascot-hijabi/          # Complete SVG + 12 parts (layered, 300x360 canvas)
├── mascot-male/            # Complete SVG + 17 parts (layered, 300x360 canvas)
├── png/                    # Exported PNGs (maskot 1440px, logo 1600px, icon 1024px)
└── preview-sheet.svg       # Visual summary of all assets
```

## Palette (from BACA-DULU.txt)
- Ink: `#1E2B22`
- Krem: `#F1F3DC`
- Hijau: `#3E7A47`
- Akses Oranye: `#E8873A`

## Git Status
- Commit: `c19bb71` — `feat(brand): add brand-kit assets (logo, mascot, palet, landing HTML)`
- 50 files, 1284 insertions
- Push blocked: WSL missing SSH key / GitHub PAT

## Consolidation Plan (Owner Review Required)
| Folder | Status | Action |
|--------|--------|--------|
| `khatmine/` | Legacy Astro 5 + React 19 | **DELETE** |
| `khatmine-automation/` | Old Ollama/SVG tooling | **DELETE** |
| `khatmine-data/` | `adhan-js/`, `quran-json/` | **MOVE to `data/`**, then delete |
| `khatmine-datascrapping/` | `azkar/`, `mushaf/`, `docs/` | **MOVE to `data/`**, then delete |
| `data/` | New scaffold from rearchitecture | **KEEP** as consolidation target |

## Rearchitecture Changes (from AI via GitHub)
New structure added in `origin/can`:
- `apps/site/` — Astro static site
- `packages/contracts/`, `packages/platform/`
- `docs/architecture/` — STACK_AND_BOUNDARIES, CLIENT_FEATURE_MAP, VERSIONING
- `scripts/version.ts`, `scripts/check-mushaf-ui.ts`
- Version bump to `0.0.8-alpha`

## Live Deployment
- Build: `npm --prefix apps/client run build` ✓ (Vite 6.4.4, 1701 modules)
- Service: `khatmine-web.service` restart ✓ (Bun on port 4321)
- Tunnel: `https://khatmine.lustresense.me/` HTTP/2 200 ✓
- Test gates: API 131 pass, Domain 50 pass, Typecheck exit 0