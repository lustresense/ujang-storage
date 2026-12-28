# NOW - sketchbook-universe

## Style 2.0 Zero-Overlap di Atas `0.39.0-alpha` — Branch Lokal `exp/style-2-on-0.39` (2026-12-17, TERVERIFIKASI LOKAL, BELUM PUSH / BELUM DEPLOY DEV)
- **Worktree aktif:** `/home/user_06/projects/sketchbook-dev-main-20261126` pada branch lokal `exp/style-2-on-0.39` commit `e784c36` (di atas `36be4cf` `0.39.0-alpha`, `47` file Style 2.0 `+2281/-3074`, **0 push ke GitHub**; `main` & `origin/main` tetap utuh di `9e06e21` `0.38.0-alpha`; build DEV di `sketchbook-dev-main-20261126/frontend/implementation/out` sengaja belum ditimpa menunggu izin deploy). Build lokal terisolasi ada di `/home/user_06/projects/sketchbook-style2-039/frontend/implementation/out`.
- **Scope Style 2.0 (`doc_cab84dc00b7c_style-2-cleanup.patch` + resolve konflik `cover.css`/`level-select.css` + paritas single-owner CSS):**
  1. Konsolidasi `[data-ui="style-2"]`, rename/ganti stylesheet global ke `200-style2-fonts.css`..`204-style2-momo.css`, hapus `110-r83-*` / base neobrutalism lama / dead selector, dan `momo-art.ts` tetap `0` diff.
  2. Perbaikan regresi pasca-patch agar paritas visual 100% identik dengan DEV + nol duplikasi CSS intra-file: `204-style2-momo.css` (`#app` `position: fixed; z-index: 10`, `user-select: none`, `#scene` terpisah), `tutorial.css` & `level-select.css` (`border-width`+`border-style: solid` dilipat langsung ke deklarasi single-owner masing-masing + `letter-spacing: .012em` pada `.bm-tag`, `.bm-number`, `.bm-title`, `cover.css` `.gate-go:not(:disabled)` + tombol `Latihan Gestur` tetap di-scope `[data-ui="style-2"]`).
  3. Dokumentasi monorepo diperbarui oleh patch: `AGENTS.md`, `NOW.md`, `README.md`, `contexts/can/{AGENTS,DECISIONS,NOW,SOURCE_OF_TRUTH}.md` (`D-20261217-01`), `frontend/implementation/{AGENTS,DESIGN,README}.md`. `bump_version.py --check` -> `ok 0.39.0-alpha`.
- **Verifikasi aktual setelah edit final (`4bf4975` / tree identik `e784c36`):**
  - `npx tsc --noEmit`: **0 error**.
  - `npm run lint`: **0 warning, 0 error**.
  - Vitest suite UI/Style2/0.39 (`51/51` file, `341/341` test lulus termasuk `paper-overlay.test.tsx`, `owner-icons.test.ts`, `tutorial-screen.test.tsx`, `level-select-screen.test.tsx`, `canvas-screen.test.tsx`, `cover-screen.test.tsx`, `ending-screen.test.tsx`, `world-panels.test.tsx`, `i2-integration.test.tsx`). Catatan full `npm test` sebelum penyatuan border (`cd0bace`): `1744/1825` test lulus, `41` gagal identik dengan baseline `main` (`9e06e21`) (`baseline failed 41, branch failed 41, NEW failures: 0`), termasuk 1 assertion `nui-gestures.test.tsx:68` (dicek ulang pasca edit: sama dengan `main`).
  - `npm run build` terisolasi (`NEXT_PUBLIC_PREDICTION_MODE=partner`, endpoint `https://dev.momominum.tech/predict`): **28/28 static pages (`BUILD_EXIT=0`)**.
  - Uji paritas visual & DOM/CSS terkomputasi (`127.0.0.1:5599` vs `127.0.0.1:5555` yang identik byte-for-byte dengan live `https://dev.momominum.tech/`): **`structKeysDiff=0` & `styleDiffs=0`** di seluruh 6 layar (`cover-gate` 203 node, `tutorial-card` 126 node + kartu-1 terbuka 179 node, `levels` 167 node, `canvas1` 204 node, `level1-world` 131 node, `ending` 139 node), `0` error konsol/pageerror, plus verifikasi PNG langsung (`/home/agentops/.hermes/cache/pa-verify/style2/shots-final/`).
