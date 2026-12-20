# NOW: Khatmine
Terakhir Diperbarui: 2026-12-06 09:40 WIB
Sesi Aktif: PRJ8-S14 (20261112_052523_c9ebee88)
Mandat: V3 Clean Consolidation, Versioned Prototypes, Security Audit & Versioned Brand Kit v0.1.0 (STATUS: MERGED TO origin/main `d177748` / LIVE SERVICE UNTOUCHED)
Repo Live (untouched): /home/user_06/projects/khatmine (WSL, user_06@10.252.173.211:2222, commit `8aef520` lokal + `research/` untracked, service port 4321 & API 4000 active)
Worktree Clean V3: /home/user_06/projects/khatmine-v3-clean (branch `refactor/v3-clean-arch` di `37608fc`, synced to `origin/can`)
Remote: https://github.com/lustresense/khatmine.app (PRIVATE)
Branch `can`: `37608fc` (`brand-kit/` versioned `v0.0.1/` + `v0.1.0/` Soft Glass Green + `README.md` + `CHANGELOG.md`, CI `47599332441` success)
Branch `main`: `d177748` (`Merge can into main`, parent `06a9894` + `37608fc`, tree `7fd27606` identik dengan `can`, 0 diff)
Live Tunnel: https://khatmine.lustresense.me/

## Status Operasional Terbaru (2026-12-06)
- **Versioned Brand Kit (`brand-kit/`):**
  - `brand-kit/README.md` (latest pointer `v0.1.0`, token ref dari `tokens/tokens.css`, tabel overview versi, aturan bump patch/minor/major, checklist agent).
  - `brand-kit/CHANGELOG.md` (riwayat lengkap `v0.1.0` Soft Glass Green + `v0.0.1` Brand Kit v1).
  - `brand-kit/v0.0.1/` (aset awal v1 dipindah dari root `brand-kit/` lewat `git mv`) & `brand-kit/v0.1.0/` (`BRAND-GUIDE.md`, `tokens/tokens.css`, `fonts/`, `ui-kit/ui-kit.html`, `khatmine-landing.html`, PNG previews; 41 relative asset/CSS links verified resolve).
- **Versioned Prototypes Folder (`prototypes/`, `file://`-ready):**
  - `prototypes/README.md` (latest pointer `v0.0.1`, tabel overview versi, aturan bump patch/minor/major, checklist agent).
  - `prototypes/CHANGELOG.md` (riwayat lengkap dimulai dari `v0.0.1`).
  - `prototypes/v0.0.1/` (rebuildable via `bun scripts/build-html-mpa.ts --version vX.Y.Z`; terverifikasi langsung `file://.../prototypes/v0.0.1/index.html` di Chromium).
- **Non-Visual DoD Security & Architecture Audit (`docs/security/security-critics.md`):**
  - Terbit dan ter-push di `origin/can` (`6ff9294`): mencatat **14 temuan terverifikasi** (`SEC-01` CRITICAL live `AUTH_MODE=mock` bypass + wildcard binding `*:4000`/`0.0.0.0:4321`; `SEC-02..05` HIGH; `ARC-01..03` HIGH; `SUP-01` HIGH 60 CVEs; `REL-01..03`, `OPS-01` MEDIUM; `GOV-01` LOW) lengkap dengan P0-P2 roadmap.
- **Multi-Page HTML Folder di Repo (`html/`, `file://`-ready, zip `3.0M`):**
  - Dibangun lewat `scripts/build-html-mpa.ts` dengan classic IIFE `<script defer>` per halaman (`dashboard.js`, `kitab.js`, `quran.js`, dll) + shared `assets/quran-data.js` (`4.0M`) + `fonts/` (`1.2M`) — langsung jalan double-click `index.html` (`file://`) tanpa server Python/Node.
  - Terverifikasi di headless Chromium langsung via `file:///home/user_06/projects/khatmine-v3-clean/html/index.html` vs live `http://127.0.0.1:4321/`: `h1` identik (`Assalamualaikum, Udin`), 4 tab navigasi identik (`./dashboard.html`, `./schedule.html`, `./kitab.html`, `./prayer.html`), klik ke `kitab.html` parity karakter-per-karakter dengan live `/kitab`, `quran.html` render Arab RTL + font lokal `UthmanicHafs`/`AmiriQuran` loaded via `file://`, seluruh 11 halaman load dengan `0` pageerrors & `0` failedFileReqs.
