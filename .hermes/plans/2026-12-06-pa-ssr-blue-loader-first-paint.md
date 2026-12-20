# Plan: Eliminasi Flash Dotted-Paper Sebelum DreamLoader (SSR First-Paint Biru Instan)

**Status:** PLANNED (Belum dieksekusi; PA repo read-only)  
**Target:** Sketchbook Universe (`frontend/implementation`)  
**Dibuat:** 2026-12-06 WIB (dari audit rekaman `video_8fc75940b76a.mp4` + `R83SketchbookShell.tsx` & `out/index.html`)

## 1. Masalah & Bukti Nyata
- **Gejala di video (`00:00`–`00:02`):** Saat refresh atau cold load di koneksi lambat/laggy, layar menampilkan background kertas titik krem (`#fffaf0` + dot-grid `22px`) kosong selama 2–3 detik, baru pada `00:03` mendadak berubah ke langit biru `DreamLoader` (`0%`).
- **Akar Masalah di Kode (`src/app/R83SketchbookShell.tsx:214-237` & `out/index.html`):**
  - Saat static export SSR (`hydrated === false`), `R83SketchbookShell` merender `<div data-variant="page" class="r83-shell-root r83-screen-frame r83-screen-frame--paper"></div>` dengan children `null`.
  - Akibatnya HTML statis selalu melukis kertas dotted kosong sambil menunggu seluruh bundle JS Next.js terunduh dan `useEffect(() => setHydrated(true))` jalan; barulah `DreamLoader` (langit biru + Momo) ter-mount.

## 2. Rancangan Perbaikan (Pre-Hydration Sky + Loader Shell)
1. **Default Pre-Hydration Shell Berwarna Biru Langit (`DreamLoader` First-Paint):**
   - Pada `R83SketchbookShell` saat `!hydrated` (SSR HTML statis): ganti `data-variant="page"` / `r83-screen-frame--paper` menjadi shell pre-hydration berlatar langit biru identik dengan `.dream-sky` (`radial-gradient(circle at 50% 24%, #b9d7e5 0%, #a8c8d8 58%, #95b9cc 100%)` + subtle dot/border ala `DreamLoader.css`) khusus untuk route entry (`/`, `/load`) vs route lain bila perlu.
2. **Pre-Hydration Static Loader Markup (Opsional / Ideal):**
   - Render shell visual `DreamLoader` statis (langit biru, awan CSS murni, placeholder bar `0%` / "Menyiapkan dunia Sketchbook...") pada state `!hydrated` langsung ke dalam `out/index.html` & `out/load.html`, memakai class CSS yang tidak memicu React hydration mismatch (mis. sibling/placeholder hingga `hydrated === true` atau konsisten SSR-Client match).
   - Pastikan rute non-entry (mis. `/canvas1`, `/level1` saat reload langsung tanpa reset) dicek apakah memang redirect ke `/load` di `useR83AppState`: jika memang selalu masuk `/load` dulu saat session cold/reset, SSR shell biru aman dipakai di root HTML.
3. **Inline Critical CSS untuk `.dream-sky` di `app/layout.tsx` (Opsional anti-FOUC total):**
   - Pastikan gradient langit biru tetap langsung terpaint bahkan sebelum CSS chunk eksternal selesai dimuat (`style` minimal di shell root atau critical rule di CSS utama yang dimuat paling awal).
4. **Handoff mulus ke `DreamLoader` Live:**
   - Saat JS selesai hidrasi dan `hydrated` berubah `true`, transisi dari shell statis biru ke `DreamLoader` interaktif (Momo SVG + progres unduh MediaPipe/WASM + input nama) terjadi tanpa kedipan putih/krem sama sekali.

## 3. Verifikasi Rencana Saat Eksekusi Nanti
- Uji di Chromium Playwright dengan **Network Throttling (`Slow 3G`)** atau delay chunk JS buatan:
  - Ambil screenshot pada `t = 50ms`, `200ms`, `500ms` sebelum `domcontentloaded`/hydration selesai: warna dominan frame 1 wajib **biru langit `#a8c8d8` + indikator loader** (`0%` cream dots flash).
  - Cek `0` hydration warning/error React di console.
  - Uji `npm run build` (`out/index.html`) dan cek `0` regresi di tes `R83`.