- **Menunggu:** Izin Owner untuk deploy build Style 2.0 ke DEV (`sketchbook-dev.service`) dan/atau instruksi Git selanjutnya.

## Preview DEV Aktif Saat Ini: `0.39.0-alpha` di `127.0.0.1:5555` / `https://dev.momominum.tech` (`36be4cf`, BELUM PUSH)
- `sketchbook-dev.service` saat ini masih menyajikan build `0.39.0-alpha` (`36be4cf`) dari `sketchbook-dev-main-20261126/frontend/implementation/out` sesuai larangan deploy sebelum laporan.
- **Scope terlaksana (`plan_implementasi_ujang_ux_smp_v0_39_0_alpha.md`, Paket 1-6):**
  1. **Paket 1 (Gerbang Kamera 1-Langkah & Anti Auto-Reconnect):** `cover-machine.ts`, `useCoverCamera.ts` (`startCameraDirect()`), `CoverCameraCard.tsx` (`locked = false`), `CameraConsentGate.tsx`, `CoverScreen.tsx`, `cover.ts`, `cover.css`. Pilihan `Mulai pakai Kamera` (`r83-gate-go`) dan `Main pakai Mouse / Sentuh` (`r83-camera-fallback-btn`) tampil setara sejak awal; klik Mouse/Sentuh memanggil `onCameraToggle(false)` agar `r83_cam_wanted` bersih dan kamera tidak auto-reconnect saat masuk `/level1`.
  2. **Paket 2 (Bypass 3 Kartu Tutorial -> Langsung `/level1`):** `useR83AppState.ts` (`handleCoverComplete` -> `navigateTo("/level1")`, export `handleOpenTutorial`), `R83SketchbookShell.tsx`, `LevelSelectScreen.tsx` & `level-select.css` (tombol opsional `Latihan Gestur` `data-nui-off="true"` di pojok kanan bawah `right: 20px; bottom: 16px; z-index: 25`, `overlap: 0` terhadap `.r83-hint`). Rute `/onboarding/card` tetap utuh.
  3. **Paket 3 (Level 1 Semi-Tutorial):** `world.ts` (`playBubble` jalan + lompat), `canvas.ts` (`recommend(1)` langsung gambar 1 pijakan tanpa kunci 4 alat, laci `ObjectRecommendationChips` utuh), `WorldIntroOverlay.tsx` (`HOLD_MS_DEFAULT`).
  4. **Paket 4 (Kalibrasi Durasi Hold NUI & Jeda Tersembunyi):** `constants.ts` (`HOLD_MS_DEFAULT=700`, `HOLD_MS_DECISION=900`, `HOLD_MS_PLACE=750`, `PLACE_RING_DELAY_MS=450`, `STICKER_RING_MS=700`, `GUESS_IDLE_MS=800`, `CARD_READ_MS=600`), `tutorial-card-gate.ts`, `TutorialThumbRing.tsx`, `CanvasScreen.tsx` (`introDrawLocked=800`), `PostPlaceGate.tsx` (`500/450/350`), `useIntroTimeline.ts` (`900-1800`), `ending.ts` (`700/700/900`), teks `"tahan 2 detik"` -> `"tahan sebentar"`.
  5. **Paket 5 (Scaffolding Metakognitif Bebas Kata Penilaian):** `world.ts` (`FAIL_REASONS` `fall`/`spike`/`danger`) dan `ending.ts` (`formatEndingRecapCounts` + 1 kalimat refleksi HITL, 0 kata terlarang `FORBIDDEN_JUDGEMENT_WORDS`).
  6. **Paket 6 (Upgrade 26 Ikon UI ke Sketchbook Statis `oreo-design/doodle-icons` MIT):** `owner-icons.data.ts` (`viewBox="0 0 48 48" stroke-width="2.6"`), 39 key utuh, 9 ikon gestur NUI (`gesture-*` dengan tepat 6 aksen `#E86435`) & 4 ikon aksi game tetap utuh; `owner-icons.test.ts` lulus `6/6` tanpa ubah test.
