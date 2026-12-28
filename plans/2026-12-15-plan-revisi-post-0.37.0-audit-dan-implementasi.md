# Audit Mendalam & Blueprint Implementasi Revisi Post-`0.37.0-alpha` (`rev-from0.37.0.pdf`)

- **Tanggal Audit & Plan:** 2026-12-15
- **Baseline Repo Saat Ini:** `/home/user_06/projects/sketchbook-dev-main-20261126` (branch `main`, commit `3cc676b`, versi `0.37.0-alpha`, identik dengan `origin/main`)
- **Target Versi Implementasi Berikutnya:** `0.38.0-alpha` (deploy & verifikasi penuh di `https://dev.momominum.tech` lebih dulu, push ke `origin/main` hanya setelah dicek & diizinkan Owner)
- **Sumber Revisi Owner:** `rev-from0.37.0.pdf` (3 halaman, 6 masalah inti)
- **Status Eksekusi Saat Ini:** **MURNI AUDIT & PLAN (0 baris kode diubah)** - siap dieksekusi langsung setelah Owner switch model ke Hydrogen.

---

## Daftar Isi

1. [Ringkasan Eksekutif: 6 Masalah Inti & Akar Penyebab di Kode (`FAKTA`)](#1-ringkasan-eksekutif-6-masalah-inti--akar-penyebab-di-kode-fakta)
1B. [HARDCODED STYLE LOCK & CSS CASCADE CONTRACT (Wajib Patuh 1:1 - Anti-Drift Visual)](#1b-hardcoded-style-lock--css-cascade-contract-wajib-patuh-11---anti-drift-visual)
2. [Workstream 1: Rekonsiliasi Penuh Kalimat & Narasi Momo End-to-End](#2-workstream-1-rekonsiliasi-penuh-kalimat--narasi-momo-end-to-end)
3. [Workstream 2: Redesign 3 Kartu Tutorial ke Wireframe `Paket 5` (`1.80:1` Max Stage Space)](#3-workstream-2-redesign-3-kartu-tutorial-ke-wireframe-paket-5-1801-max-stage-space)
4. [Workstream 3: Responsivitas Penuh Desktop & Tablet (`768px` - `2560px`, Non-HP)](#4-workstream-3-responsivitas-penuh-desktop--tablet-768px---2560px-non-hp)
5. [Workstream 4: Fix Permanen Bug Opacity Bubble Momo di `/canvas1..3`](#5-workstream-4-fix-permanen-bug-opacity-bubble-momo-di-canvas13)
6. [Workstream 5: Transisi Seamless `Level -> Langit -> Canvas` & Eliminasi Animasi "Ngeframe" (60/120 FPS)](#6-workstream-5-transisi-seamless-level---langit---canvas--eliminasi-animasi-ngeframe-60120-fps)
7. [Workstream 6: Momo Interaktif Lintas Layar + `Obstacle-Aware Safe Flight Solver` (0% Menutup Objek)](#7-workstream-6-momo-interaktif-lintas-layar--obstacle-aware-safe-flight-solver-0-menutup-objek)
8. [Urutan Eksekusi Step-by-Step untuk Hydrogen / GPT (Anti-Konflik & Anti-OOM)](#8-urutan-eksekusi-step-by-step-untuk-hydrogen-anti-konflik--anti-oom)
9. [Gerbang Verifikasi Wajib (Unit Test, Style-Lock DOM Gate, Multi-Viewport E2E, Frame-Time Audit)](#9-gerbang-verifikasi-wajib-unit-test-multi-viewport-chromium-e2e-frame-time-audit)

---

## 1. Ringkasan Eksekutif: 6 Masalah Inti & Akar Penyebab di Kode (`FAKTA`)

| No | Keluhan di `rev-from0.37.0.pdf` | File & Baris Sumber Masalah (`3cc676b`) | Akar Penyebab Teknis (`FAKTA` Terbukti) |
|---|---|---|---|
| **1** | **Momo kenalan dua kali** di `/onboarding/card` (`"Aku Momo! Sini aku tunjukin..."`) padahal sudah kenalan di awal | `src/domain/copy/cover.ts:62,74`, `src/domain/copy/tutorial.ts:74-77,93`, `src/app/hooks/useR83AppState.ts:50` | Di Cover fase `intro` (`cover.ts:74`), Momo **sudah** memperkenalkan diri (`"Hai, <Nama>! Aku Momo..."` + `"Aku barusan menemukan Thinman"`). Saat masuk `/onboarding/card`, `tutorial.ts:75-77` kembali mengucapkan `"Aku Momo!"` dan di Kartu 1 kembali mengulang `"Kenalin, ini Thinman!"`. Selain itu `studentName` hanya disimpan di React memory (`useR83AppState.ts:50`), tidak disimpan di `sessionStorage`, sehingga hilang bila reload/navigasi langsung. Ditemukan juga sisa tanda kurung `()` yang melanggar `DECISIONS.md` di `levels.ts:49`, `CanvasScreen.tsx:35`, `nui.ts:14`, dan `R83SketchbookShell.tsx:87`. |
| **2** | **3 kartu tutorial diminta mengikuti wireframe baru Owner (`Paket 5`)** dengan proporsi seragam | `src/features/tutorial/{TutorialScreen,CardWalk,CardSafeDanger,CardCanvasTools,TutorialThumbRing}.tsx`, `tutorial-machine.ts:72-97`, `tutorial-animations.ts`, `tutorial.css` | Kode saat ini masih memakai brosur lipat-dua (`.tut-back` daun hijau lebar di kiri + `.tut-play` di kanan) dan chip benda berkotak tebal di Kartu 2 (`tutorial.css:622-629`). Pengukuran piksel wireframe Owner (`Paket 5 - Header Ultra-Tipis + Tombol Pojok Bawah`) menunjukkan 3 kartu lanskap tunggal berasio identik **`1.80 : 1` (`9 : 5`)**, header hijau tipis **`15.5%`** di atas, kapsul indikator mengambang di tengah batas header, panggung penuh **`84.5%`**, daftar 20 benda Kartu 2 berupa teks inline dipisah titik `·` (bukan chip tombol), dan tombol kapsul ringkas di pojok kanan bawah. |
| **3** | **Tampilan `/levels` (dan layar lain) berantakan di device selain monitor utama Owner**; wajib responsif untuk semua Desktop & Tablet (non-HP) | `src/features/level-select/ribbon-layout.ts:64-70`, `LevelSelectScreen.tsx:26`, `level-select.css:25-60`, `src/features/world/world.css:7-12`, `src/features/canvas/canvas.css:124,163` | **Smoking gun utama di `ribbon-layout.ts:67`:** rumus tinggi pita `Math.min(clamp(vh * 0.58, 290, 470), vh - 450)` memotong `450px` penuh dari `vh`! Di laptop `1366x768` (`vh=668`), Windows scaling 125%/150% (`1536x756` / `1280x616`), dan iPad landscape (`1024x768`), `vh - 450` jatuh ke `166..306px`, memaksa pita menciut ke batas minimum kerdil **`100x250px`** (bantet & teks tercekik). Ditambah `SPIRAL_RING_COUNT = 28` di-hardcode statis (`LevelSelectScreen.tsx:26`), serta di `world.css:8` `.stage[data-l="1"] .world { width: 100vw }` membuat bagian atas panggung `16:9` terpotong `108px` pada laptop yang viewport-nya lebih lebar dari `16:9` akibat tab bar browser. |
| **4** | **Opacity bubble Momo kecil/pudar saat di `/canvas1`** | `src/features/shared/R83Bubble.tsx:168-177` | Saat `.r83-bubble` pertama muncul (`first = true`), GSAP menjalankan `fromTo(el, { opacity: 0 }, { opacity: 1, duration: 0.4 })`. Begitu `activeText` atau `alertActive` berubah sebelum `400ms` selesai (mis. rekomendasi awal berganti ke `cue`, user mulai menggambar, atau alert tangan berkedip), effect berjalan ulang dengan `first = false`, memanggil **`gsap.killTweensOf([el, txt])`** yang menghentikan `el.style.opacity` di tengah jalan (`~0.42`), lalu cabang `else` **hanya menganimasikan `txt`** tanpa pernah mengembalikan `el` ke `opacity: 1`! Inline `style="opacity: 0.42"` menimpa CSS `.is-visible { opacity: 1 }` sepanjang sesi kanvas (terbukti Momo di sebelahnya tetap `opacity: 1`). |
| **5** | **Transisi Level -> Canvas patah ("berubah tiba-tiba di awan") & beberapa animasi masih "ngeframe"** | `useRibbonAnimations.ts:145`, `useIntroTimeline.ts:133,146-147`, `WorldScreen.tsx:136-137`, `world.css:104-110`, `R83Bubble.tsx:98-110,140-148`, `MomoStage.tsx:105-123`, `momo-engine.ts:348`, `112-r83-paper.css:705,739` | **Transisi patah:** (a) `/levels` -> `/level1` langsung unmount hard-cut di `t=0.5s`; (b) saat `setPhase("rise")`, CSS `.intro-near { opacity: 1 }` menyala instan di `t=0.00s` padahal tween GSAP baru mulai di `t=0.36s` (3 awan besar nongol diam 360ms lalu loncat ke `y=-220`), dan hanya bergerak sampai `y=+260` (masih nyangkut di tengah layar persis foto Hal. 3 PDF!) sebelum hard-cut ke `/canvas1`. **Animasi ngeframe (5 sumber terbukti):** (1) `createPlacementThrottle` bocor setiap frame saat Momo terbang karena `pose.x/y` masuk `signature`, memicu **3x forced synchronous reflow** (`style.width` -> `offsetWidth` -> `offsetHeight`) + mutasi `left/top` **60x/detik**; (2) `MomoStage.stepGaze` memanggil `getBoundingClientRect()` + **`setGaze` React re-render 60x/detik**; (3) `MomoEngine.step` memanggil `getBoundingClientRect()` 60x/detik; (4) double `filter: drop-shadow(...)` pada `.r83-momo` & `.bm-shape` me-raster ulang Gaussian blur setiap mutasi atribut SVG (60fps); (5) `.intro-dim` menganimasikan full-screen `radial-gradient` via CSS var tiap frame (full CPU paint). |
| **6** | **Secara keseluruhan Momo kurang interaktif terbang ke mana saja, dan kalau terbang dilarang keras menutupi objek** | `src/features/shared/{MomoStage,bubble-placement}.ts`, `TutorialScreen`, `LevelSelectScreen`, `CanvasScreen`, `WorldScreen` | Saat ini Momo terpaku di 1 anchor statis di `/levels` (`strip`), `/canvas*` (`corner`), dan `/level*` (`corner`), sementara `flyToPoint` hanya menge-clamp batas layar (`14px`) tanpa pernah memeriksa tabrakan bounding-box `[Momo + Bubble]` terhadap kartu, kanvas/goresan aktif, toolbar, pita level, Thinman, atau D-pad. |

---

## 1B. HARDCODED STYLE LOCK & CSS CASCADE CONTRACT (Wajib Patuh 1:1 - Anti-Drift Visual)

> **PERINGATAN KERAS UNTUK MODEL EKSEKUTOR (HYDROGEN / GPT / APAPUN):**
> Codebase *Sketchbook Universe* (`[data-ui="r83"]`) memiliki **2 lapisan CSS historis** yang saling menimpa:
> 1. `app/styles/111-r83-tokens.css` (warisan `bold.css` Neobrutalist lama: border hitam `2.5px-4px`, offset shadow `4px 4px 0 #111`, dan font display kartun `Bowlby One` dengan `!important` pada `h1, h2, h3`).
> 2. `app/styles/112-r83-paper.css` (**sumber kebenaran visual aktif: Polo Factory R8.3**: tanpa border hitam tebal, bayangan kertas hangat `--lc-sh` / `--lc-sh-sm`, permukaan kertas `#fffaf0` + grain `PaperOverlay`, dan tipografi bersih `Hanken Grotesk 800`).
>
> **DILARANG KERAS mengimprovisasi warna, font, border, radius, ikon, atau shadow di luar kontrak hardcode di bawah ini.** Salin persis token, selector, struktur JSX, dan patch CSS yang sudah dikunci pada bagian ini!

### 1B.1. Token Desain R8.3 Polo Factory & Palet Hex Terkunci (Hasil Sampling Piksel 1:1 Wireframe Owner)

Seluruh komponen baru/editan **WAJIB** menggunakan nilai eksak pada tabel ini:

| Elemen UI | Token / Nilai CSS Eksak (Terkunci) | Hex Terukur (`p1_wireframe_full.png` & `112-r83-paper.css`) | Aturan Keras |
|---|---|---|---|
| **Font Seluruh UI, Judul Kartu, Pill, Pita Level, & Bubble** | `font-family: var(--font-body)` (`'Hanken Grotesk'`) | Bobot: Judul kartu `800`, Pill/CTA `800` (locked `700`), Daftar 20 benda `700`, Bubble `600` (`strong` `700`), Angka pita `.bm-number` `800` | **JANGAN PERNAH** memakai `var(--font-head)` (`Bowlby One`) pada judul kartu `.tut-hdr__title`, pill, pita `/levels`, atau tombol! `Bowlby One` hanya tetap di `#cover-hero` & `.tut-front__number` (sampul kartu tertutup). |
| **Latar Halaman Buku (`[data-variant="page"]`)** | `var(--nb-paper)` + radial dot-grid `22px 22px` + `.r83-paper-overlay` | `#fffaf0` + titik `rgba(49, 45, 38, 0.20)` | Jangan diubah; tetap diatur oleh `112-r83-paper.css:907-925`. |
| **Bayangan Kartu Utama (`.tut-face`, `.r83-bubble`, `.fc`)** | `box-shadow: var(--lc-sh)` | `0 1px 2px rgba(55, 31, 13, .10), 0 12px 24px -12px rgba(55, 31, 13, .34)` | **0 hard-offset shadow hitam!** Border luar kartu `1px solid rgba(55, 31, 13, 0.10)` atau `border-color: transparent`, `border-radius: 18px`. |
| **Bayangan Kapsul Kecil (`.tut-mid-pill`, `.tut-cta-pill`, `.bm-badge`)** | `box-shadow: var(--lc-sh-sm)` | `0 1px 2px rgba(55, 31, 13, .10), 0 7px 14px -9px rgba(55, 31, 13, .32)` | Hangat cokelat-kertas, bukan `rgba(0,0,0,...)` abu-abu dingin. |
| **Header Kartu `Paket 5` (`.tut-hdr`)** | `background: var(--nb-leaf)` | `#c8d9a4`, teks `#111111` (`var(--nb-ink)`), tinggi `15.5%` tinggi kartu | Rata kiri-kanan, tanpa garis border hitam di bawahnya. |
| **3 Indikator Step Header (`.tut-steps i`)** | Selesai: `var(--nb-green)` (`18x8px`) \| Aktif: `var(--nb-orange)` (`24x8px`) \| Belum: `var(--lc-pill)` (`18x8px`) | Selesai `#4a8c1f` \| Aktif `#ef7a37` \| Belum `#ffffff` | Kapsul `border-radius: 999px`, `box-shadow: none` untuk `.is-done` & `.is-now`. |
| **Center Floating Pill (`.tut-mid-pill`)** | `background: var(--lc-pill)`; `border: 1px solid rgba(55, 31, 13, 0.08)`; `box-shadow: var(--lc-sh-sm)` | `#ffffff`, titik oranye `#ef7a37`, titik hijau `#4a8c1f`, teks `#111111` | `border-radius: 999px`, tepat menunggangi garis bawah `.tut-hdr` (`top: var(--tut-hdr-h); transform: translate(-50%, -50%)`). |
| **Panggung Dalam Kartu 1 & Kartu 3 (`.tut-back`)** | `--tut-stage-bg: #f6f1e4` | `#f6f1e4` (krem hangat polos, **TANPA dot-grid**) | Jangan pakai putih `#ffffff` dingin dan jangan pakai dot-grid `22px`. |
| **Kolom Kiri Kartu 2 (`Aman`, `.tut-zone--safe`)** | `--tut-safe-bg: #e7f0d6` | `#e7f0d6` | Pemisah tengah ke kolom kanan: `border-right: 1.5px solid #1d1d1b` (lurus bersih, hapus `.tut-tear` zigzag!). |
| **Kolom Kanan Kartu 2 (`Sobek`, `.tut-zone--danger`)** | `--tut-danger-bg: #f8dfca` | `#f8dfca` | 3 segitiga duri putih `#fffaf0` ber-stroke `#111111` `2.4px` di atas garis tanah hitam. |
| **Footer Bawah Kartu 2 (`.tut-zone--neutral`)** | `--tut-footer-bg: #f5f0e2`; `border-top: 1px solid rgba(55, 31, 13, 0.14)` | `#f5f0e2` | Bukan `border-top: 2.5px dashed`! Satu baris tipis rapi `justify-content: space-between`. |
| **Badge `Hiasan` di Kartu 2** | `background: #a6c0d6`; `color: var(--nb-ink)`; `border-radius: 999px` | `#a6c0d6` (varian `var(--nb-sky)`), teks `#111111` bold `800` | Flat pill murni (`border: 0; box-shadow: none; padding: 4px 12px`). |
| **Kertas Gambar Dalam Kartu 3 (`.tut-draw__paper`)** | `background: var(--nb-paper)`; `border: 1.5px solid rgba(55, 31, 13, 0.14)`; `border-radius: 14px` | `#fffaf0`, `box-shadow: none`, **TANPA dot-grid** | Wajib hapus `.tut-draw__paper` dari daftar dot-grid `!important` di `112-r83-paper.css:913`! |
| **Pil Toolbar Kanan Kartu 3 (`.tut-draw .tut-tools`)** | `background: var(--nb-leaf)`; `border-radius: 16px`; `box-shadow: none` | `#c8d9a4`; tombol aktif (`Pensil`/`Hapus`): `background: var(--nb-orange)` (`#ef7a37`), `color: var(--nb-paper)` (`#fffaf0`), `border-radius: 12px` | Di Kartu 3 ikon `.g` disembunyikan (`display: none`) agar 100% identik wireframe (`Pensil`, `Hapus`, `Mundur`, `Maju`, `Bersih`) & muat di semua laptop; di `/canvas1..3` ikon `OwnerIcon` + `Bersihkan` tetap utuh! |
| **Tombol Pojok Kanan Bawah (`.tut-cta-pill`)** | **Terkunci (`Coba dulu, ya`):** `background: #ffffff; color: #3d4532; border: 1.5px solid rgba(74, 140, 31, 0.28)`<br>**Terbuka (`Lanjut` / `Pilih level`):** `background: var(--nb-leaf); color: var(--nb-ink); border: 1.5px solid rgba(55, 31, 13, 0.10)` | Terkunci `#ffffff` teks `#3d4532` \| Terbuka `#c8d9a4` teks `#111111` | `border-radius: 999px; box-shadow: var(--lc-sh-sm); text-transform: none`. **DILARANG memakai `.nb-btn`!** |

---

### 1B.2. 10 Larangan Keras Anti-Slop & Anti-Drift Visual (`HARD FORBIDDEN`)

Eksekutor dianggap **GAGAL** bila melanggar satu saja dari 10 larangan ini:
1. **DILARANG** memakai border hitam tebal Neobrutalist (`border: 2px/3px/4px solid #111`) atau bayangan blok hitam (`box-shadow: 4px 4px 0 #111` / `8px 8px 0 #111`) pada kartu, pill, daftar benda, toolbar, maupun bubble.
2. **DILARANG** memasang class `.nb-btn` pada tombol kartu tutorial (`Coba dulu, ya`, `Lanjut`, `Pilih level`), karena `112-r83-paper.css:25-54` memaksa `text-transform: uppercase` dan menyuntikkan lingkaran panah hitam `↗` (`\2197`) lewat `.nb-btn::after`.
3. **DILARANG** memakai bayangan abu-abu generik Tailwind/SaaS (`rgba(0,0,0,0.1)`), ring biru fokus default browser, gradien neon, atau `backdrop-filter: blur(...)`.
4. **DILARANG** membiarkan `<h2>` di kartu tutorial terkena aturan `[data-ui="r83"] h2 { font-family: var(--font-head) !important }` (`Bowlby One`). Wajib daftarkan `[data-ui="r83"] .tut-hdr__title` di `112-r83-paper.css:588`!
5. **DILARANG** menulis selector CSS apa pun di `src/features/tutorial/tutorial.css` tanpa awalan `[data-ui="r83"]` (ada unit test penjaga di `tests/features/tutorial/tutorial-screen.test.tsx:585-587`).
6. **DILARANG** membungkus 20 nama benda di Kartu 2 dengan kotak/chip kapsul ber-border. Wajib berupa teks inline bersih dipisah titik tengah ` · ` via CSS `li + li::before { content: " \00b7 "; }`.
7. **DILARANG** menambah library ikon baru (Lucide, Heroicons, FontAwesome), karakter dekoratif aneh, atau emoji. Gunakan hanya `OwnerIcon`, `LegacyGlyph`, panah `←` / `→` di `.tut-mid-pill`, dan SVG panggung terkunci di bawah.
8. **DILARANG** merusak atau menghapus kontrak NUI & `data-testid` yang diuji Vitest: `r83-tutorial-screen`, `r83-tut-card-0..2`, `r83-tut-thumb`, class `tut-thumb--locked`, `SVGCircleElement` `fillRef` pada `useNuiTarget`, `r83-tut-walk`, `r83-tut-safety`, `r83-tut-objects-solid`, `r83-tut-objects-danger`, `r83-tut-objects-neutral`, `.tut-objects__item` (tepat 20 elemen), `r83-tut-draw`, `r83-tut-canvas`, `r83-tut-toolbar`, `r83-tool-*`, dan `.tut-tool__tick`.
9. **DILARANG** mengubah visual `CoverScreen` (`#gate`), `DreamLoader`, `EndingScreen`, atau `Toolbar` di `/canvas1..3` di luar item responsif & copy yang ditetapkan di plan ini.
10. **DILARANG** menaruh tanda kurung `()` atau em-dash di string teks UI siswa mana pun.

---

### 1B.3. Peta 7 Jebakan CSS Cascade & Patch Hardcode Eksak di `app/styles/`

Karena Next.js dapat memuat chunk CSS komponen (`tutorial.css`, `level-select.css`) setelah `app/styles/111..114.css`, proyek ini memakai pola:
- Aturan dasar di `tutorial.css` yang dioverride Polo Factory dibungkus `[data-ui="r83"] :where(...)` (specificity `0,1,0`).
- Override Polo Factory di `app/styles/112-r83-paper.css` memakai `[data-ui="r83"] .nama-class` (specificity `0,2,0`) sehingga **selalu menang**.

Berikut **7 jebakan CSS nyata di kode saat ini (`3cc676b`)** beserta **patch wajibnya**:

| Jebakan | File & Baris Saat Ini | Apa yang Akan Rusak Kalau Tidak Di-patch | Patch Wajib (Hardcoded) |
|---|---|---|---|
| **Trap 1: Hijack Font `<h2>` ke `Bowlby One`** | `111-r83-tokens.css:198-217` vs `112-r83-paper.css:587-596` | `<h2 class="tut-hdr__title">` berubah jadi font blok kartun tebal `Bowlby One`! | Tambahkan `[data-ui="r83"] .tut-hdr__title,` ke daftar penyelamat `Hanken Grotesk 800` di `112-r83-paper.css:588` (dan beri class `tut-hdr__title guide-title` pada `<h2>`). |
| **Trap 2: Sudut Kanan `.tut-back` Kotak `0px`** | `112-r83-paper.css:784-798` | `[data-ui="r83"] .tut-back { border-radius: 20px 0 0 20px; }` membuat sisi kanan kartu `Paket 5` lancip kotak `0px`! | Ubah `112-r83-paper.css:784-798` menjadi `border-radius: 18px;` penuh pada `.tut-face` & `.tut-back`. |
| **Trap 3: Dot-Grid `22px !important` Masuk ke Kanvas Kartu 3** | `112-r83-paper.css:800-804` & `907-918` | `.tut-draw__paper` dipaksa punya dot-grid `22px !important` + `box-shadow: var(--lc-sh-sm)`, bertabrakan dengan wireframe Kartu 3 yang murni kertas krem `#fffaf0` ber-border halus! | Hapus baris `[data-ui="r83"] .tut-draw__paper,` dari `112-r83-paper.css:913`, dan ubah `112-r83-paper.css:800-804` menjadi `background-color: var(--nb-paper); border: 1.5px solid rgba(55, 31, 13, 0.14); box-shadow: none;`. |
| **Trap 4: `.tut-tools` Radius `30px` + Teks Gelap di Tombol Aktif** | `112-r83-paper.css:311-333` | `.tut-tools` memakai `border-radius: 30px; box-shadow: var(--lc-sh)` dan `.nb-tool.is-active` tetap teks hitam `#111`, padahal di wireframe Kartu 3 pil toolbar flat `border-radius: 16px` dan tombol aktif `Pensil` berteks putih `#fffaf0`! | Pisahkan `.tut-tools` dari `.nb-toolbar` di `112-r83-paper.css:311-333` khusus radius/shadow (`border-radius: 16px; box-shadow: none;`) dan beri `[data-ui="r83"] .tut-tools .nb-tool.is-active { color: var(--nb-paper); }`. |
| **Trap 5: Overflow Vertikal 5 Alat Kartu 3 di Laptop** | `113-r83-nui.css:550-558` | `.tut-draw .tut-tools .nb-tool { min-height: 54px; width: 62px; }` membutuhkan minimal `310px`, sehingga **jebol/terpotong di laptop `1280x616` & `1366x668`** (`stageH ≈ 250-290px`)! | Ubah `113-r83-nui.css:550-558` menjadi `gap: 4px; padding: 6px;` dan `.nb-tool { flex: 1 1 0; min-height: 0; width: clamp(56px, calc(var(--card-w, 680px) * 0.092), 68px); }`. |
| **Trap 6: Angka Sampul Tertutup `1 2 3` Jebol di Kartu Lanskap `1.80:1`** | `tutorial.css:77,89,110` | `font-size: calc(var(--gw) * 0.66)` & `width: 44%` dihitung dari kartu potret sempit; pada kartu lanskap `1.80:1` (`720x400`), `720 * 0.66 = 475px > 400px`! | Semua ukuran elemen `.tut-front` wajib dihitung dari **`var(--card-h)`** (`font-size: calc(var(--card-h) * 0.50)`, `.tut-front__done` `width: calc(var(--card-h) * 0.16)`, `.is-done .tut-front__done` `width: calc(var(--card-h) * 0.36)`). |
| **Trap 7: Unit Test Statis CSS Cascade `tutorial-screen.test.tsx`** | `tests/features/tutorial/tutorial-screen.test.tsx:265, 585-635` | Baris `597-600` masih meng-assert string bifold lama `border-radius: 20px 0 0 20px;` & `.tut-play`, dan baris `265` meng-assert `"Bersihkan"` di toolbar tutorial. | Update assertion statis di `tutorial-screen.test.tsx:265, 595-635` agar menguji kontrak `Paket 5` (`border-radius: 18px;`, `.tut-hdr__title`, `"Bersih"` di varian `tutorial`, sementara `"Bersihkan"` di `canvas-screen.test.tsx:154` tetap utuh!). |

#### Blok Patch Hardcode `app/styles/112-r83-paper.css` (Terapkan Persis):
```css
/* 1. Di sekitar baris 311-333: pisahkan radius/shadow .tut-tools dari .nb-toolbar */
[data-ui="r83"] .nb-toolbar {
  background: var(--nb-leaf);
  border-color: transparent;
  border-radius: 30px;
  box-shadow: var(--lc-sh);
}

[data-ui="r83"] .tut-tools {
  background: var(--nb-leaf);
  border-color: transparent;
  border-radius: 16px;
  box-shadow: none;
}

[data-ui="r83"] .tut-tools .nb-tool {
  border-radius: 12px;
}

[data-ui="r83"] .tut-tools .nb-tool.is-active {
  background: var(--nb-orange);
  color: var(--nb-paper);
}

/* 2. Di sekitar baris 587-596: tambahkan .tut-hdr__title agar TIDAK kena Bowlby One */
[data-ui="r83"] .k-title,
[data-ui="r83"] .guide-title,
[data-ui="r83"] .tut-hdr__title,
[data-ui="r83"] .g-head b,
[data-ui="r83"] .ending-recap__chapter,
[data-ui="r83"] .sticker .lab,
[data-ui="r83"] .rc-title {
  font-family: var(--font-body) !important;
  font-weight: 800 !important;
  letter-spacing: -.01em !important;
}

/* 3. Di sekitar baris 717-740: ganti live blur filter .bm-shape dengan SVG shadow path ringan */
[data-ui="r83"] .bm-outer--shadow {
  display: block;
  fill: rgba(55, 31, 13, 0.16);
  stroke: none;
}

[data-ui="r83"] .bm-shape {
  filter: none;
}

/* 4. Di sekitar baris 783-805: Paket 5 single-sheet card & clean inner paper */
[data-ui="r83"] .tut-face,
[data-ui="r83"] .tut-back {
  border-color: rgba(55, 31, 13, 0.10);
  border-radius: 18px;
  box-shadow: var(--lc-sh);
}

[data-ui="r83"] .tut-draw__paper {
  border: 1.5px solid rgba(55, 31, 13, 0.14);
  border-radius: 14px;
  background-color: var(--nb-paper);
  background-image: none;
  box-shadow: none;
}

/* 5. Di sekitar baris 907-918: HAPUS [data-ui="r83"] .tut-draw__paper dari grup dot-grid 22px! */
```

#### Blok Patch Hardcode `app/styles/113-r83-nui.css` (Baris 550-558):
```css
[data-ui="r83"] .tut-draw .tut-tools {
  gap: 4px;
  padding: 6px;
}

[data-ui="r83"] .tut-draw .tut-tools .nb-tool {
  flex: 1 1 0;
  min-height: 0;
  width: clamp(56px, calc(var(--card-w, 680px) * 0.092), 68px);
  padding: 4px 6px;
}
```

---

### 1B.4. Hardcoded Copy-Pasteable JSX & CSS Blueprint (`Paket 5`)

Gunakan struktur DOM dan CSS berikut secara **literal** agar bentuk, proporsi, warna, dan seluruh `data-testid` / NUI hook cocok 100% tanpa celah:

#### A. Struktur JSX Kartu `Paket 5` di `src/features/tutorial/TutorialScreen.tsx`
```tsx
function renderMidPill(idx: 0 | 1 | 2) {
  if (idx === 0) {
    return (
      <div className="tut-mid-pill" aria-hidden="true">
        <span className="tut-mid-pill__arrow">&larr;</span>
        <span className="tut-mid-pill__dot tut-mid-pill__dot--orange" />
        <span className="tut-mid-pill__arrow">&rarr;</span>
      </div>
    );
  }
  if (idx === 1) {
    return (
      <div className="tut-mid-pill" aria-hidden="true">
        <span className="tut-mid-pill__seg">
          <span className="tut-mid-pill__dot tut-mid-pill__dot--green" />
          <b>{TUTORIAL_COPY.safeBadge}</b>
        </span>
        <span className="tut-mid-pill__sep" />
        <span className="tut-mid-pill__seg">
          <span className="tut-mid-pill__dot tut-mid-pill__dot--orange" />
          <b>{TUTORIAL_COPY.dangerBadge}</b>
        </span>
      </div>
    );
  }
  return (
    <div className="tut-mid-pill" aria-hidden="true">
      <span className="tut-mid-pill__dot tut-mid-pill__dot--orange" />
      <span className="tut-mid-pill__arrow">&rarr;</span>
    </div>
  );
}

// Di dalam cards.map((card, idx) => ...):
const cardIdx = idx as 0 | 1 | 2;
const ctaNode = (
  <TutorialThumbRing
    reading={isOpened && tl.readingCard === idx}
    unlocked={tl.unlocked[idx] ?? false}
    ctaLabel={card.cta}
    onReadComplete={() => tl.markReadDone(cardIdx)}
    onConfirm={() => tl.confirmCard(cardIdx)}
  />
);

return (
  <article
    key={card.step}
    ref={(el) => { tl.cardRefs.current[idx] = el; }}
    className={`tut-card${isOpened ? " is-open" : ""}${isDone ? " is-done" : ""}`}
    data-i={idx}
    data-testid={`r83-tut-card-${idx}`}
  >
    <div ref={(el) => { tl.flipRefs.current[idx] = el; }} className="tut-flip">
      <div className="tut-face tut-front" aria-hidden="true">
        <span className="tut-front__stitch" />
        <span className="tut-front__number">{idx + 1}</span>
        <span ref={(el) => { tl.doneBadgeRefs.current[idx] = el; }} className="tut-front__done">
          <OwnerIcon name="check" size={30} />
        </span>
      </div>

      <section
        ref={(el) => { tl.playRefs.current[idx] = el; }}
        className="tut-face tut-back"
        aria-label={card.label}
      >
        <header className="tut-hdr">
          <h2 className="tut-hdr__title guide-title">{card.title}</h2>
          <div className="tut-steps" aria-hidden="true">
            {cards.map((_, stepIdx) => (
              <i
                key={stepIdx}
                className={stepIdx < idx ? "is-done" : stepIdx === idx ? "is-now" : undefined}
              />
            ))}
          </div>
        </header>

        {renderMidPill(cardIdx)}

        <div className="tut-body">
          {isOpened && idx === 0 ? (
            <CardWalk
              active={isOpened}
              onComplete={() => tl.markPracticeDone(0)}
              onProgress={tl.handleWalkProgress}
              onJump={tl.handleWalkJump}
              ctaSlot={ctaNode}
            />
          ) : null}
          {isOpened && idx === 1 ? (
            <CardSafeDanger active={isOpened} ctaSlot={ctaNode} />
          ) : null}
          {isOpened && idx === 2 ? (
            <CardCanvasTools
              active={isOpened}
              resizeKey={tl.resizeKey}
              onComplete={() => tl.markPracticeDone(2)}
              onToolEvent={tl.handleToolEvent}
              ctaSlot={ctaNode}
            />
          ) : null}
          {!isOpened ? <div className="tut-cta-park" aria-hidden="true">{ctaNode}</div> : null}
        </div>
      </section>
    </div>
  </article>
);
```
*(Catatan penting: merender `ctaNode` tersembunyi di `.tut-cta-park` saat `!isOpened` memastikan `screen.getAllByTestId("r83-tut-thumb")` selalu menemukan ke-3 slot `[0, 1, 2]` persis seperti ekspektasi `tutorial-screen.test.tsx:188,268,482`!)*

#### B. Kapsul Pojok Bawah `TutorialThumbRing.tsx` (100% Sesuai Wireframe + 100% Kompatibel `useNuiTarget`)
```tsx
// Pertahankan props, useNuiTarget (mode: "any", fillRef, disabled: !unlocked), dan rAF CARD_READ_MS yang sama!
// Ubah markup render menjadi kapsul pojok bawah dengan ring SVG mikro/halus terikat ke fillRef:
return (
  <div className="tut-thumb-slot" data-locked={unlocked ? "false" : "true"} data-nui-off="true">
    <div
      ref={rootRef}
      className={`thumb-confirm tut-thumb tut-cta-pill${unlocked ? " is-unlocked" : " tut-thumb--locked"}`}
      role="progressbar"
      tabIndex={0}
      aria-label={unlocked ? TUTORIAL_COPY.unlockedRingAriaLabel : TUTORIAL_COPY.lockedRingAriaLabel}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={unlocked ? 0 : undefined}
      data-testid="r83-tut-thumb"
      onClick={() => {
        if (unlocked) onConfirm();
      }}
      onKeyDown={(e) => {
        if (unlocked && (e.key === "Enter" || e.key === " ")) {
          e.preventDefault();
          onConfirm();
        }
      }}
      onContextMenu={(e) => e.preventDefault()}
    >
      <svg className="tut-cta-pill__ring" viewBox="0 0 72 72" aria-hidden="true">
        <circle className="thumb-confirm__track" cx="36" cy="36" r={RING_SVG_RADIUS_PX} />
        <circle
          ref={fillRef}
          className="thumb-confirm__fill"
          cx="36"
          cy="36"
          r={RING_SVG_RADIUS_PX}
          strokeDasharray={CIRC_STR}
          strokeDashoffset={CIRC_STR}
        />
      </svg>
      <span className="tut-cta-pill__label">
        {unlocked ? ctaLabel : TUTORIAL_COPY.lockedRingLabel}
      </span>
    </div>
  </div>
);
```
*(Perhatikan: `onClick` langsung memanggil `if (unlocked) onConfirm()` baik saat kamera ON maupun mouse/tablet sehingga klik langsung di kapsul `Lanjut` / `Pilih level` juga bekerja instan selain pinch-hold `mode: "any"`! Saat `!unlocked`, `.tut-cta-pill__ring` tipis `16x16px` memperlihatkan progres baca halus di kiri teks `Coba dulu, ya`; saat `unlocked` dan user mencubit tahan, ring hijau kecil terisi mulus di samping `Lanjut` / `Pilih level`, atau bisa disembunyikan saat idle `strokeDashoffset === CIRC_STR` agar kapsul tampak 100% bersih persis wireframe!)*

#### C. Panggung Kartu 2 (`CardSafeDanger.tsx`) & Kartu 3 (`CardCanvasTools.tsx` + `Toolbar.tsx`)
- **`CardSafeDanger.tsx`:**
  - Helper `ObjectInlineRows` membagi `DRAWABLE_OBJECTS.filter((o) => o.behavior === behavior)` menjadi 2 baris seimbang untuk `solid` (`3 + 3`) dan `danger` (`4 + 4`), serta 1 baris lurus untuk `neutral` (`6`), tetap di dalam `<ul className="tut-objects__list" data-testid={`r83-tut-objects-${behavior}`}>` dengan `<li className="tut-objects__item">{o.displayName}</li>` (`data-row-break` pada item ke-4 `solid` / ke-5 `danger` bila ingin 2 baris persis wireframe!).
  - SVG Panggung Kiri (`Aman`): garis tanah hitam lurus `stroke="#111111" strokeWidth="3"` + balok cokelat `rx="4" fill="#c97e3d" stroke="#111111" strokeWidth="2.5"` + 2 tiang vertikal hitam (persis wireframe Card 2 kiri, ditambah `hopRef` Thinman kecil opsional yang diposisikan rapi di atas balok tanpa menabrak teks daftar benda).
  - SVG Panggung Kanan (`Sobek`): garis tanah hitam lurus + 3 segitiga duri tajam `fill="#fffaf0" stroke="#111111" strokeWidth="2.5"` (persis wireframe Card 2 kanan).
  - Footer `.tut-zone--neutral`:
    ```tsx
    <footer className="tut-zone--neutral" aria-label={TUTORIAL_COPY.neutralBadge}>
      <div className="tut-neutral__left">
        <span className="tut-neutral__badge">{TUTORIAL_COPY.neutralBadge}</span>
        <ObjectChips behavior="neutral" />
      </div>
      {ctaSlot}
    </footer>
    ```
- **`CardCanvasTools.tsx` & `Toolbar.tsx`:**
  - Di `Toolbar.tsx`: pada `ToolButtonContent`, tampilkan label `variant === "tutorial" && tool.id === "clear" ? "Bersih" : tool.label` (teruskan prop `variant` ke `ToolButtonContent`). Dengan begitu Kartu 3 menampilkan **`Bersih`** (persis wireframe!), sedangkan `/canvas1..3` tetap menampilkan **`Bersihkan`**!
  - Di `CardCanvasTools.tsx`:
    - Di dalam `.tut-draw__paper`, ganti isi `.tut-draw__ghost` dari ikon tangan besar menjadi lingkaran tipis `44x44px` dengan titik tengah oranye `10x10px` (`<span className="tut-draw__ghost-dot" />`) persis wireframe Card 3!
    - Render `{ctaSlot}` di pojok kanan bawah `.tut-draw__paper` (`<div className="tut-draw__cta">{ctaSlot}</div>`).

#### D. Blok CSS Terkunci `src/features/tutorial/tutorial.css` (100% Scoped `[data-ui="r83"]` & `:where(...)` Safe)
```css
[data-ui="r83"] .tut {
  --card-w: 684px;
  --card-h: 380px;
  --tut-hdr-h: 58px;
  --tut-stage-bg: #f6f1e4;
  --tut-safe-bg: #e7f0d6;
  --tut-danger-bg: #f8dfca;
  --tut-footer-bg: #f5f0e2;
  position: fixed;
  inset: 0;
  z-index: 10;
  overflow: hidden;
  color: var(--nb-ink);
  font-family: var(--font-body);
}

[data-ui="r83"] .tut-card {
  position: absolute;
  left: 50%;
  top: var(--cy, 48%);
  width: var(--card-w);
  height: var(--card-h);
  margin-left: calc(var(--card-w) / -2);
  margin-top: calc(var(--card-h) / -2);
  transform-style: preserve-3d;
  will-change: transform;
}

[data-ui="r83"] :where(.tut-face) {
  border: 1px solid rgba(55, 31, 13, 0.10);
  border-radius: 18px;
  box-shadow: var(--lc-sh);
}

[data-ui="r83"] .tut-front__number {
  position: relative;
  font-size: calc(var(--card-h) * 0.50);
  line-height: 1;
  color: var(--nb-ink);
}

[data-ui="r83"] .tut-front__done {
  width: calc(var(--card-h) * 0.16);
  aspect-ratio: 1;
}

[data-ui="r83"] .tut-card.is-done .tut-front__done {
  width: calc(var(--card-h) * 0.34);
}

[data-ui="r83"] .tut-back {
  display: flex;
  flex-direction: column;
  background: var(--tut-stage-bg);
  transform: rotateY(180deg);
}

[data-ui="r83"] :where(.tut-back) {
  border-radius: 18px;
}

[data-ui="r83"] .tut-hdr {
  flex: 0 0 var(--tut-hdr-h);
  height: var(--tut-hdr-h);
  padding: 0 clamp(18px, calc(var(--card-w) * 0.032), 26px);
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: var(--nb-leaf);
}

[data-ui="r83"] .tut-hdr__title {
  margin: 0;
  font-family: var(--font-body);
  font-weight: 800;
  font-size: clamp(16px, calc(var(--card-h) * 0.052), 22px);
  line-height: 1.15;
  letter-spacing: -0.01em;
  color: var(--nb-ink);
}

[data-ui="r83"] .tut-steps {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

[data-ui="r83"] .tut-steps i {
  display: block;
  width: 16px;
  height: 7px;
  border-radius: 999px;
}

[data-ui="r83"] :where(.tut-steps i) {
  background: var(--lc-pill);
}

[data-ui="r83"] .tut-steps i.is-now {
  width: 22px;
}

[data-ui="r83"] :where(.tut-steps i.is-now) {
  background: var(--nb-orange);
}

[data-ui="r83"] :where(.tut-steps i.is-done) {
  background: var(--nb-green);
}

[data-ui="r83"] .tut-mid-pill {
  position: absolute;
  left: 50%;
  top: var(--tut-hdr-h);
  transform: translate(-50%, -50%);
  z-index: 7;
  display: inline-flex;
  align-items: center;
  gap: 10px;
  height: clamp(26px, calc(var(--card-h) * 0.078), 32px);
  padding: 0 15px;
  border-radius: 999px;
  background: var(--lc-pill);
  border: 1px solid rgba(55, 31, 13, 0.08);
  box-shadow: var(--lc-sh-sm);
  font-family: var(--font-body);
  font-size: clamp(11.5px, calc(var(--card-h) * 0.033), 13.5px);
  font-weight: 800;
  color: var(--nb-ink);
  white-space: nowrap;
  pointer-events: none;
}

[data-ui="r83"] .tut-mid-pill__dot {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  flex: none;
}

[data-ui="r83"] .tut-mid-pill__dot--orange {
  background: var(--nb-orange);
}

[data-ui="r83"] .tut-mid-pill__dot--green {
  background: var(--nb-green);
}

[data-ui="r83"] .tut-mid-pill__seg {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

[data-ui="r83"] .tut-mid-pill__sep {
  width: 1px;
  height: 13px;
  background: rgba(55, 31, 13, 0.16);
}

[data-ui="r83"] .tut-body {
  position: relative;
  flex: 1 1 auto;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

[data-ui="r83"] .tut-cta-park {
  display: none;
}

/* Kapsul CTA Pojok Kanan Bawah */
[data-ui="r83"] .tut-cta-pill {
  display: inline-flex;
  flex-direction: row;
  align-items: center;
  justify-content: center;
  gap: 6px;
  height: clamp(28px, calc(var(--card-h) * 0.082), 34px);
  padding: 0 15px;
  border-radius: 999px;
  font-family: var(--font-body);
  font-size: clamp(11.5px, calc(var(--card-h) * 0.033), 13.5px);
  font-weight: 800;
  letter-spacing: 0;
  text-transform: none;
  background: var(--nb-leaf);
  color: var(--nb-ink);
  border: 1.5px solid rgba(55, 31, 13, 0.10);
  box-shadow: var(--lc-sh-sm);
  transition: background 0.18s ease, color 0.18s ease, transform 0.15s ease;
}

[data-ui="r83"] .tut-cta-pill.tut-thumb--locked {
  background: #ffffff;
  color: #3d4532;
  font-weight: 700;
  border-color: rgba(74, 140, 31, 0.28);
  cursor: default;
}

[data-ui="r83"] .tut-cta-pill__ring {
  width: 14px;
  height: 14px;
  flex: none;
  transform: rotate(-90deg);
}

/* Kartu 2: 2 kolom 50/50 + daftar inline titik · + footer Hiasan */
[data-ui="r83"] .tut-safety {
  flex: 1 1 auto;
  min-height: 0;
  display: grid;
  grid-template-columns: 1fr 1fr;
  grid-template-rows: minmax(0, 1fr) auto;
}

[data-ui="r83"] .tut-zone--safe {
  background: var(--tut-safe-bg);
  border-right: 1.5px solid #1d1d1b;
}

[data-ui="r83"] .tut-zone--danger {
  background: var(--tut-danger-bg);
}

[data-ui="r83"] .tut-objects__list {
  display: block;
  margin: 0;
  padding: 0;
  list-style: none;
  text-align: center;
  line-height: 1.55;
}

[data-ui="r83"] .tut-objects__item {
  display: inline;
  padding: 0;
  margin: 0;
  background: transparent;
  border: 0;
  border-radius: 0;
  box-shadow: none;
  font-family: var(--font-body);
  font-size: clamp(11px, calc(var(--card-h) * 0.032), 13.5px);
  font-weight: 700;
  color: var(--nb-ink);
}

[data-ui="r83"] .tut-objects__item + .tut-objects__item::before {
  content: " \00b7 ";
  font-weight: 700;
  color: rgba(17, 17, 17, 0.55);
}

[data-ui="r83"] .tut-zone--neutral {
  grid-column: 1 / -1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  height: clamp(42px, calc(var(--card-h) * 0.132), 52px);
  padding: 0 16px;
  background: var(--tut-footer-bg);
  border-top: 1px solid rgba(55, 31, 13, 0.14);
}

[data-ui="r83"] .tut-neutral__left {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

[data-ui="r83"] .tut-neutral__badge {
  flex: none;
  padding: 3px 11px;
  border-radius: 999px;
  background: #a6c0d6;
  color: var(--nb-ink);
  font-size: clamp(11px, calc(var(--card-h) * 0.031), 13px);
  font-weight: 800;
}

/* Kartu 3: Kanvas krem + lingkaran titik oranye tengah + pil 5 alat kanan */
[data-ui="r83"] .tut-draw {
  flex: 1 1 auto;
  min-height: 0;
  display: flex;
  align-items: stretch;
  gap: 14px;
  padding: clamp(14px, calc(var(--card-h) * 0.045), 20px) clamp(16px, calc(var(--card-w) * 0.026), 22px);
}

[data-ui="r83"] .tut-draw__ghost {
  width: 44px;
  height: 44px;
  margin: -22px 0 0 -22px;
  border: 1.5px solid rgba(55, 31, 13, 0.42);
  border-radius: 50%;
  display: grid;
  place-items: center;
  opacity: 1;
}

[data-ui="r83"] .tut-draw__ghost-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--nb-orange);
}

[data-ui="r83"] .tut-draw__cta {
  position: absolute;
  right: 12px;
  bottom: 10px;
  z-index: 5;
}

[data-ui="r83"] .tut-draw .tut-tools .nb-tool .g {
  display: none;
}

[data-ui="r83"] .tut-draw .tut-tools .nb-tool__label {
  font-family: var(--font-body);
  font-size: clamp(11.5px, calc(var(--card-h) * 0.033), 13.5px);
  font-weight: 800;
  line-height: 1.1;
}
```

---

## 2. Workstream 1: Rekonsiliasi Penuh Kalimat & Narasi Momo End-to-End

### 2.1. Aturan Kontinuitas Narasi & Guardrail Copy
1. **Satu Kali Perkenalan Saja:**
   - `DreamLoader` (langit awal): Momo menyapa hangat & menanyakan nama panggilan siswa (`"Hai! Siapa nama panggilanmu?"` -> `"Hai, <Nama>! Selamat datang, ya!"`).
   - `CoverScreen` (`/` atau `/onboarding/cam`):
     - Saat `#gate` kamera: header speaker sudah bernama `Momo`, teks fokus mengajak menyalakan kamera dengan ramah.
     - Saat Momo bangun (`COVER_INTRO_COPY` fase `intro`): **inilah satu-satunya momen Momo memperkenalkan siapa dirinya & memperkenalkan masalah Thinman**.
   - `TutorialScreen` (`/onboarding/card`) dan **seluruh layar berikutnya**: **DILARANG mengulang `"Aku Momo"`** dan tidak mengulang cerita penemuan Thinman dari nol. Kalimat langsung menyambung aksi siswa yang baru saja menekan `Ayo!` dan membuka halaman buku.
2. **Persistensi `studentName` Lintas Reload/Rute (`src/app/hooks/useR83AppState.ts`):**
   - Simpan `studentName` ke `sessionStorage.setItem("r83_student_name", cleaned)` saat `handleDreamNickname` / `handleCoverComplete`, dan inisialisasi `useState` dari `sessionStorage` saat mount.
   - Hapus `r83_student_name` saat sesi selesai di `handleEndingChoose` atau saat siswa mengganti nama baru.
   - Hasilnya: Momo tidak pernah mendadak "lupa nama" di `/onboarding/card`, `/levels`, `/canvas*`, atau `/ending`.
3. **Pembersihan Pelanggaran Aturan Baku (`DECISIONS.md`):**
   - **0 tanda kurung `()`** di seluruh teks UI siswa (bersihkan `levels.ts:49`, `CanvasScreen.tsx:35`, `nui.ts:14`, `R83SketchbookShell.tsx:87`).
   - **0 emoji** di seluruh UI game.
   - **0 klaim usang** (`nui.ts:16,26` masih menulis `"kursor cuma ada di kanvas"`, padahal kursor tangan sekarang aktif di seluruh layar).
   - **Zero-Wall-of-Text:** maksimal 1-2 kalimat pendek per bubble (`<= 85` karakter ideal), kata kunci aksi ditebalkan dengan `**...**`.

### 2.2. Tabel Rekonsiliasi Copy Lengkap (Sebelum vs Sesudah)

#### A. Loader, Cover, & Chrome NUI (`DreamLoader.tsx`, `R83SketchbookShell.tsx`, `cover.ts`, `nui.ts`)
| Lokasi / Key | Sebelum (`0.37.0-alpha`) | Sesudah (`0.38.0-alpha`) | Alasan |
|---|---|---|---|
| `DreamLoader` prompt | `"Hai! Siapa nama panggilanmu?"` | `"Hai! Siapa nama panggilanmu?"` | Tetap (sudah pas & natural). |
| `DreamLoader` react | `"Hai, ${name}! Selamat datang, ya!"` | `"Hai, ${name}! Selamat datang, ya!"` | Tetap (pilihan Opsi 2 Owner). |
| `R83SketchbookShell` warmup | `"Mengunduh model & WASM NUI…"` / `"Memanaskan model NUI (coldstart)…"` | `"Menyiapkan sensor tangan…"` / `"Sebentar ya, sensor tangan lagi disiapkan…"` | Hapus kurung `(coldstart)` & istilah teknis WASM/NUI. |
| `cover.ts` `mumbleLines[0..2]` | `"Hai! Nyalakan kameranya dulu, yuk."` / `"Sip! Tinggal pencet Lanjut untuk aktifkan kamera."` / `"Satu langkah lagi! Nyalakan tombol kameranya di kartu sebelah."` | `"Yuk, nyalakan kameranya dulu."` / `"Sip! Sekarang tekan Lanjut, ya."` / `"Satu langkah lagi! Geser saklar kamera di kartu sebelah."` | Tidak mengulang `"Hai!"` beruntun setelah `DreamLoader`. |
| `cover.ts` `formatCoverIntroLine0` | `"Hai, ${name}! Aku Momo, gambar satu-satunya yang hidup di dunia Sketchbook Universe."` | `"Aku Momo, temanmu di dunia buku gambar ini, **${name}**!"` (anon: `"Aku Momo, temanmu di dunia buku gambar ini!"`) | **Satu-satunya momen kenalan Momo**, lebih ringkas & hidup untuk siswa SMP. |
| `cover.ts` `COVER_INTRO_COPY.lines[1..3]` | `"Aku barusan menemukan **Thinman**."` / `"Kayaknya dia butuh bantuanmu supaya bisa hidup juga sepertiku."` / `"Yuk, antar dia ke tempat yang tepat."` | `"Di dalam buku ini ada **Thinman** yang terjebak di halaman sobek."` / `"Gambarmu bisa hidup jadi benda nyata buat bantu dia lewat!"` / `"Siap masuk ke bukunya?"` | Langsung menjelaskan *core loop* game dalam 3 kalimat pendek menuju tombol `Ayo!`. |
| `nui.ts` `SIM_ON_BASE_SEGMENTS` | `Simulasi tangan · mouse = tangan (lihat kartu kamera) · tahan klik = cubit-tahan · tahan lalu geser = tarik · kursor cuma ada di kanvas` | `Simulasi tangan · gerak mouse = gerak tangan · tahan klik = cubit dan tahan · tahan lalu geser = tarik` | Hapus kurung `()` & hapus klaim usang `"kursor cuma ada di kanvas"`. |
| `nui.ts` `HAND_SEGMENTS` | `Tangan kamera aktif · cubit dan tahan = pilih · cubit lalu geser = tarik · kursor cuma ada di kanvas` | `Kamera tangan aktif · cubit dan tahan = pilih · cubit lalu geser = tarik` | Hapus klaim usang `"kursor cuma ada di kanvas"`. |

#### B. Tutorial 3 Kartu (`src/domain/copy/tutorial.ts`)
| Lokasi / Key | Sebelum (`0.37.0-alpha`) | Sesudah (`0.38.0-alpha`) | Alasan |
|---|---|---|---|
| `introNamed(name, char)` | `"Halo, **${name}**! Aku Momo, sini aku tunjukin cara bantu **${char}** lewat 3 kartu ini."` | `"Nah, **${name}**, sebelum berpetualang kita pemanasan lewat 3 kartu singkat ini, yuk!"` | **0 kenalan ulang!** Langsung nyambung dari aksi buka buku di Cover. |
| `introAnon(char)` | `"Aku Momo! Sini aku tunjukin cara bantu **${char}** lewat 3 kartu ini."` | `"Sebelum berpetualang, kita pemanasan lewat 3 kartu singkat ini, yuk!"` | **0 kenalan ulang!** |
| `dealStartLine` | `"Kita mulai dari kartu pertama, ya!"` | `"Kartu pertama: cara gerakin **Thinman**!"` | Langsung ke isi kartu tanpa basa-basi dobel. |
| Judul 3 Kartu (`cards[0..2].title`) | `Kenalin Thinman` / `Aman atau bahaya` / `Latihan alat` | `Kenalin Thinman` / `Aman atau bahaya` / `Latihan alat` | **100% sesuai teks header wireframe `Paket 5` Owner.** |
| Kartu 1 Beats (`cardMomoLines(0)`) | `"Kenalin, ini **Thinman**! Yuk antar dia sampai bendera."` / `"Cubit lalu geser ke **kanan** buat jalan. Cubit cepat buat **lompat**!"` | `"Ini **${charName}**! Cubit lalu geser ke **kanan** buat jalan."` / `"Cubit cepat buat **lompat**. Yuk antar dia sampai bendera!"` | Tidak mengulang `"Kenalin"` di bubble karena judul header sudah `Kenalin Thinman`. |
| Kartu 1 Reaksi & Selesai | `walkEncourageLine`: `"Asyik, terus geser ke kanan sampai bendera!"` / `walkJumpLine`: `"Wih, lompatnya mantap! Lanjut ke bendera, ya."` / `done`: `"Yeay, **Thinman** sampai! Cubit dan tahan di mana aja buat **Lanjut**."` | `"Asyik, terus geser ke kanan sampai bendera!"` / `"Lompatnya mantap! Terus maju ke bendera, ya."` / `"Sip, **${charName}** sampai! Sekarang tekan atau cubit tahan **Lanjut**."` | Selaras dengan tombol kapsul pojok kanan bawah `Lanjut`. |
| Kartu 2 Pill & Beats (`cardMomoLines(1)`) | Badge `Aman dipijak` / `Kertas sobek`, lines: `"Yang **hijau** ini aman..."` / `"Kalau yang **merah**..."` / `"Aku kenal 20 benda ini..."` | Pill tengah: `Aman` \| `Sobek`, badge bawah: `Hiasan`. Beats: `"Sisi **Aman** ini kuat dipijak buat jadi jembatan atau pijakan."` / `"Sisi **Sobek** ini berbahaya, jangan sampai kena **${charName}**!"` / `"Kalau **Hiasan** di bawah cuma dekorasi. Aku kenal 20 benda ini!"` | Sinkron 1:1 dengan label wireframe Kartu 2 (`Aman`, `Sobek`, `Hiasan`). |
| Kartu 2 Unlock | `"Sudah paham? Cubit dan tahan di mana aja buat **Lanjut**!"` | `"Udah kebayang kan? Yuk lanjut ke kartu terakhir!"` | Singkat & natural. |
| Kartu 3 Alat ke-5 & Beats (`cardMomoLines(2)`) | Label toolbar tutorial `Bersihkan`; Beats: `"Di kertas, tanganmu jadi **pensil**..."` / `"Geser ke kanan buat pilih alat, lalu cubit. Coba **Pensil, Hapus, Mundur, Bersihkan**!"` | Label toolbar tutorial `Bersih` (sesuai wireframe Card 3!); Beats: `"Di kertas ini, cubit lalu geser buat **menggambar**!"` / `"Geser ke kanan buat kunci pilihan alat, lalu cubit. Cobain alatnya, ya!"` | Sinkron dengan wireframe `Bersih` & mekanisme 5-band snap toolbar kanan. |
| Kartu 3 Tool Feedback & Done | `"Beres, **Bersihkan** jalan!"` / `"Mantap, kamu sudah siap! Cubit dan tahan buat **Pilih level**."` | `"Beres, kertasnya bersih lagi!"` / `"Mantap, semua siap! Yuk masuk ke **Pilih level**."` | Ringkas & menyambung ke `/levels`. |

#### C. Pilih Level, Cerita Dunia, Kanvas, & Dunia (`levels.ts`, `world.ts`, `canvas.ts`)
| Lokasi / Key | Sebelum (`0.37.0-alpha`) | Sesudah (`0.38.0-alpha`) | Alasan |
|---|---|---|---|
| `levels.ts:49` `hint` | `"Dekatkan tangan ke pita (yang dekat menyala) · cubit lalu tarik ke bawah = mulai level"` | `"Arahkan tangan ke pita · cubit lalu tarik ke bawah buat mulai"` | **Hapus kurung `()`** & pangkas teks hint 40%. |
| `levels.ts:105` `formatMomoLevelPrompt` | `"Ini daftar levelnya. Dekatkan tangan ke pita **Level 1**, lalu cubit dan tarik ke bawah."` | `"Tarik pita **Level ${nextStage ?? 1}** ke bawah buat mulai, yuk!"` (dengan nama bila baru masuk pertama kali: `"Yuk **${name}**, tarik pita **Level 1** ke bawah buat mulai!"`) | Pendek, personal, langsung aksi. |
| `world.ts` `WORLD_LEVEL_COPY[1..3]` (`WorldIntroOverlay`) | 6-7 bubble panjang per level, mengulang `"Di dunia ini, cuma beberapa benda yang bisa hidup dari gambarmu"` di semua 3 level | Dipadatkan menjadi **3 bubble tajam per level** (1 `thinman`, 1 `ahead`, 1 `nudge` ajakan naik ke langit menggambar), mis. Level 1: (1) `"**${char}** harus nyebrang ke papan petunjuk di ujung sana."` (2) `"Ups, halamannya sobek lebar di depan!"` (3) `"Yuk naik ke langit buat gambar pijakannya!"` | Memangkas waktu tunggu pasif dari ~15 detik ke ~6 detik tanpa kehilangan konteks cerita & arah kamera. |
| `CanvasScreen.tsx:35` `GUESS_HINT` | `"Dekatkan tangan ke pilihan (yang dekat menyala) · cubit dan tahan = pilih · tombol 1 2 3 = pilih langsung"` | `"Arahkan tangan ke pilihan · cubit dan tahan = pilih · angka 1 2 3 = pilih cepat"` | **Hapus kurung `()`**. |
| `canvas.ts:24` `recommend(stage)` | `"Untuk **Level ${stage}**, aku saranin kamu gambar ini ya! Langsung cubit dan geser di kertas."` | `"Buat **Level ${stage}**, kamu bisa gambar salah satu benda ini. Langsung coret di kertas, ya!"` | Lebih jelas bahwa daftar di laci bawah adalah contoh pilihan, bukan wajib semua. |

---

## 3. Workstream 2: Redesign 3 Kartu Tutorial ke Wireframe `Paket 5` (`1.80:1` Max Stage Space)

### 3.1. Spesifikasi Geometri Presisi Hasil Ukur Wireframe Owner (`p1_wireframe_full.png`)
Hasil ekstraksi piksel langsung pada ketiga kartu di PDF Halaman 1 (`676x377`, `681x377`, `673x377`):
- **Rasio Aspek Kartu Seragam (Kartu 1, 2, 3):** **`1.80 : 1`** (`width / height = 1.8`, setara `9 : 5`).
- **Ukuran Responsif Desktop & Tablet (`computeTutorialLayout` baru di `tutorial-machine.ts`):**
  - `topRoom = clamp(vh * 0.05, 36, 56)` (ruang atas lega).
  - `bottomDockRoom = clamp(vh * 0.14, 78, 118)` (ruang mini-card dock bawah + hint tipis).
  - `availH = vh - topRoom - bottomDockRoom`.
  - `availW = vw - clamp(vw * 0.12, 96, 220)` (menyisakan koridor aman di luar kartu untuk Momo terbang + `#cam-pip`).
  - `cardH = round(clamp(Math.min(availH, availW / 1.8), 300, 520))`.
  - `cardW = round(cardH * 1.8)` -> **ketiga kartu dijamin terkunci persis di rasio `1.80 : 1` pada setiap resolusi!**
- **Header Ultra-Tipis (`.tut-hdr`):**
  - Tinggi: `var(--tut-hdr-h) = round(cardH * 0.155)` (`~15.5%` tinggi kartu, mis. `56px` saat `cardH = 360px`, `72px` saat `cardH = 464px`).
  - Latar: `var(--nb-leaf)` (`#c8d9a4`), `padding: 0 clamp(18px, 2.4%, 28px)`, `display: flex; align-items: center; justify-content: space-between`.
  - Kiri: `<h2 className="tut-hdr__title">` (`Kenalin Thinman` | `Aman atau bahaya` | `Latihan alat`), font `var(--font-body)` bold `800`, `clamp(17px, calc(var(--card-h) * 0.052), 24px)`, `color: var(--nb-ink)`.
  - Kanan: `.tut-steps` (3 indikator kapsul horizontal):
    - Selesai (`stepIdx < idx`): lebar `18px`, tinggi `8px`, `background: var(--nb-green)`.
    - Aktif (`stepIdx === idx`): lebar `24px`, tinggi `8px`, `background: var(--nb-orange)`.
    - Belum (`stepIdx > idx`): lebar `18px`, tinggi `8px`, `background: #fffaf0`.
- **Center Floating Pill di Garis Batas Header (`.tut-mid-pill`):**
  - Posisi: `position: absolute; left: 50%; top: var(--tut-hdr-h); transform: translate(-50%, -50%); z-index: 6`.
  - Gaya: kapsul putih `#ffffff`, `border-radius: 999px`, `padding: 5px 16px`, `box-shadow: 0 2px 8px rgba(55, 31, 13, 0.12)`, `border: 1.5px solid rgba(17, 17, 17, 0.08)`, `display: inline-flex; align-items: center; gap: 10px`.
  - Isi per kartu (100% sesuai wireframe):
    - **Kartu 1:** panah kiri tipis `←` + titik bulat oranye `10px` (`var(--nb-orange)`) + panah kanan tipis `→`.
    - **Kartu 2:** titik hijau `9px` (`var(--nb-green)`) + teks bold `Aman` + divider vertikal `1px solid rgba(17,17,17,0.18)` + titik oranye `9px` (`var(--nb-orange)`) + teks bold `Sobek`.
    - **Kartu 3:** titik bulat oranye `10px` (`var(--nb-orange)`) + panah kanan tipis `→`.

### 3.2. Struktur Panggung Dalam Tiap Kartu (`Max Stage Space` = `84.5%` Tinggi Kartu)

#### Kartu 1: `CardWalk.tsx` (`Kenalin Thinman`)
- Hapus `.tut-handhint` besar di tengah atas (sudah digantikan `.tut-mid-pill` `[ ← ● → ]` yang bersih seperti wireframe).
- Panggung krem penuh `#f5f0e4`:
  - Garis tanah hitam `3.5px` bersih melintang `left: 8%` hingga `right: 8%` pada `bottom: 23%` (tanpa arsir rumput ramai yang mengganggu kebersihan wireframe, atau arsir super halus).
  - Thinman (`CharacterAnimationAdapter` rig asli tetap jalan 30fps!) berdiri di `left: 20%`, tiang & bendera segitiga oranye (`#ef7a37`) di `right: 13%`.
  - Pojok kanan bawah (`right: 18px; bottom: 14px`): `<TutorialCornerCta />` (menggantikan `TutorialThumbRing` bulat besar `104px`):
    - Saat terkunci (`!unlocked`): kapsul putih `#ffffff` ber-border hijau lembut `#b8c997`, teks `Coba dulu, ya`, dengan progress fill tipis halus selama `CARD_READ_MS`.
    - Saat terbuka (`unlocked`): kapsul hijau daun `var(--nb-leaf)` / aksen aktif dengan teks bold `Lanjut` + ring/progress NUI `useNuiTarget` (`mode: "any"`, `holdMs: 900`) + klik mouse/sentuh langsung jalan!

#### Kartu 2: `CardSafeDanger.tsx` (`Aman atau bahaya`)
- Layout CSS Grid: `grid-template-columns: 1fr 1fr; grid-template-rows: minmax(0, 1fr) auto;`
- Garis pemisah tengah: border vertikal hitam tegas `2px solid var(--nb-ink)` antara kolom kiri & kanan (hapus `.tut-tear` zigzag `18px`).
- **Kolom Kiri (`Aman`, latar `#e6eed8`):**
  - Bagian atas (`padding-top: 26px`, di bawah `.tut-mid-pill`): komponen baru `<InlineObjectDotList behavior="solid" rows={2} />` yang merender 6 benda `solid` dari `DRAWABLE_OBJECTS` sebagai teks inline bersih dipisah ` · ` (`font-weight: 700; font-size: clamp(12px, calc(var(--card-h) * 0.035), 15px); line-height: 1.55; text-align: center`), **TANPA border kapsul per kata**:
    - Baris 1: `Tangga · Anak tangga · Jembatan`
    - Baris 2: `Bangku · Meja · Papan luncur`
    *(Tetap mempertahankan `data-testid="r83-tut-objects-solid"` dan `<li className="tut-objects__item">` inline dengan pseudo-separator `·` via CSS `li + li::before { content: " · "; }` sehingga unit test & E2E penghitung 20 benda Dias tetap 100% lulus!)*
  - Bagian bawah: garis tanah pendek di tengah kolom + balok pijakan cokelat `#c97e3d` + 2 tiang vertikal (serta animasi Thinman kecil opsional/halus yang tidak menabrak teks).
- **Kolom Kanan (`Sobek`, latar `#f5dec9`):**
  - Bagian atas (`padding-top: 26px`): `<InlineObjectDotList behavior="danger" rows={2} />` (`data-testid="r83-tut-objects-danger"`):
    - Baris 1: `Kaktus · Api unggun · Petir · Gergaji`
    - Baris 2: `Pisau · Pedang · Ular · Laba-laba`
  - Bagian bawah: garis tanah pendek + 3 segitiga duri tajam putih ber-stroke hitam `2.5px`.
- **Footer Bawah (`.tut-zone--neutral`, tinggi `clamp(44px, calc(var(--card-h) * 0.135), 56px)`, latar `#f5f0e4`, `border-top: 1.5px solid rgba(17,17,17,0.14)`):**
  - Flex satu baris `align-items: center; justify-content: space-between; padding: 0 18px; gap: 12px`:
  - Kiri: badge kapsul biru `#9ebce0` (`border-radius: 999px; padding: 3px 12px; font-weight: 800`) bertuliskan `Hiasan`, diikuti satu baris inline `<InlineObjectDotList behavior="neutral" />` (`data-testid="r83-tut-objects-neutral"`):
    `Pagar · Zigzag · Garis · Awan · Ember · Payung`
  - Kanan: `<TutorialCornerCta ctaLabel="Lanjut" />` (`Coba dulu, ya` -> `Lanjut`).

#### Kartu 3: `CardCanvasTools.tsx` (`Latihan alat`)
- Panggung dalam `#f5f0e4`, `padding: 18px 18px 16px`, `display: flex; align-items: stretch; gap: 14px`:
- **Kanvas Kiri (`.tut-draw__paper`, `flex: 1`):**
  - Kotak berlengkung `border-radius: 14px`, latar `#faf6ec`, `border: 1.5px solid rgba(17, 17, 17, 0.15)`, `box-shadow: none`.
  - Indikator idle tengah (`.tut-draw__ghost`, sebelum goresan pertama): lingkaran tipis `46x46px` (`border: 1.5px solid rgba(17,17,17,0.42)`) dengan titik oranye `10x10px` di pusatnya (persis wireframe Card 3!), berdenyut halus lalu fade-out begitu siswa mulai mencoret.
  - Pojok kanan bawah kanvas (`position: absolute; right: 14px; bottom: 12px; z-index: 4`): `<TutorialCornerCta ctaLabel="Pilih level" />` (`Coba dulu, ya` -> `Pilih level`). Area tombol ini memiliki class `.nui-target` / `data-nui-off` sehingga goresan pensil tidak bocor menembusnya.
- **Toolbar Kanan (`.tut-tools`, `width: clamp(60px, calc(var(--card-w) * 0.095), 74px)`):**
  - Pil vertikal hijau daun `var(--nb-leaf)`, `border-radius: 16px`, `padding: 6px`, `justify-content: space-between`.
  - 5 tombol (`Pensil`, `Hapus`, `Mundur`, `Maju`, `Bersih`) dengan tinggi proporsional rata, tombol aktif berlatar kapsul oranye `var(--nb-orange)` teks putih `#fffaf0` bold, lengkap dengan centang hijau kecil `.tut-tool__tick`, **5-band vertical snap lock**, dan **`.nui-badge` di kiri luar pil toolbar**.

### 3.3. Koreografi Deal, Flip 3D, & Mini-Dock Tanpa Gepeng (`tutorial-animations.ts`)
- **Kenapa 100% mulus & proporsional:**
  - Tidak ada lagi dua daun terpisah (`.tut-play` di `left: 100%` dihapus; konten panggung berada langsung di dalam `.tut-back` di bawah `.tut-hdr`!).
  - `.tut-card` memiliki ukuran tunggal `width: var(--card-w); height: var(--card-h)` (`1.80 : 1`).
  - `.tut-front` (muka depan tertutup: oranye berjahit dengan angka `1`, `2`, `3` + lencana centang selesai) dan `.tut-back` (`transform: rotateY(180deg)`, berisi header + center pill + panggung Paket 5) keduanya berukuran `100% x 100%` (`inset: 0`, `backface-visibility: hidden`).
  - **Alur animasi murni `transform` + `opacity`:**
    1. **Deal:** 3 kartu turun dari atas dalam keadaan tertutup (`rotationY: 0`, `scale: s0 ≈ 0.28`, berjejer rapi `[-gap, 0, +gap]` dengan kemiringan kipas `[-4deg, 1deg, 4.5deg]`).
    2. **Open Card `idx`:** Kartu lainnya turun parkir ke mini-dock bawah (`scale: mini ≈ 0.11`), sementara kartu `idx` meluncur ke tengah panggung (`x: 0, y: 0, scale: 1, rotation: 0`) bersamaan dengan `.tut-flip` berputar `rotationY: 0 -> 180deg` (`duration: 0.58s, ease: "power3.inOut"`).
    3. **Close Card `idx` -> Next `idx + 1`:** `.tut-flip` menutup `rotationY: 180 -> 0deg` sambil kartu mengecil mulus ke slot mini-dock bawah dan centang hijau menyala (`back.out(2.2)`), lalu kartu berikutnya terbang naik & membalik terbuka!

---

## 4. Workstream 3: Responsivitas Penuh Desktop & Tablet (`768px` - `2560px`, Non-HP)

### 4.1. Target Matriks Viewport Wajib Lulus (Semua Non-HP)
Setiap layar wajib diuji dan tampil proporsional pada **7 profil viewport nyata**:
1. **`1920 x 1080`** - Desktop FHD 100%
2. **`2560 x 1440`** - Desktop QHD / Monitor Besar
3. **`1536 x 756`** - Laptop Windows FHD scaling 125% + Chrome tab/address bar
4. **`1366 x 668`** - Laptop Sekolah standar `1366x768` + Chrome tab/address bar (rasio melebar `2.04:1`)
5. **`1280 x 616`** - Laptop Windows FHD scaling 150% + Chrome bar (kasus ekstrem vertikal pendek!)
6. **`1024 x 768`** & **`1180 x 820`** - Tablet / iPad Landscape
7. **`768 x 1024`** & **`820 x 1180`** - Tablet / iPad Portrait

### 4.2. Perbaikan Spesifik `/levels` (`LevelSelectScreen` - Tampilan Wajib Identik PDF Hal. 2 Atas)
1. **Perbaiki Rumus `shelfLayout` di `src/features/level-select/ribbon-layout.ts`:**
   - Hapus pemotongan mematikan `vh - 450` dan hapus pengurangan `THUMB_PILL_W` (`124px`) pada `widestInRow`!
   - Untuk semua layar Desktop & Tablet (`vw >= 700`):
     - `perRow = count` (selalu **3 pita sejajar 1 baris**, tidak pernah pecah 2 baris).
     - Budget vertikal nyata di luar margin atas rak (`topMargin = clamp(vh * 0.075, 44, 88)`) dan footer bawah (`footReserve = clamp(vh * 0.21, 132, 188)`):
       `availH = vh - topMargin - footReserve`
     - `h = Math.round(clamp(Math.min(vh * 0.56, availH), 290, 470))`
     - Rasio lebar:tinggi pita referensi PDF Hal. 2 adalah **`0.39 : 1`** (`184 / 470 = 0.391`):
       `w = Math.round(clamp(Math.min(h * 0.391, widestInRow(3)), 118, 184))`
     - Cek hasil rumus baru di device yang tadinya rusak:
       - `1366 x 668`: `availH = 668 - 50 - 140 = 478` -> `h = 374px, w = 146px` (proporsi **persis `0.39:1`**, pita panjang gagah seperti PDF Hal. 2, masih sisa `140px` di bawah untuk tarik pita & judul!).
       - `1280 x 616` (150% scaling): `availH = 616 - 44 - 132 = 440` -> `h = 345px, w = 135px` (proporsi **persis `0.39:1`**, teks `"Halaman yang Sobek"` muat 2 baris rapi, tidak pernah jatuh ke `100x250`!).
       - `1024 x 768` (iPad Landscape): `h = 430px, w = 168px` (**identik desktop!**).
       - `820 x 1180` (iPad Portrait): `h = 470px, w = 184px`, `gap = 36px`, total lebar 3 pita `624px` terpusat simetris di `820px`!
2. **Skala Tipografi & Badge Pita Mengikuti `--bm-w` (`level-select.css`):**
   - `.bm-content { top: calc(var(--bm-w, 170px) * 0.14); }`
   - `.bm-tag { font-size: clamp(11px, calc(var(--bm-w, 170px) * 0.08), 14px); }`
   - `.bm-number { font-size: clamp(48px, calc(var(--bm-w, 170px) * 0.46), 84px); }`
   - `.bm-name { max-width: calc(var(--bm-w, 170px) - 24px); font-size: clamp(12.5px, calc(var(--bm-w, 170px) * 0.094), 17px); }`
   - `.bm-badge { width: clamp(38px, calc(var(--bm-w, 170px) * 0.26), 48px); height: clamp(38px, calc(var(--bm-w, 170px) * 0.26), 48px); }`
   - `.bm-ring { width: clamp(34px, calc(var(--bm-w, 170px) * 0.23), 42px); height: clamp(34px, calc(var(--bm-w, 170px) * 0.23), 42px); top: calc(var(--bm-len, 420px) - clamp(52px, calc(var(--bm-w, 170px) * 0.34), 62px)); }`
   - `PULL_MAX` & `NOTCH_PX` diskalakan ringan bila `vh < 680` (`pullScale = clamp(vh / 760, 0.78, 1)`) agar saat ditarik penuh 4 takik di laptop `616px`, ujung pita tidak pernah tembus keluar batas bawah layar!
3. **Spiral Binding Dinamis (`LevelSelectScreen.tsx`):**
   - Ganti `SPIRAL_RING_COUNT = 28` statis dengan hitungan berbasis lebar layar: `clamp(Math.round(vw / 68), 12, 34)` (identik dengan kepadatan ~19-21 ring pada PDF Hal. 2 di laptop/desktop, tidak berdempetan di iPad portrait dan tidak renggang di QHD).

### 4.3. Perbaikan Responsif Layar Lain (Desktop & Tablet)
1. **`WorldScreen` & `WorldIntroOverlay` (`src/features/world/world.css:6-12`):**
   - Hapus override `.stage[data-l="1"] .world, .stage[data-l="3"] .world { width: 100vw; }` yang memotong bagian atas panggung pada laptop berasio `> 16:9` (`1366x668`, `1536x756`, `1280x616`, ultrawide).
   - Gunakan `width: min(100vw, 177.7778dvh); max-height: 100dvh; aspect-ratio: 16 / 9;` terpusat rapi di `.stage` dengan latar kertas/langit menyatu mulus sehingga **100% panggung 2D KAPLAY & papan petunjuk tidak pernah terpotong di laptop mana pun**.
2. **`CanvasScreen` & `StickerStage` (`114-r83-momo.css`, `canvas.css`):**
   - `.r83-bubble.r83-bubble--rec`: ubah `width` menjadi `min(clamp(380px, 46vw, 640px), calc(100vw - 230px))` agar pada tablet `768px - 1024px` gelembung saran gambar tidak pernah menabrak tombol bohlam `.drawing-corner` di kanan atas maupun `.draw-tools` di kanan.
   - `.r83-sticker-stage .sticker`: ubah `left: clamp(52%, calc(50% + 14vw), calc(100vw - 260px))` dan `width: min(44dvh, 34vw, 420px)` agar pada tablet `768px - 1024px` stiker + 2 ring `Lempar`/`Gambar lagi` selalu muat utuh di dalam layar.
   - `.draw-tools`: gunakan `top: 54%; max-height: calc(100dvh - 110px)` dan padatkan `min-height` `.nb-tool` secara fluida `clamp(52px, 7.6dvh, 68px)` agar pada `vh = 616px` ke-5 tombol alat tidak bertabrakan dengan bohlam misi di kanan atas atau skipbar di kanan bawah.
3. **Unit Tinggi Modern `100dvh` (Fallback `100vh`):**
   - Terapkan `min-height: 100vh; min-height: 100dvh` / `height: 100dvh` pada `.r83-screen-frame` agar toolbar Safari/Chrome di iPad & Android Tablet tidak memotong kontrol bawah.

---

## 5. Workstream 4: Fix Permanen Bug Opacity Bubble Momo di `/canvas1..3`

### 5.1. Bukti Root Cause (`src/features/shared/R83Bubble.tsx:168-177`)
```tsx
// KODE SAAT INI (BUG):
const first = !wasVisibleRef.current;
wasVisibleRef.current = true;
placeNow();
gsap.killTweensOf([el, txt]);
if (first) {
  gsap.fromTo(el, { opacity: 0, y: 10, scale: 0.94 }, { opacity: 1, y: 0, scale: 1, duration: 0.4, ease: "back.out(1.7)" });
} else {
  // BUG: bila cabang ini terpanggil sebelum 0.4s selesai, killTweensOf(el) membekukan el.style.opacity di ~0.42!
  gsap.fromTo(txt, { opacity: 0, y: 5 }, { opacity: 1, y: 0, duration: 0.3, ease: "power2.out" });
}
```

### 5.2. Perbaikan Eksak di `R83Bubble.tsx` & `114-r83-momo.css`
1. **Jangan pernah menganimasikan `y` / `scale` dengan GSAP di elemen induk `el` bila `el` juga memakai `transform: translate3d(left, top, 0)` untuk penempatan!**
   - Buat wrapper internal `<div ref={cardRef} className="r83-bubble__inner">` (atau kelola `opacity` & `scale` secara eksplisit):
   - Pada cabang `first === true`:
     ```tsx
     gsap.fromTo(
       el,
       { opacity: 0 },
       {
         opacity: 1,
         duration: 0.32,
         ease: "power2.out",
         clearProps: "opacity",
       },
     );
     gsap.fromTo(txt, { opacity: 0, y: 6 }, { opacity: 1, y: 0, duration: 0.32, ease: "power2.out", clearProps: "opacity,transform" });
     ```
   - Pada cabang `else` (`first === false`, teks berubah saat bubble sudah `visible`):
     ```tsx
     // WAJIB pastikan el 100% solid opacity: 1 meskipun tween entrance sebelumnya di-kill di tengah jalan!
     gsap.set(el, { opacity: 1, clearProps: "opacity" });
     gsap.fromTo(txt, { opacity: 0, y: 5 }, { opacity: 1, y: 0, duration: 0.24, ease: "power2.out", clearProps: "opacity,transform" });
     ```
2. **Verifikasi Kontras Visual Bubble di `/canvas1..3`:**
   - Pastikan `.r83-bubble.is-visible` selalu memiliki `opacity: 1` murni (`getComputedStyle(el).opacity === "1"` dan `getComputedStyle(txt).opacity === "1"`), warna latar `var(--nb-leaf)` (`#c8d9a4`) tegas, teks `var(--lc-ink)` (`#111111`) tajam, dan chip `<strong>Tebak Gambarku</strong>` hitam pekat `#111111` dengan teks `#fffaf0`.

---

## 6. Workstream 5: Transisi Seamless `Level -> Langit -> Canvas` & Eliminasi Animasi "Ngeframe" (60/120 FPS)

### 6.1. Koreografi Transisi Realistis Tanpa Patahan Awan

#### A. Transisi 1: `/levels` (Tarik Pita Level) -> Masuk Panggung Level (`useRibbonAnimations.ts` + `LevelSelectScreen.tsx`)
- Saat pita ditarik melewati ambang (`launchRibbon`):
  1. Pita memanjang sedikit (`+22px`, `0.10s`) lalu memantul naik sambil **seluruh kontainer `.bm-page` meluncur mulus ke atas-keluar atau kamera turun ke halaman buku (`y: 0 -> -100dvh`, `opacity: 1 -> 0.96`, `0.48s`, `power3.in`)** sementara Momo terbang mulus menuju posisi sisi cerita.
  2. Baru setelah halaman rak level selesai bergeser (`onComplete`), route berpindah ke `/level{stage}` yang masuk dengan fade-in panggung halus (`0.28s`) - tidak ada lagi hard-cut di tengah pantulan pita!

#### B. Transisi 2: `Level` (`WorldIntroOverlay` & `WorldScreen` `rising`) -> Naik Menembus Langit Awan -> `/canvas{stage}`
- **Perbaikan di `sky-transition.ts`, `useIntroTimeline.ts`, `WorldScreen.tsx`, `SkyBackdrop.tsx`, dan `world.css`:**
  1. **Hapus jeda buta `0.36s` & hapus pop instan `.intro-near { opacity: 1 }`!**
     - Di `world.css`: `.intro-near` tetap `opacity: 0; will-change: transform, opacity;` secara default, dan **dikendalikan penuh oleh timeline GSAP yang sama dengan `.intro-camera`** (bukan selector CSS `[data-phase="rise"]` yang menyala 360ms lebih awal!).
  2. **Travel Awan Melewati Layar Penuh (Realistis dari Atas Masuk -> Lewat -> Keluar Bawah):**
     - Saat kamera naik (`direction === "rise"`, `cam` bergerak dari `yPercent: -66.6667` ke `yPercent: 0` selama `1.65s` dengan `power2.inOut`):
       - **Far Clouds (di dalam `.cam-screen.band`, `100vh..200vh` dari strip `300vh`):** secara alami masuk dari atas layar, melintas di tengah perjalanan kamera, dan keluar penuh di bawah layar saat kamera tiba di `.cam-screen.sky-top` (`0vh..100vh` = kertas dot-grid bersih!).
       - **Near Clouds (`.intro-near`, parallax depan lebih cepat `1.45x`):** dianimasikan dengan `gsap.fromTo(near, { y: -vh * 1.05, opacity: 0 }, { y: vh * 1.08, opacity: 1, keyframes: [{ opacity: 1, duration: 0.2 }, { opacity: 1, duration: 1.15 }, { opacity: 0, duration: 0.3 }], ease: "power2.inOut" }, 0)` tepat serentak pada `t = 0`!
       - **Hasil Fisik di Layar:** Kamera benar-benar terasa terangkat dari tanah level -> menembus lapisan awan jauh & dekat yang melintas turun melewati wajah kamera -> keluar di atas awan menuju langit kertas bersih (`.sky-top`) yang **100% identik piksel-demi-piksel dengan latar `/canvas{stage}`**!
  3. **Handoff Mulus ke `CanvasScreen` (`t = 1.65s`):**
     - Selama kamera naik, Momo terbang kontinu ke koordinat awal `CanvasScreen` (`recommend` spot / `corner`).
     - Saat `navigateTo('/canvas' + stage)` dipanggil di akhir `1.65s`, layar **sudah bersih dari awan** (0 awan tersisa yang menghilang mendadak!), Momo sudah berada di titik yang sama, dan elemen UI kanvas (`.draw-tools` dari kanan `x: +32 -> 0`, `.drawing-corner` dari atas `y: -18 -> 0`, `.r83-bubble` fade-in `0.28s`) muncul lembut tanpa lonjakan!
  4. **Transisi Kebalikan (`StickerStage` Lempar Stiker -> Turun ke `WorldScreen`):**
     - Saat stiker dilempar di `/canvas{stage}`, pita awan tipis melintas dari bawah ke atas (`+100vh -> -100vh`) mengiringi stiker turun, menyambung mulus ke jatuhnya objek di `WorldScreen` (`phase === "falling"`).

### 6.2. Paket Optimasi Performa Anti-"Ngeframe" (Target: `0` Forced Reflow per Frame)

| ID | Lokasi Kode | Masalah Performa Saat Ini | Solusi Engineering Compositor-Only |
|---|---|---|---|
| **PERF-1** | `src/features/shared/R83Bubble.tsx` & `bubble-placement.ts` | `signature` menyertakan `pose.x/y`, sehingga saat Momo terbang `placeNow()` jalan **60x/detik**, memicu 3x tulis-baca `style.width`/`offsetWidth`/`offsetHeight` (forced reflow!) + mutasi layout `left`/`top`. | **(a)** Pisahkan `measureBubbleBox()` (hanya jalan di `ResizeObserver` atau saat `activeText` / `hasExtra` / `className` / `vp` berubah, menyimpan `boxRef.current = { width, height, extra }`). **(b)** Saat Momo terbang di rAF, panggil `placeBubble` murni matematis memakai `boxRef.current` lalu geser `.r83-bubble` murni dengan **`transform: translate3d(layout.left, layout.top, 0)`** (`left: 0; top: 0; will-change: transform`). **0 layout read & 0 layout write selama terbang!** |
| **PERF-2** | `src/features/shared/MomoStage.tsx:94-128` | `stepGaze` di rAF memanggil `el.getBoundingClientRect()`, `fn()` (`getBoundingClientRect()`), dan `setGaze({ x, y })` (**React re-render 60fps** selama terbang!). | **(a)** Ekspos `setGaze(offset)` secara imperatif lewat `MomoAvatarHandle` langsung ke `MomoEngine.setGaze()` (**hapus `useState` `gaze`!** 0 React render!). **(b)** Hitung posisi Momo langsung dari `poseRef.current` (`x, y`) tanpa `getBoundingClientRect()`, dan baca rect target gaze maksimal tiap `180ms` (cached). |
| **PERF-3** | `src/components/momo/momo-engine.ts:348-356` | `this.host.getBoundingClientRect()` dipanggil setiap tick GSAP (60x/detik) untuk menghitung kecepatan terbang `vx, vy`. | Tambahkan method `engine.setExternalVelocity(vxPx, vyPx)` yang disuplai langsung oleh `MomoStage` rAF dari selisih matematis `(pose.x - prevPose.x) / dt`, dan cache tinggi `base.h` lewat prop `height`! **Hapus total `getBoundingClientRect()` dari `MomoEngine.step()`!** |
| **PERF-4** | `app/styles/112-r83-paper.css:705,709,739` | Double `filter: drop-shadow(...)` pada `.r83-momo` dan `.bm-shape` memaksa browser me-raster ulang Gaussian blur setiap frame saat atribut SVG anak berubah. | **(a)** Pada `.r83-momo`, pindahkan efek kedalaman ke SVG shadow internal statis / single GPU layer tanpa re-blur multi-pass, atau matikan CSS `filter` selama `data-flying="true"` menggunakan shadow statis ringan. **(b)** Pada `.bm-shape` (`/levels`), hapus `filter: drop-shadow(...)` dan aktifkan kembali `<path class="bm-outer--shadow">` bawaan SVG dengan fill lembut `rgba(55, 31, 13, 0.16)` offset `(0, 8)` -> **0 blur filter saat tarik pita!** |
| **PERF-5** | `src/features/world/useIntroTimeline.ts:98-104` & `world.css:19-31,107-110` | `paintSpot` mengubah CSS var `radial-gradient` `100vw x 100vh` setiap frame (full CPU raster paint); 5 animasi infinite SVG `.world` tetap jalan saat kamera panning `300vh`. | **(a)** Ganti `.intro-dim` dengan elemen `.intro-spot-mask` berukuran `260vmax x 260vmax` (gradien statis di-paint 1x saja) yang digerakkan murni lewat `transform: translate3d(x, y, 0) scale(s)`. **(b)** Pause keyframe dekorasi `.world` selama fase kamera `rise`/`rising` (`animation-play-state: paused`). |

---

## 7. Workstream 6: Momo Interaktif Lintas Layar + `Obstacle-Aware Safe Flight Solver` (0% Menutup Objek)

### 7.1. Modul Baru: `src/features/shared/momo-safe-flight.ts`
Satu solver geometri murni (100% unit-testable tanpa DOM, plus helper pengumpul obstacle DOM) yang dipakai di **Tutorial, Level Select, Canvas, dan World**:

1. **Input Solver (`SafeFlightRequest`):**
   - `vp: { w: number; h: number }`
   - `momoBase: { w: number; h: number }`
   - `bubbleSize: { w: number; h: number }` (atau `{ w: 0, h: 0 }` saat bubble sedang disembunyikan)
   - `desired: { x: number; y: number; scale?: number; preferredBubbleSide?: BubbleSide }`
   - `focusPoint?: { x: number; y: number }` (titik objek yang sedang ditunjuk/dilihat Momo untuk menentukan `pointSide: "left" | "right"` dan orientasi `bubbleSide`)
   - `obstacles: readonly Rect[]` (seluruh objek terlarang di layar + padding aman `16px`)

2. **Daftar Obstacle Wajib Hindar (`collectScreenObstacles`):**
   - **Selalu dihindari di semua layar:** `#cam-pip, .r83-cam-pip`, `#skipbar`, `.r83-hint`, `#hand-legend`, `[data-momo-avoid]`.
   - **Tutorial (`/onboarding/card`):** rect penuh `.tut-card` yang sedang terbuka (`padding: 18px`) + barisan mini-card bawah -> Momo & bubble **wajib berada 100% di koridor luar kartu**.
   - **Level Select (`/levels`):** bounding box ke-3 `.bm-slot` (diperluas ke bawah `+140px` untuk jalur tarik pita!) + `.bm-foot` judul bawah.
   - **Canvas (`/canvas1..3`):**
     - `.draw-tools` (diperluas ke kiri `+54px` untuk ruang `.nui-badge`), `.drawing-corner`, `.mission-pop` (saat terbuka), `.r83-guess-ring-host` (saat muncul), `.sticker` & `.stamp-rings` (saat fase stiker).
     - **Bounding box goresan gambar aktif siswa** (`canvasCtrl.getDrawingViewportRect()` diperluas `+44px`)!
   - **World (`/level1..3`):**
     - `.r83-world-actions` (kanan atas), `.r83-world-dpad` (kanan bawah), `.r83-place-box` / `.obj.sel` + ring `Taruh di sini` (saat menaruh benda), serta **zona lintasan aktif sekitar Thinman** (`getThinmanRect()` diperluas `+72px` horizontal & `+56px` vertikal) + papan petunjuk goal!

3. **Cara Kerja Pemilihan Titik Terbang Aman (`resolveSafeMomoSpot`):**
   - Menghasilkan kisi kandidat cerdas: titik `desired` asli + 10 kandidat koridor aman di tepi/sudut ruang kosong (`top-left`, `mid-left-above-pip`, `top-center`, `top-right-left-of-tools`, `bottom-right-above-dpad`, serta offset kiri/kanan/atas/bawah dari `focusPoint`), diuji pada kombinasi `bubbleSide` (`left`, `right`, `down`, `up`) dan skala adaptif (`[s, s * 0.88, s * 0.76]`).
   - Menghitung `momoRect` dan `bubbleRect` untuk tiap kandidat.
   - Menolak setiap kandidat yang keluar layar (`margin 12px`) atau bertabrakan (`intersectionArea > 0`) dengan `obstacles`.
   - Memilih kandidat bebas-tabrakan yang paling dekat dan paling alami menghadap `focusPoint`!

### 7.2. Perilaku Interaktif Momo per Layar (`MomoInteractiveDirector`)
1. **Tutorial (`/onboarding/card`):**
   - Kartu 1: terbang di kiri-atas/samping luar kartu menunjuk Thinman -> melintas ke kanan-atas/kanan-bawah luar kartu menunjuk bendera saat Thinman berjalan -> menghampiri dekat pojok kanan-bawah luar kartu saat tombol `Lanjut` terbuka!
   - Kartu 2: terbang ke sisi kiri luar kartu menunjuk kolom `Aman` -> melintas ke sisi kanan luar kartu menunjuk kolom `Sobek` -> turun sedikit menunjuk pita `Hiasan` & tombol `Lanjut`.
   - Kartu 3: terbang di sisi kiri luar kartu menunjuk kanvas -> terbang ke ruang aman dekat toolbar kanan (tanpa menutup toolbar/badge!) saat mengajak coba alat & bereaksi tiap alat baru dicoba -> menunjuk `Pilih level` saat ke-4 alat wajib beres.
2. **Level Select (`/levels`):**
   - Saat user menggerakkan tangan/kursor menyorot pita Level 1 / 2 / 3 (`litStage` berubah, dengan debounce `450ms`), Momo melirik ke pita tersebut dan sesekali terbang halus antara koridor kosong **kiri rak pita** (di atas `#cam-pip`) dan **kanan rak pita** sambil menunjuk pita yang terbuka!
   - Saat pita baru terbuka (`freshUnlockStage`), Momo terbang mendekati sisi luar pita itu, mengepak `Semangat`, lalu kembali ke koridor aman.
3. **Canvas (`/canvas1..3`):**
   - **Awal masuk level (`showFirstRecommendation`):** Momo terbang ke kiri-atas agak masuk sedikit menampilkan laci saran gambar.
   - **Saat siswa aktif menggambar (`drawingActive`):**
     - Mata Momo (`gazeTarget`) mengikuti posisi kuas/pensil siswa secara live (halus & tanpa reflow).
     - Setelah siswa mencoret aktif `> 1.2s`, bubble teks instruksi dasar menyusut/fade-out sementara (`auto-quiet while drawing`) supaya kanvas super bersih & lega, dan muncul kembali otomatis dengan **`opacity: 1` penuh** begitu siswa berhenti mencoret (`idleReady` -> mengajak `Tebak Gambarku`) atau saat ganti alat!
     - **Auto-Evade Goresan:** bila siswa menggambar mendekati tubuh Momo (`jarak < 48px` ke `momoRect`), Momo otomatis terbang menghindar (`flyToPoint` `520ms` + `flap`) ke sudut aman lain di kanvas yang kosong dari tinta & tidak menutup toolbar!
   - **Fase `evaluating` (Top-3) & `StickerStage`:** Momo terbang ke sisi kiri panel/stiker di slot bebas-tabrakan, bereaksi `Kaget -> Malu -> Senang` saat pertama kali dikoreksi (`FIRST_CORRECTION_RELIEF` dari `momo-script.ts` diaktifkan ke alur r8.3!), dan melambai `Bangga` di samping stiker.
4. **World (`/level1..3`):**
   - **Fase `placing`:** Momo terbang ke koridor atas yang paling jauh dari benda yang sedang digeser siswa (auto-evade bila siswa menggeser benda mendekati Momo!).
   - **Fase `gameplay`:** Momo mengawal di koridor langit atas panggung mengikuti progres X Thinman dalam 3 zona aman (kiri-atas -> tengah-atas -> kanan-atas di kiri tombol HUD, cooldown `2.5s`) tanpa pernah turun menutupi platform/celah/Thinman; mengepak `Semangat` saat Thinman melompat; terbang menunjuk tombol `Geser benda` bila Thinman terjepit `3.5s`.

---

## 8. Urutan Eksekusi Step-by-Step untuk Hydrogen (Anti-Konflik & Anti-OOM)

> **Aturan Keras Monorepo (`MEMORY.md` & `AGENTS.md`):**
> - Kerjakan langsung via SSH ke WSL `/home/user_06/projects/sketchbook-dev-main-20261126` (selalu pakai `export NVM_DIR="$HOME/.nvm"; . "$NVM_DIR/nvm.sh"` -> Node `v20.20.2`, dan SSH keepalive `-o ServerAliveInterval=5 -o ServerAliveCountMax=3`).
> - **DILARANG subagent** pada proyek Sketchbook, **DILARANG build paralel** (cegah WSL OOM), **DILARANG menyentuh `backend/` logic, `frontend/admin/` logic, `deploy/`, `weights/`, atau 3 folder untracked lokal**.
> - **JANGAN push ke `origin/main` dulu** sebelum Owner cek langsung di `https://dev.momominum.tech`!

### Fase 1 - Fondasi Performa, Fix Opacity Bubble, & Safe-Flight Solver
1. Edit `src/components/momo/momo-engine.ts` & `MomoAvatar.tsx`:
   - Tambahkan `MomoAvatarHandle` (`setGaze`, `setExternalVelocity`), hapus `this.host.getBoundingClientRect()` per-frame dari `MomoEngine.step()`.
2. Edit `src/features/shared/MomoStage.tsx`:
   - Hapus `useState` `gaze` per-frame -> kirim gaze & velocity matematis langsung ke `MomoAvatarHandle`; tambahkan `data-flying` attribute.
3. Edit `src/features/shared/R83Bubble.tsx` & `bubble-placement.ts`:
   - Fix bug `el.style.opacity` terpotong saat `killTweensOf` (pastikan `gsap.set(el, { opacity: 1, clearProps: "opacity" })` di cabang text-swap).
   - Pisahkan pengukuran ukuran DOM bubble (`ResizeObserver` / per-text change) dari penempatan frame terbang (`transform: translate3d(x, y, 0)` tanpa reflow!).
4. Buat `src/features/shared/momo-safe-flight.ts` (+ ekspor di `src/features/shared/index.ts`):
   - Implementasi `resolveSafeMomoSpot` & `collectScreenObstacles` + unit test `tests/features/shared/momo-safe-flight.test.ts` dan test regresi opacity `tests/features/shared/r83-bubble-opacity.test.tsx`.

### Fase 2 - Rekonsiliasi Copy Momo End-to-End & Persistensi `studentName`
5. Edit `src/app/hooks/useR83AppState.ts` & `src/app/R83SketchbookShell.tsx`:
   - Persistensi `r83_student_name` di `sessionStorage` + bersihkan teks warmup tanpa kurung `()`.
6. Edit `src/domain/copy/{cover,tutorial,levels,canvas,world,nui}.ts` & `src/features/canvas/CanvasScreen.tsx`:
   - Terapkan seluruh tabel rekonsiliasi Bagian 2.2 (0 kenalan ganda `"Aku Momo!"`, 0 tanda kurung `()`, 0 klaim usang `"kursor cuma ada di kanvas"`, cerita `WorldIntroOverlay` ringkas 3 beat).
   - Update unit test copy yang terkait (`tests/nui/core/copy-constants.test.ts`, dll.).

### Fase 3 - Redesign 3 Kartu Tutorial ke Wireframe `Paket 5` (`1.80:1` + Style Lock 1B)
7. Patch CSS global terlebih dulu sesuai **Bagian 1B.3** (wajib persis agar tidak ada bentrok cascade):
   - Edit `app/styles/112-r83-paper.css` (tambahkan `.tut-hdr__title` di grup `Hanken Grotesk 800`, ubah `.tut-face/.tut-back` ke `border-radius: 18px`, pisahkan `.tut-tools` ke `border-radius: 16px; box-shadow: none` + `.is-active { color: var(--nb-paper) }`, hapus `.tut-draw__paper` dari grup dot-grid `22px !important`).
   - Edit `app/styles/113-r83-nui.css` (`550-558`: `.tut-draw .tut-tools .nb-tool { flex: 1 1 0; min-height: 0; }`).
8. Edit `src/features/tutorial/tutorial-machine.ts` & `tutorial-animations.ts`:
   - Ubah `computeTutorialLayout` ke kartu tunggal lanskap `1.80 : 1` (`cardW`, `cardH`, `hdrH`), deal + 3D `rotationY` flip murni GPU tanpa engsel bifold `.tut-play` terpisah.
9. Update komponen sesuai blok hardcode **Bagian 1B.4**:
   - Update `TutorialThumbRing.tsx` (mode kapsul `.tut-cta-pill` pojok bawah `Coba dulu, ya` -> `Lanjut` / `Pilih level` dengan tetap mempertahankan `data-testid="r83-tut-thumb"`, `.tut-thumb--locked`, `SVGCircleElement` `fillRef`, dan `useNuiTarget`!).
   - Update `TutorialScreen.tsx` (header `.tut-hdr` ultra-tipis + `.tut-mid-pill` `[ ← ● → ]` / `[ ● Aman | ● Sobek ]` / `[ ● → ]` + `.tut-cta-park` untuk kartu tertutup).
   - Update `CardWalk.tsx`, `CardSafeDanger.tsx` (2 kolom `50/50` `#e7f0d6` / `#f8dfca` + daftar 20 benda Dias inline dipisah `·` + footer `#f5f0e2` `[Hiasan]` `#a6c0d6` + CTA kanan bawah), `CardCanvasTools.tsx` + `src/features/canvas/Toolbar.tsx` (`variant === "tutorial"` menampilkan label `Bersih` sementara `/canvas1..3` tetap `Bersihkan`).
   - Update `src/features/tutorial/tutorial.css` (100% berawalan `[data-ui="r83"]` & `:where(...)` sesuai **Bagian 1B.4.D**), `tutorial-momo-choreo.ts`, serta sinkronkan assertion cascade di `tests/features/tutorial/tutorial-screen.test.tsx:265, 595-635`.

### Fase 4 - Responsivitas Desktop & Tablet (`/levels` + Semua Layar)
10. Edit `src/features/level-select/{ribbon-layout.ts,LevelSelectScreen.tsx,useRibbonShelf.ts,level-select.css}` & `app/styles/112-r83-paper.css`:
    - Ganti rumus `vh - 450` dengan rumus proporsional `0.39:1` untuk semua desktop & tablet, spiral ring dinamis `vw / 68`, skala font/badge berbasis `--bm-w`, dan ganti live `filter: drop-shadow` pada `.bm-shape` dengan SVG `<path class="bm-outer--shadow">` lembut.
11. Edit `src/features/world/world.css`, `src/features/canvas/canvas.css`, `app/styles/114-r83-momo.css`:
    - Fix `.stage .world` agar tidak pernah memotong bagian atas di laptop `1366x668` / `1536x756`, tambahkan `100dvh`, dan rapikan batas lebar `.r83-bubble--rec` & `.sticker` di tablet `768px - 1180px`.

### Fase 5 - Transisi Seamless `Level -> Langit -> Canvas` & Momo Interaktif Lintas Layar
12. Edit `src/features/level-select/useRibbonAnimations.ts`, `src/features/world/{sky-transition.ts,useIntroTimeline.ts,WorldIntroOverlay.tsx,WorldScreen.tsx,world.css}`:
    - Sinkronkan slide halaman `/levels` saat pita diluncurkan.
    - Perbaiki `startRise` & `WorldScreen` `rising` agar awan dekat mulai dari `-105vh` dan lewat tuntas sampai `+108vh` tanpa pop `0.36s` dan tanpa awan nyangkut saat `/canvas*` mount; ubah `.intro-dim` spotlight ke GPU `transform: translate3d(...) scale(...)`.
13. Integrasikan `MomoSafeFlightSolver` + perilaku interaktif hidup di `LevelSelectScreen` (`useRibbonShelf.ts`), `CanvasScreen.tsx` (auto-quiet saat aktif mencoret, auto-evade saat goresan mendekati Momo, gaze mengikuti kuas, `FIRST_CORRECTION_RELIEF`), dan `WorldScreen.tsx` (kawal progres X Thinman di koridor langit atas + auto-evade drag objek).

### Fase 6 - Versioning `0.38.0-alpha`, Build DEV, & Verifikasi E2E Multi-Device
14. Jalankan `python3 scripts/bump_version.py 0.38.0-alpha` & `python3 scripts/bump_version.py --check` + perbarui catatan status preview DEV di `CHANGELOG.md` & `contexts/can/NOW.md` (tandai jelas belum di-push ke `origin/main`).
15. Jalankan gate penuh: `npm run typecheck`, `npm run lint`, `npx vitest run`, lalu `npm run build` (`NEXT_PUBLIC_PREDICTION_MODE=partner` untuk `https://dev.momominum.tech`) dan restart `sketchbook-dev.service` bila perlu.
16. Jalankan skrip verifikasi otomatis Playwright/Chromium di `https://dev.momominum.tech` pada ke-7 viewport Desktop & Tablet (termasuk assertion `getComputedStyle` Style Lock), simpan bukti skrinsut ke `~/.hermes/cache/pa-verify/dev-0.38.0/`, lalu lapor ke Owner untuk dicek langsung di tunnel DEV!

---

## 9. Gerbang Verifikasi Wajib (Unit Test, Style-Lock DOM Gate, Multi-Viewport E2E, Frame-Time Audit)

Implementasi **TIDAK BOLEH** dilaporkan selesai sebelum semua bukti objektif berikut lulus:

1. **Static & Unit Tests (`Node v20.20.2`):**
   - `python3 scripts/bump_version.py --check` -> `ok 0.38.0-alpha`
   - `npm run typecheck` -> `0 errors`
   - `npm run lint` -> `No ESLint warnings or errors`
   - `npx vitest run` -> seluruh suite terdampak + 2 suite baru (`momo-safe-flight.test.ts` & `r83-bubble-opacity.test.tsx`) **100% PASS**.
2. **Audit Copy Otomatis:**
   - Grep/assertion memastikan `TUTORIAL_COPY` memiliki **0** kemunculan `"Aku Momo"`, serta seluruh string UI siswa di `src/domain/copy/*.ts` memiliki **0** tanda kurung `()` dan **0** emoji.
3. **Automated `getComputedStyle` Style-Lock Gate (Anti-Drift Visual di Chromium Live):**
   - Skrip Playwright wajib menjalankan `page.evaluate()` dan gagal keras (`throw`) bila salah satu properti visual melenceng dari kontrak Polo Factory R8.3 + `Paket 5`:
     - `.tut-hdr__title`: `fontFamily` memuat `"Hanken Grotesk"` (**bukan** `"Bowlby One"`), `fontWeight === "800"`.
     - `.tut-card.is-open .tut-back`: `borderRadius === "18px"` (keempat sudut sama, bukan `20px 0px 0px 20px`), `backgroundColor === "rgb(246, 241, 228)"` (`#f6f1e4`), tidak ada border hitam `>= 2px`.
     - `.tut-cta-pill`: `textTransform === "none"`, `borderRadius === "999px"`, `getComputedStyle(el, "::after").content === "none"` (tidak kemasukan panah `↗` `.nb-btn`).
     - `.tut-objects__item` (Kartu 2): `borderTopWidth === "0px"`, `backgroundColor === "rgba(0, 0, 0, 0)"`, jumlah total item tepat `20`.
     - `.tut-draw__paper` (Kartu 3): `backgroundImage === "none"` (tidak bocor dot-grid `22px`), `backgroundColor === "rgb(255, 250, 240)"` (`#fffaf0`).
     - `.tut-draw .tut-tools .nb-tool.is-active` (Kartu 3): `backgroundColor === "rgb(239, 122, 55)"` (`#ef7a37`) dan `color === "rgb(255, 250, 240)"` (`#fffaf0`), serta `toolsEl.scrollHeight <= toolsEl.clientHeight + 1` (0 overflow vertikal di laptop `1280x616`).
     - `.bm-number` (`/levels`): `fontFamily` memuat `"Hanken Grotesk"` & `fontWeight === "800"`.
     - `.r83-bubble.is-visible` (`/canvas1`): `opacity === "1"` dan `backgroundColor === "rgb(200, 217, 164)"` (`#c8d9a4`).
4. **Verifikasi Geometri Multi-Viewport & Transisi (Chromium Headless pada `https://dev.momominum.tech`):**
   - Diuji pada minimal 5 viewport representatif (`1920x1080`, `1366x668`, `1280x616`, `1024x768` tablet landscape, `820x1180` tablet portrait):
     - **Tutorial Paket 5:** rasio terukur `cardRect.width / cardRect.height` berada di `1.78 .. 1.82` untuk Kartu 1, 2, dan 3; `intersectionArea(momoRect ∪ bubbleRect, activeCardRect) === 0` pada semua beat!
     - **Pilih Level (`/levels`):** ke-3 pita berada di 1 baris (`perRow === 3`), rasio `ribbonWidth / ribbonHeight` berada di `0.37 .. 0.41` di SEMUA viewport (termasuk `1366x668` & `1280x616`), 0 elemen terpotong viewport!
     - **Canvas (`/canvas1`):** Momo menghindar otomatis saat goresan dibuat mendekati titik awal Momo (`overlapWithDrawing === 0`)!
     - **Transisi Level -> Canvas & Frame-Time:** selama `startRise` menuju `/canvas1`, 0 forced layout reflow di `R83Bubble`/`MomoStage`, dan pada akhir animasi naik langit (`t = 1.65s`) awan sudah keluar penuh dari layar sebelum `CanvasScreen` tampil.