- **HTML 1 Zip Exports (read-only dari live client):** `/home/user_06/projects/backups/khatmine-export-20261205/`
  - `khatmine-app-static-dist.zip` (`1,980,203` bytes, 11 entries dari `apps/client/dist/`)
  - `khatmine-app-standalone-html.zip` (`2,119,148` bytes, 1 file `index.html` `6,095,441` bytes dengan `HashRouter`, IIFE JS, CSS, dan 6 font lokal base64 inlined)
- **Legacy Archive:** `/home/user_06/projects/backups/khatmine-legacy-20261205/khatmine-legacy-archive.tar.gz` (`482,664,974` bytes / `461M`, `4,012` entries, `gzip -t` exit 0)
- **Konsolidasi Arsitektur V3 di worktree `/home/user_06/projects/khatmine-v3-clean` (`refactor/v3-clean-arch` `12bf34c`):**
  - `khatmine-automation/` -> `automation/` (`templates/` + `.gitignore` untuk `node_modules/` & `outputs/`, hapus 2.843 file `node_modules` dari Git, `render.js` & `customize-template.js` updated & syntax-checked).
  - `khatmine-data/` -> `data/github/quran-json` (`6523a9ad`) & `data/github/adhan-js` (`e779a32a`), update `.gitmodules`, `packages/domain/src/quran/{loader.ts,waqf.test.ts}`, dan `data/` manifests/READMEs.
  - Hapus folder legacy/clutter (`khatmine/`, `khatmine-datascrapping/`, `proto/`, `debug*.ts`, `plan.md`, `KHATMINE-*.md`, `README-upstream-main.md`, shell transisi lama di `apps/client/src/`).
  - **`apps/api/` 0 bytes diff** (`git diff can -- apps/api` kosong); live `khatmine-web.service`, `cloudflared-khatmine.service`, `/healthz`, dan `/api/catalog` tetap aktif tanpa gangguan.
  - **Verifikasi penuh pasca-commit `12bf34c`:** `version:check` (0.0.8-alpha), `check:mushaf-ui` (17/17 PASS), `typecheck`, `test:domain` (50/50), `bun test packages/contracts` (10/10), `test:api` (131/131), `check:data-boundary`, `build:site`, `build:client` semuanya exit 0.
- Mandat `m20261112-053907-73dd` tuntas: 4/4 task Dalang selesai dan verified exit 0.
- Audit & perbaikan live browser Playwright viewport mobile (390x844) terbukti via screenshot visual:
  1. **IntroLoader Lockout**: `sessionStorage` guard (`khatmine_intro_done`) dan safety timer 2s mencegah splash lockout berulang saat navigasi atau refresh.
  2. **Global Dock Overlay**: `.app-shell` diberi `padding-bottom: calc(124px + env(safe-area-inset-bottom, 0px)) !important`, mencegah bottom dock menutupi CTA "Buka mushaf" dan navigasi jadwal saat di-scroll.
  3. **Dashboard Hero Button Optical Parity**: Tombol "Jadwal" di hero card memiliki hairline outline pill (`border: 1px solid rgba(0,0,0,0.2)`, `border-radius: 999px`) sejajar dengan "Lanjut membaca".
  4. **Schedule 3-Segment Pagination**: Kontrol navigasi 3-segment (`<`, `Hari 1 dari 30`, `>`) tampil presisi, simetris, zero-wrap, tidak terpotong dock.
  5. **Tipografi & Unicode Escapes**: Pembersihan raw unicode escape literal JSX (`\u2019`, `\u0633`, `\u2705`) di ReaderPage, PrayerPage, dan PrayerTrackerCard.
  6. **AyahActionSheet & Ikon**: Menambahkan SVG path untuk `volume-2`, `volume-x`, dan `share-2` di Icon component; marker ayat single-ring rapi.
  7. **Prayer Toggle Geometry**: Memaksakan `border-radius: 999px !important` pada container `.prayer-toggle` dan tombol tab Salat/Kiblat.
  8. **QuickSettingsDrawer Contrast**: Tombol "Sedekah kolak" pill 999px dengan `color: var(--text, #1E2B22)` dan border outline hijau tua kontras tinggi di atas latar krem.
- Vite build selesai exit 0 (`npm run build` di `apps/client`).
- Web service `khatmine-web.service` aktif dan melayani dist terbaru via Bun di port 4321.
- Cloudflare Tunnel aktif di https://khatmine.lustresense.me/.
- Git commit riwayat perbaikan: `8b84452`..`2f9e5e1` di branch `can`.