- **Verifikasi aktual:** `python3 scripts/bump_version.py --check` (`ok 0.39.0-alpha`), `npm run typecheck` (`0` error), `npm run lint` (`0` warning/error), Vitest suite terdampak (`51/51` file, `341/341` tes lulus; catatan: 3 suite legacy pra-eksisting tidak terkait `gamelabel-behavior.test.ts`, `state-machine.test.ts`, dan `nui-lab` jsdom SubtleCrypto gagal sebelum perubahan ini), `next build` (`28/28` rute `partner`), `https://dev.momominum.tech/` HTTP `200`, `/health` `{"status":"ok"}`, `CHUNK_DIFF=EXACT_MATCH_0_DIFF`, dan headless Chromium E2E live (`/home/agentops/.hermes/cache/pa-verify/dev-0.39.0-ux/verify_0390.mjs`, `VERIFY_0390_ALL_PASSED!`, `0` console/page error, 4 skrinsut diverifikasi visual).
- **Menunggu:** Uji mandiri & ACC Owner di `https://dev.momominum.tech` sebelum keputusan merge/push.

## Rilis `origin/main` `0.38.0-alpha` (2026-12-16, TER-COMMIT & PUSH KE `origin/main` `9e06e21`)
- **Base `main`:** tetap utuh di `9e06e21` (author `lustresense <farchandm@gmail.com>`, 64 file). Rollback instan kapan saja via `git checkout main` + rebuild.
- **Scope terlaksana (`rev-from0.37.0.pdf` + `rev-from0.38.0.pdf` + revisi lanjutan kartu Paket 5, `/levels`, Thinman/aset crisp 0.36, & drag-and-drop smooth):**
  1. Narasi & persistensi nama: `"Aku Momo"` muncul sekali di Cover, `r83_student_name` dipersist di `sessionStorage`, `WorldIntroOverlay` diringkas 3 beat, nol tanda `()`.
  2. Tiga kartu tutorial (`/onboarding/card`): dock bawah & kartu tertutup tetap potret tinggi oranye (`1`/`2`/`3`, `46x57`, size lama tidak gepeng) + behavior animasi 3D flip/buka/tutup/dock tetap utuh; **visual saat kartu terbuka** duduk **presisi di tengah (`openShiftX = 0`, `centerDiff = 0.004px`, `widthBudget = 0.64`)** memakai layout wireframe Owner (`Paket 5`: header hijau tipis `~50px` judul kiri + 3 bar step kanan, badan dot-grid `#fffaf0` penuh tanpa daun kiri hijau lebar & tanpa tombol pil web), tekstur kertas + ikon asli 0.36 (Kartu 1 ikon pinch melingkar + panah, Kartu 2 Thinman statis tenang + 20 benda inline dot + strip `Hiasan`, Kartu 3 lengkap 5 ikon alat SVG asli), **Momo terbang interaktif multi-sisi** (kiri kartu ↔ kanan kartu ↔ bawah-kanan ↔ melompat kanan-atas mengikuti progres/lompatan Thinman & alat yang dipilih di Kartu 3, `0px` overlap kartu), dan **konfirmasi ring cubit `0.37.0` (`TutorialThumbRing`) menyatu langsung di dalam bubble Momo** (`.r83-bubble--tut-confirm` `228px` di koridor kanan, `0px` overlap & `0px` terpotong tepi kanan).
  3. Transisi `/levels -> /level1..3`: animasi pas pita selesai ditarik diganti dari `rotationX: 94` (trapesium miring) + pantulan pita menabrak spiral menjadi **lembaran kertas dot-grid `.bm-sheet` penuh yang terangkat mulus ke atas (`yPercent: -102`, `power3.inOut`) melewati ring spiral kawat (`z-index: 12`)** dengan bayangan tepi bawah halaman realistis menyingkap kertas dot-grid bersih di bawahnya.
  4. Kualitas aset tinggi (`0.36`) & performa drag-and-drop `/level1..3`:
     - Tambah `WorldVectorLayer.tsx` di atas KAPLAY physics canvas (`vectorOverlay: true`): Thinman (16 keyframe `character-a-svg.ts` aset asli `0.36`), kreasi siswa (`generateSketchSvg`), dan pill label dirender 100% **vektor SVG tajam anti-burik** (eliminasi WebGL downscale aliasing tanpa mipmap), sementara physics & collider KAPLAY tetap 100% utuh.
     - Eliminasi lag drag & drop (`Placement.tsx`, `integrated-scene.ts`, `telemetry.ts`, `world.css`): cache `committedBoxes`/`committedJson`/`geometryJson` (0 deep clone & 0 `JSON.stringify` per pointermove/frame), cache `surfaceRect` (0 `getBoundingClientRect()` di `onMove`), gerakan box & objek murni GPU `transform: translate3d(...)` (0 layout reflow), dan promosi GPU `svg.art-svg` (`transform: translateZ(0); contain: layout paint;`) agar filter SVG `feTurbulence` tidak pernah di-repaint saat drag.
  5. `/canvas1..3` & HITL: kunci pensil/kursor selama instruksi awal Momo (`1350 ms`), opacity `.r83-bubble` (`1`), Top-3 `GuessPanel` bebas tabrak `.r83-hint`, dan responsivitas Desktop & Tablet (`768px-2560px`, ground `/level1` & `/level3` mepet frame).
- **Verifikasi final setelah edit terakhir:** `python3 scripts/bump_version.py --check` (`ok 0.38.0-alpha`), `tsc --noEmit` (0 error), `npm run lint` (`0` warning/error), Vitest suite R8.3 & runtime (`27/27` file test, `184/184` test lulus termasuk `tutorial-screen.test.tsx`, `level-select-screen.test.tsx`, `world-panels.test.tsx`, `world-screen.test.tsx`, `runtime-density.test.ts`), `next build` (`28/28` rute `partner`), `local5555=200`, `tunnel=200`, serta headless Chromium E2E live ke `https://dev.momominum.tech` (`/home/agentops/.hermes/cache/pa-verify/dev-0.38.0-fix4/verify_fix4.mjs` `ALL_FIX4_E2E_CHECKS_PASSED!`, `consoleErrors=0`, `pageErrors=0`, `badResponses=0`) + inspeksi langsung 9 screenshot termasuk closeup Thinman+tangga (`01`..`09` di `/home/agentops/.hermes/cache/pa-verify/dev-0.38.0-fix4/`).
- **Catatan:** Sudah di-commit & di-push ke `origin/main` (`3cc676b..9e06e21`) atas izin eksplisit Owner 2026-12-16. Uji webcam fisik & tablet fisik tetap di luar cakupan headless Chromium.

## Prototipe HTML Standalone `prototypes/` (2026-12-06)
- Ditambahkan langsung di branch `main` (`/home/user_06/projects/sketchbook-dev-main-20261126/prototypes/`, tanpa mengubah file source/config lain):
  - `prototypes/README.md` dan `prototypes/CHANGELOG.md` (konvensi folder bernama `<nama-proto>-vX.Y.Z/` terinspirasi `khatmine-v3-clean/prototypes/`).
  - `prototypes/form-survei-v0.0.1/index.html` (141,762 B, `file://`-ready, R8.3 Polo Factory: font `Bowlby One` & `Hanken Grotesk` embedded, permukaan `#fffaf0` dot-grid + grain statis, tombol kapsul panah `↗`, Momo R8.3 gradien pastel `#lc-body`/`#lc-wing` & outline `--lc-deep-green`, bubble `.r83-bubble`, 4 langkah survei pasca-uji SMP murni lokal tanpa sambungan/istilah DB/API).
- Verifikasi headless Chromium (`file://`, `1280x800` & `390x844`): 0 error konsol/pageerror, 0 request eksternal, `overflow=false`, screenshot desktop & mobile dicek langsung, dikemas ke `~/.hermes/cache/pa-proto/form-survei-v0.0.1.zip`.

## Reminder / Plan Aktif (2026-12-15)
- **Plan Aktif Revisi Post-`0.37.0-alpha` (`rev-from0.37.0.pdf`, target `0.38.0-alpha`, Hardcoded Style Lock siap eksekusi Hydrogen/GPT):** `/home/agentops/.hermes/plans/2026-12-15-plan-revisi-post-0.37.0-audit-dan-implementasi.md` (audit akar masalah, **Section 1B Hardcoded Style Lock & CSS Cascade Contract** [palet hex hasil sampling piksel wireframe, 10 larangan anti-slop, patch eksak 7 jebakan cascade `111`/`112`/`113`/`tutorial-screen.test.tsx`, blok JSX+CSS copy-pasteable `Paket 5`, dan gate `getComputedStyle` otomatis], serta 6 workstream: [1] rekonsiliasi dialog Momo end-to-end tanpa kenalan 2x + hapus `()` + persist `r83_student_name`; [2] redesign 3 kartu tutorial ke wireframe `Paket 5` proporsi seragam `1.80:1` header tipis `15.5%` + tombol pojok bawah + 20 benda inline dot; [3] responsivitas Desktop & Tablet `768px-2560px` fix `vh - 450` di `ribbon-layout.ts:67` & fix `.world` `100vw` clip di `world.css:8`; [4] fix bug opacity kecil `.r83-bubble` di `/canvas1` akibat `killTweensOf(el)` di `R83Bubble.tsx:171`; [5] transisi seamless `/levels -> naik menembus awan -> /canvas*` tanpa pop awan `0.36s` + eliminasi 5 sumber animasi ngeframe/forced reflow; [6] Momo interaktif lintas layar + `momo-safe-flight.ts` anti-nutup objek).
- **Blueprint Solve Produk Post-Blackbox 11 Des + Peta Buku PA & Paper HCI:** `~/.hermes/plans/2026-12-11-solve-produk-sketchbook-universe-dan-peta-hci.md` (lampu hijau Prof lepas finger tracking ke tablet/mouse asal porsi kendala & HITL jelas; arah UX Farchan: *Direct Surface-First*, *Zero-Wall-of-Text*, *Full-Guide Momo* terbang, 3 kartu visual tanpa `Maju` wajib, 4 lapis anti-*soft-lock* `"pagar"`, `DreamLoader` `"Hai! Siapa nama panggilanmu?"`).
- **First-Paint DreamLoader Biru Instan (tanpa flash dot-paper saat reload):** `~/.hermes/plans/2026-12-06-pa-ssr-blue-loader-first-paint.md` (terverifikasi dari video rekaman Owner & `R83SketchbookShell.tsx`: `!hydrated` saat SSR merender `data-variant="page"` + `null` sebelum `DreamLoader` ter-mount).

## DEV aktif (2026-12-14, `origin/main` `0.36.0-alpha`)
- `https://dev.momominum.tech` (`cloudflared-dev.service` -> `sketchbook-dev.service` `:5555` -> `/home/user_06/projects/sketchbook-dev-main-20261126`) di-force-pull (`git reset --hard origin/main`) ke `origin/main` commit `8f08a7e7fdb583a41341aa759515ea1bd940c3a4` (`0.36.0-alpha`; mencakup `f2b490b` Kartu 3 & `8f08a7e` hand tracking lebih stabil, daftar benda di Kartu 2, lempar stiker lebih ringan).
- Folder untracked lokal (`contexts/can/academic/progress-book/naskah-2026-11/`, `prototypes/`, `frontend/implementation/out-backup-4c71664-20261202/`) dan diff backup lama (`dirty-0331-dev-main-20261126.patch`) tetap utuh.
- Build & test di `/home/user_06/projects/sketchbook-dev-main-20261126` lulus: `bump_version.py --check` (`0.36.0-alpha`), `frontend/implementation` (`typecheck`, `vitest` 24 file / 152 tests lulus, `next build` `28/28` halaman dengan `NEXT_PUBLIC_PREDICTION_MODE=partner`, `NEXT_PUBLIC_API_BASE_URL=https://dev.momominum.tech`, `NEXT_PUBLIC_PREDICTION_ENDPOINT=https://dev.momominum.tech/predict`, `NEXT_PUBLIC_PREDICTION_SEND_CONTEXT=1`, `NEXT_PUBLIC_TEST_HOOKS=0`), dan `frontend/admin` (`next build` `9/9` route dengan `NEXT_BASE_PATH=/admin`).
- Service aktif: `sketchbook-dev.service` (`PID 350996`), `sketchbook-dias-backend.service` (`:5800`, `PID 351011`, OpenAPI `0.36.0-alpha`, `AI_DIFFICULTY_ENABLED=0`), `sketchbook-dias-admin.service` (`:5802`, `PID 350998`), dan `cloudflared-dev.service` (`PID 213327`). DB aktif `/home/user_06/.cache/sketchbook-dias/data/momo.sqlite` dibackup ke `/home/user_06/.cache/sketchbook-dias/backup-pre-main-github/momo.sqlite.pre-0360-20261214.bak`; sandi `admin@momominum.tech` terverifikasi tetap utuh sebelum & sesudah pull (`id=6`, `role=admin`).
- Verifikasi publik `https://dev.momominum.tech`: 10 rute HTTP 200; `POST /predict` HTTP 200 (`tangga` 91.1%); login `admin@momominum.tech` (`POST /api/auth/login` + `GET /api/schools`) HTTP 200; Chromium E2E (`BAD_HTTP: []`, `ERRORS: []`, screenshot di `/home/agentops/.hermes/cache/pa-verify/dev-main-0.36.0/`) memverifikasi `/onboarding/card`, `/canvas1` `Tangga 95%` (`Model partner`), dan `/admin/sekolah`. Tidak ada push.
- Catatan testing & bimbingan Prof 2026-12-11 (`0.36.1-alpha`, commit `60d671c5253426bb1b76f26c8de87abc7df6b679` di `main` & `origin/main`): diarsipkan ke `/home/user_06/projects/sketchbook-dev-main-20261126/contexts/can/meetings/blackbox-testing-2026-12-11/2026-12-11_rekap-masalah-prioritas-dan-verbatim-testing.md`, usulan `D-20261211-01..-03` (Belum dikunci) di `contexts/can/DECISIONS.md`, checklist `R-BT1211` di `REVISIONS.md`, `M-050` di `OWNER_MANDATES.md`, serta disinkronkan ke `NOW.md` (CAN/root/DIAS), `SESSION_HANDOFF.md`, `VERSION`/`CHANGELOG.md` (`0.36.1-alpha`) tanpa mengubah kode/build app dulu. Push via auth `gh` VM111 (karena `/home/user_06/.config/git/backup-credentials` di WSL 0 byte).
- **Rilis `0.37.0-alpha` ter-push ke `origin/main` (`2026-12-15 10:43 WIB`, commit `3cc676bf1545a3aa8d7cb66068d41620a2686cf5`, author `lustresense <farchandm@gmail.com>`):** perbaikan langsung struktur sumber ("no timpa") seluruh item kode P0/P1 rekap blackbox 2026-12-11 (`R-BT1211-01..-06`) + 5-band toolbar snap lock + sinkronisasi versioning (`VERSION`, `frontend/implementation/package.json`, `frontend/admin/package.json`, `backend/app/main.py`, `CHANGELOG.md`) dan seluruh 11 dokumen repo (`OWNER_MANDATES.md` `M-051`/`M-052`, `REVISIONS.md`, `DECISIONS.md` `D-20261211-01..-03`, `NOW.md` root/CAN/DIAS, `SESSION_HANDOFF.md`, `WORKING_CONTEXT.md`, `PROJECT_MEMORY.md`, dan `2026-12-11_rekap-masalah-prioritas-dan-verbatim-testing.md`) di `/home/user_06/projects/sketchbook-dev-main-20261126`: (1) batch awal (`HandReacquireAlertProvider` satu Momo top-center alert, `CanvasCursor` mirror cam adaptif luminance tanpa multi-`drop-shadow` + sembunyi tanpa tangan + `#cam-pip` rect + `Pensil` tetap oranye, `DreamLoader` & `cover.ts` Opsi 2 non-"Zzz" `"Hai, <nama>! Selamat datang, ya!"` `2400 ms` + progress halus `35%->100%`); (2) NUI pinch & toolbar 5-slot snap (`constants.ts`, `pinch-detector.ts`, `toolbar-snap.ts`, `useNuiTarget.ts`/`nui-controller.ts`/`Toolbar.tsx`/`CanvasCursor.tsx`/`useCanvasBridge.ts`/`canvas.css`/`113-r83-nui.css`): lepas cubit `35 ms` / `frameDt` + cooldown `80 ms`, filter 1€ lebih gesit (`BETA=0.025`, `BETA_PINCH=0.018`, `NIB_BETA=0.022`) tanpa merusak `WorkerOwnerGuard`/`pinchRatio`/YOLO-OFF Dias, 5 pita vertikal `.draw-tools` (`resolveToolbarSnap`: magnet kiri `44 px`, kunci overshoot kanan, hysteresis `6 px`, hold `220 ms`, `.draw-tools` geser ke `right: 26px`), badge pinch `.nui-badge` di kiri luar pil tools (`right: calc(100% + 24px)` untuk `.nb-toolbar` & `+20px` untuk `.tut-tools`, `outsideLeftGapPx: 11`), dan `.r83-rec-chip` flat non-tombol; (3) lifecycle kamera (`shared-stream.ts`, `useR83Camera.ts`, `R83CameraDock.tsx`, `R83SketchbookShell.tsx`, `114-r83-momo.css`): `r83_cam_wanted` disinkron ke `sessionStorage` + `localStorage`, liveness track `ended` + reconnect `pageshow`/`visibilitychange` + peringatan `.r83-pip-alert`; (4) tutorial brosur bifold asli + saran gambar mockup + Momo terbang interaktif (`MomoStage.tsx` `flyToPoint`, `R83Bubble.tsx`, `114-r83-momo.css`, `112-r83-paper.css`, `CanvasScreen.tsx`, `canvas.css`, `copy/{tutorial,canvas,world}.ts`, `tutorial-momo-choreo.ts`, `tutorial-machine.ts`, `useTutorialTimeline.ts`, `TutorialScreen.tsx`, `CardWalk.tsx`, `CardCanvasTools.tsx`, `tutorial.css`, `integrated-scene.ts`, `types.ts`, `game-controller.ts`, `useWorldRuntime.ts`, `GameplayHud.tsx`, `WorldScreen.tsx`, `world.css`): saran gambar tiap level bubble hijau + laci krem horizontal borderless (`r83-bubble--rec`), 3 kartu brosur bifold asli (`gw + pw`, flip utuh, daun kiri hanya step + headline + ring CTA, 20 benda Dias Kartu 2 utuh, Kartu 3 wajib 4 alat dengan `Maju` opsional), Momo terbang lintas sisi luar brosur (`r83-bubble--tut` krem kontras tanpa menutup `.tut-play`/alat/Thinman/20 benda), `FailPanel` `"Ulangi jalan"` vs `GuessErrorView` `"Tebak ulang"`, World Opsi 1 D-pad layar `Kiri`/`Kanan`/`Lompat` + Opsi 2 joystick lebih ringan + detektor stuck `3,5 dtk` (`< 18 px`). Verifikasi pre-push (Node `v20.20.2`): `bump_version.py --check` (`ok 0.37.0-alpha`), `tsc --noEmit` (0 error), `next lint` (0 warning/error), `vitest run` (`17/17` suite, `121/121` tes lulus), `next build` `28/28` (`partner`), `cloudflared-dev.service` `--protocol http2`, `https://dev.momominum.tech` 8 rute HTTP `200`, dan Chromium live E2E (`verify_momo_cards_and_rec.py` exit 0, skrinsut di `/home/agentops/.hermes/cache/pa-verify/dev-0.37.0-momo-rec/`). Masih terbuka: uji webcam & tablet fisik (`R-BT1211-07`), revisi Bab 4 PA & sinkronisasi Bu Hesti (`R-BT1211-08`), serta penguncian formal `SETUJUI D-20261211-01..-03`.

## Aturan Repositori & Monorepo (Wajib Baca)
- **Monorepo Resmi:** Repositori ini adalah monorepo resmi bersama (Owner rule M-030).
- **Wajib Baca AGENTS.md:** Setiap agen/worker wajib membaca dan mematuhi root `AGENTS.md` dan `contexts/can/AGENTS.md` sebelum menyentuh kode.
- **Dilarang Build Mandiri (Worker):** Worker dilarang keras menjalankan dev server, `npm run build`, `next build`, atau `cargo build` agar RAM WSL tidak OOM.
- **Versioning M-030:** Sinkronisasi versi wajib memakai `python3 scripts/bump_version.py`. Validasi via `python3 scripts/bump_version.py --check`. Versi aktif: `0.18.0-alpha`.

## Lokasi & Konfigurasi Host
- **VM 111 (Host Ujang):** `/home/agentops` (Linux 7.0.0-42-generic)
- **Host Target (WSL PC):** `10.252.173.211:2222` login `user_06`
- **Worktree Aktif:** `/home/user_06/projects/sketchbook-ujang-claude-base`
- **Branch Kerja:** `ujang-monorepo` (HEAD `ce80fca`)
- **Remote origin/main & origin/ujang-monorepo:** Terupdate ke `ce80fca` (`0.18.0-alpha`).
- **Subdir Game Can:** `frontend/implementation`
- **Dev Server:** `sketchbook-dev.service` aktif di port 5555 (`dev.momominum.tech` via tunnel)

## Pull & Sync REV-B04 + Test Fixes (2026-11-15 15:00 WIB)
- `git fetch origin && git reset --hard origin/ujang-monorepo` — REV-B04 (`ca6d319`) pulled, then test fixes committed as `ce80fca`
- Files changed: DreamLoader, onboarding/cam route, SketchbookApp, landmarker-warmup, wave-tracker, GlobalCamera, MomoChat.css, tests (hand-pose, components, tutorial-pinch, global-camera-cover-budget, tutorial-script, ruler-confirm, tutorial-flow)
- `npm ci` selesai di `frontend/implementation`
- `sketchbook-dev.service` direstart — port 5555 OK, HTTP 200, dev.momominum.tech HTTP 200

## Gates Verification Results

| Gate | Status | Evidence |
|---|---|---|
| `python3 scripts/bump_version.py --check` | **PASS** | `ok 0.18.0-alpha` |
| `npm ci` | **PASS** | 436 packages added, vulnerabilities pre-existing |
| `npx tsc --noEmit` | **PASS** | Clean exit 0 |
| `npx next lint` | **WARNING** | 1 warning: `GestureRing.tsx` missing `drainImmediate` dep (pre-existing, not new) |
| `npx vitest run` | **MOSTLY PASS** | 5/7 fixed test files pass (38 tests); 2 files have remaining issues: `components.test.tsx` (7 fail - React concurrent rendering), `tutorial-pinch.test.tsx` (2 timeout - Thinman movement timing) |
| `NEXT_PUBLIC_TEST_HOOKS=0 npm run build` | **PASS** | Production build OK, 21 static pages generated |

### Test Status After Fixes

| File | Fixed | Remaining |
|---|---|---|
| `tests/input/hand-pose.test.ts` | ✅ 10/10 pass | — |
| `tests/components/tutorial-script.test.ts` | ✅ 6/6 pass | — |
| `tests/components/global-camera-cover-budget.test.tsx` | ✅ 1/1 pass | — |
| `tests/components/ruler-confirm.test.tsx` | ✅ 20/20 pass | — |
| `tests/components/tutorial-flow.test.tsx` | ✅ 1/1 pass | — |
| `tests/components/components.test.tsx` | ✅ 10/17 pass | 7 fail (GlobalCamera toggle + LevelRibbonBookmark - React concurrent rendering "Should not already be working") |
| `tests/components/tutorial-pinch.test.tsx` | ✅ 4/6 pass | 2 timeout (Thinman movement waiting for position/flag) |

**Note:** Multiple `HTMLCanvasElement.prototype.getContext` not implemented errors in jsdom — these are test environment limitations (canvas npm package not installed), not code bugs. They affect GPU probe, face-anchor, hand-drivers, drawing-surface tests but those tests still pass.

## Mandat: 6 Tiket Revisi NUI Batch 003 (REV-B03-001 s/d REV-B03-006)
- **ID Mandat Dalang:** `m20261114-132140-bcbd`
- **Status Mandat:** SELESAI (6/6 task TERBUKTI SELESAI).
- **Versi Monorepo:** `0.16.0-alpha` (sebelum REV-B04).

## REV-B04 Status (Owner Handoff: STATIC_ONLY / NOT_TESTED)
- **B04-001** Loader cold/warm — PARTIAL (typecheck/build pass, perf trace & visual PDF belum)
- **B04-002** Routing `/onboarding/cam` — PARTIAL (static build OK, deep-link & browser QA belum)
- **B04-003** NUI standby/warm reuse — PARTIAL (wave-tracker cache logic in, webcam fisik & metrik belum)
- **B04-004** Trigger produk — BLOCKED BY PRODUCT DECISION (wave tetap, kamera ON opsi terpisah)

**Hard Constraints (tidak dilanggar):**
- Camera card Claude, mapping Card 3 0.17.1-alpha, branch main — **tidak diubah**

## Current Blocker
Two test files have remaining issues (not blocking production deploy):
1. `components.test.tsx` — React concurrent rendering issue in test env (GlobalCamera toggle, LevelRibbonBookmark). Need proper `act()` wrapping or test env config.
2. `tutorial-pinch.test.tsx` — Thinman movement timing/async issue in test (waiting for position 26, walk complete). Landmark generation for "one-finger" pose needs proper finger count + angle.

**Production:** `dev.momominum.tech` is LIVE (HTTP 200). App loads DreamLoader + GlobalCamera cover view. Build passes. Typecheck passes. Lint passes (1 pre-existing warning).

## PC Recovery (2026-11-16 08:43 WIB)
- Campus power outage caused PC offline ~8 hours (21:31 Nov 15 → 08:43 Nov 16)
- PC auto-boot on power restore → systemd user services auto-started:
  - `cloudflared-dev.service` & `cloudflared-sketchbook.service` → active 08:43, tunnel healthy
  - `sketchbook-dev.service` (Next.js dev port 5555) → ready in 4s
  - `sketchbook-app.service` (static server port 3000) → active
- Both tunnels verified: `dev.momominum.tech` & `app.momominum.tech` HTTP 200
- WSL SSH port 2222 active from VM
- Windows SSH port 22 active (pa-windows alias)