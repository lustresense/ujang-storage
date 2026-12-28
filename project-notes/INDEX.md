# INDEX — Project Locator Ujang

Diperbarui: 2026-10-29 15:52 WIB
Lingkup: Proyek yang benar-benar diketahui/diakses Ujang dari VM111.

> Ini INDEX GLOBAL, hanya direktori penunjuk. Bukan sumber keputusan, bukan log pekerjaan, bukan README kedua. Isi placeholder hanya setelah diperiksa. Jangan menganggap isi template sebagai bukti runtime.

## Registry proyek

| Project ID | Alias/nama yang dikenali | Host / cara akses | Root source (asli) | README asli | CHANGELOG asli | NOW lokal di VM111 | Cek lokasi terakhir |
|---|---|---|---|---|---|---|---|
| `sketchbook-gameplay-sandbox` | Sketchbook Universe gameplay sandbox no NUI, PRD-SU-GAME-001 | WSL via SSH VM→10.252.173.211:2222 | `/home/user_06/sandboxes/sketchbook-gameplay-20261027` | `CONTRACT.md` sandbox | Master CHANGELOG tidak diubah; sandbox bukan keputusan PA | `NOW/sketchbook-gameplay-sandbox.md` | 2026-10-28; Ultra-HD Tactile Papercraft v0.0.3 (texFilter linear, pixelDensity retina, 3px ink weights, stitch insets); Level 1-3 PASS; SHA256 b4e9eaab... |
| `sketchbook-universe` | PA Sketchbook Universe | WSL via SSH VM→10.252.173.211:2222 (`wsl-pc0907`) | DEV aktif `/home/user_06/projects/sketchbook-dev-main-20261126` branch lokal `exp/style-2-on-0.39` (`e784c36`, Style 2.0 di atas `36be4cf` `0.39.0-alpha`, BELUM push / belum deploy DEV; `main` & `origin/main` tetap di `9e06e21` `0.38.0-alpha`); build lokal terisolasi `/home/user_06/projects/sketchbook-style2-039`; Worktree Ujang `/home/user_06/projects/sketchbook-ujang-claude-base` branch `ujang-monorepo` (`6d6737b`) | Canonical `README.md` + `AGENTS.md` (root & `contexts/can/`) | Monorepo `CHANGELOG.md` | `NOW/sketchbook-universe.md` | 2026-12-17 11:37 WIB; Style 2.0 zero-overlap (`style-2-cleanup.patch`, `D-20261217-01`) diterapkan & direkonsiliasi di branch lokal `exp/style-2-on-0.39` (`e784c36`, 47 file, 0 push, 0 diff `momo-art.ts`, belum deploy DEV): `200-style2-*.css`, `[data-ui="style-2"]`, single-owner CSS + paritas DEV; lulus `tsc --noEmit` (`0`), `next lint` (`0`), Vitest suite UI/Style2 (`51/51`, `341/341`; full run sblm cleanup akhir identik baseline `main` 41/41), `next build` (`28/28`), & cek paritas visual + computed-style `0` diff di seluruh 6 layar + kartu tutorial terbuka (`shots-final/`) vs build DEV aktif `127.0.0.1:5555` (`https://dev.momominum.tech`) |
| `canoPi-desktop` | canoPi Desktop (Tauri+Vite) | WSL via SSH VM→10.252.173.211:2222 | `/home/user_06/projects/canoPi-desktop-source-v0.3/canopi-release-build-8fa721e` | `/home/user_06/projects/canoPi-desktop-source-v0.3/canopi-release-build-8fa721e/README.md` | `/home/user_06/projects/canoPi-desktop-source-v0.3/canopi-release-build-8fa721e/CHANGELOG.md` | `NOW/canoPi-desktop.md` | 2026-11-02; commit `20243b1`; Waves 1-4 modular refactor complete, 179/179 tests pass, cargo check exit 0; detail NOW |
| `khatmine` | Khatmine Preact+Capacitor+Bun | WSL via SSH VM→10.252.173.211:2222 (`wsl-khatmine`) | `/home/user_06/projects/khatmine` | `/home/user_06/projects/khatmine/README.md` | `/home/user_06/projects/khatmine/CHANGELOG.md` | `~/.hermes/project-notes/NOW/khatmine.md` | 2026-11-12 06:05 WIB; Mandat m20261112-053907-73dd selesai 100% (4/4 tasks verified exit 0, commits 8b84452..2f9e5e1); detail NOW. |
| `fovene-moments-astro` | Fovene Moments Astro | WSL via `pa-windows` → `wsl.exe -d Ubuntu -u user_06` | `/home/user_06/projects/fovene-moments-astro` | `/home/user_06/projects/fovene-moments-astro/README.md` | `/home/user_06/projects/fovene-moments-astro/CHANGELOG.md` | `~/.hermes/project-notes/NOW/fovene-moments-astro.md` | 2026-10-26 16:10 WIB, SSH + wsl.exe |
|| `lumabar-open` | Lumabar Open (FOSS Windows Dock) | WSL via SSH VM→10.252.173.211:2222 | `/home/user_06/projects/lumabar-open` | `/home/user_06/projects/lumabar-open/README.md` | `/home/user_06/projects/lumabar-open/CHANGELOG.md` | `NOW/lumabar-open.md` | 2026-11-15 08:27 WIB; Topic 3865 dedicated; v0.0.2 pure native Rust (<8MB RAM, 212KB exe, Win32 AppBar + DXGI glass + native widgets); HOLD PO review |

| `ujang-watchdog` | Ujang watchdog spec v3.3 | VM111 lokal; sandbox WSL via SSH | `/home/agentops/.hermes/watchdog` | Spec lampiran di cache/documents | `/home/agentops/.hermes/watchdog/CHANGELOG.md` | `NOW/ujang-watchdog.md` | 2026-11-04; Fase0 ongoing, detail NOW |

| `dalang` | Dalang — plugin supervisi worker Hermes | VM111 lokal | `/home/agentops/.hermes/plugins/dalang` (instalasi aktif; bukan repo Git) | Belum ditemukan | Belum ditemukan | `NOW/dalang.md` | 2026-11-10; Topic 1874 (dalang-orchestrator) aktif: `20261110_190516_5d5274cf` |
| `agy-tg` | AGY Native Telegram Bridge (Go) | VM111 lokal | `/home/agentops/.hermes/agy-tg` | `/home/agentops/.hermes/agy-tg/README.md` | `/home/agentops/.hermes/agy-tg/CHANGELOG.md` | `NOW/agy-tg.md` | 2026-12-14; v0.0.16; Bundel laptop 0% ACP & 0% SQLite (`agy-tg-laptop-v0.0.16.zip`, `9.4M`, `7` file): `state.json` atomik, Auto-ON boot/logon + sleep-wake reset, Topic <-> Folder Project (`/project`/`/cd`), UI inline buttons + shortcut langsung, & live reasoning/narasi (`💭`/`🗣️`) + tombol Stop; verified VM111 (`11/11 -race`), WSL2 (`10/10` suite), & Windows native (`pa-windows`) |

## Indeks sesi AGY PA Sketchbook

Sesi AGY untuk `telegram:-1004325835124:2` diindeks terpisah pada `~/.hermes/agy-telegram-router/runtime/sessions.sqlite` (tabel `sessions` dan `active`). Ini metadata penghubung, bukan sesi native Hermes atau isi transcript. Lihat `/agy sessions` setelah router aktif.

## Telegram Topics & Session Registry

> Diperbarui otomatis: 2026-12-28 19:18 WIB | Sumber: Native Hermes state.db & gateway_routing | Status: OK

### 1. Ringkasan Topik & Sesi Aktif (NOW)

| Project / Topic | Telegram Topic Key | Session NOW | ID Native Hermes | Jumlah | Catatan singkat terakhir | Updated WIB |
|---|---|---|---|---:|---|---|
| Projects / Settings & Watchdog (Topic 1) | `telegram:-1004325835124:1` | `PRJ1-S06` | `20261228_063602_9e8b930f` | 7 | Push ulang isi .hermes kecuali env2 | 2026-12-28 06:36 WIB |
| Projects / PA Sketchbook (Topic 2) | `telegram:-1004325835124:2` | `PRJ2-S20` | `20261215_131336_7409efab` | 20 | Tinjau ulang plan revisi post-0.37.0 | 2026-12-15 13:13 WIB |
| Projects / canoPi Desktop (Topic 5) | `telegram:-1004325835124:5` | `PRJ5-S01` | `20261104_102121_86196534` | 1 | Tes pesan masuk | 2026-11-04 10:21 WIB |
| Projects / Khatmine (Topic 8) | `telegram:-1004325835124:8` | `PRJ8-S14` | `20261112_052523_c9ebee88` | 14 | Perbaiki revisi UI mobile Khatmine | 2026-11-12 05:25 WIB |
| Ujang Daily / Daily Assistant | `telegram:-1004421355449:5` | `DA-S01` | `20261102_200216_c8459f4e` | 1 | Initialize Daily Assistant skill | 2026-11-02 20:02 WIB |
| Ujang Daily / Daily Briefing | `telegram:-1004421355449:6` | `DB-S01` | `20261027_051624_2ebe334c` | 1 | Tes daily assistant | 2026-10-27 05:16 WIB |
| Ujang Daily / General | `telegram:-1004421355449:1` | `DG-S01` | `20261026_164638_b48af45b` | 1 | Cek ID grup | 2026-10-26 16:46 WIB |
| Projects (Legacy Basic Group) | `telegram:-5327996327` | `PRJ-LEGACY-S01` | `20261017_062322_a98dd366` | 1 | Lấy ID nhóm hiện tại | 2026-10-17 06:23 WIB |

### 2. Riwayat Sesi per Topik

#### Projects / Settings & Watchdog (Topic 1) (`telegram:-1004325835124:1`)

| Alias | Native Session ID | Status | Mulai WIB | Akhir WIB | Ringkasan 1 baris | Asal bukti |
|---|---|---|---|---|---|---|
| `PRJ1-S06` | `20261228_063602_9e8b930f` | NOW | 2026-12-28 06:36 WIB | — | Push ulang isi .hermes kecuali env2 | Hermes gateway_routing / state.db |
| `PRJ1-S05` | `20261117_195846_21f76b74` | ARSIP | 2026-11-17 19:58 WIB | 2026-12-28 06:36 WIB | Audit keamanan MobileCLI untuk VM111 | Hermes gateway_routing / state.db |
| `PRJ1-S04` | `20261110_075852_31e89adf` | ARSIP | 2026-11-10 07:58 WIB | 2026-11-17 19:58 WIB | Penyebab konteks compaction pengguna baru | Hermes gateway_routing / state.db |
| `PRJ1-S03` | `20261110_075614_73320b21` | ARSIP | 2026-11-10 07:56 WIB | 2026-11-10 07:58 WIB | Melanjutkan pembahasan sesi 20261110_071915_73a786d0 | Hermes gateway_routing / state.db |
| `PRJ1-S02` | `20261110_071915_73a786d0` | ARSIP | 2026-11-10 07:19 WIB | 2026-11-10 07:56 WIB | Cek session ID Farchan Deano | Hermes gateway_routing / state.db |
| `PRJ1-S01` | `20261109_140503_19721a76` | ARSIP | 2026-11-09 14:05 WIB | 2026-11-10 07:19 WIB | Informasi Lumabar smart taskbar | Hermes gateway_routing / state.db |
| `DM-1-S01` | `20261105_074034_f41f8384` | ARSIP | 2026-11-05 07:40 WIB | 2026-11-09 14:05 WIB | Pengalihan chat project plugin watchdog | Hermes gateway_routing / state.db |

#### Projects / PA Sketchbook (Topic 2) (`telegram:-1004325835124:2`)

| Alias | Native Session ID | Status | Mulai WIB | Akhir WIB | Ringkasan 1 baris | Asal bukti |
|---|---|---|---|---|---|---|
| `PRJ2-S20` | `20261215_131336_7409efab` | NOW | 2026-12-15 13:13 WIB | — | Tinjau ulang plan revisi post-0.37.0 | Hermes gateway_routing / state.db |
| `PRJ2-S19` | `20261126_145606_c983f575` | ARSIP | 2026-11-26 14:56 WIB | 2026-12-15 13:13 WIB | Lanjutkan pemasangan routing Telegram ke AGY CLI | Hermes gateway_routing / state.db |
| `PRJ2-S18` | `20261117_102320_8b5a4dff` | ARSIP | 2026-11-17 10:23 WIB | 2026-11-26 14:56 WIB | Perbaiki import 9router dan route login | Hermes gateway_routing / state.db |
| `PRJ2-S17` | `20261116_095503_9cac131e` | ARSIP | 2026-11-16 09:55 WIB | 2026-11-17 10:23 WIB | Integrate NUI Lab into ujang-monorepo and deploy | Hermes gateway_routing / state.db |
| `PRJ2-S16` | `20261115_212527_0232743e` | ARSIP | 2026-11-15 21:25 WIB | 2026-11-16 09:55 WIB | Update index pull ujang-monorepo deploy dev | Hermes gateway_routing / state.db |
| `PRJ2-S15` | `20261115_021431_31288b60` | ARSIP | 2026-11-15 02:14 WIB | 2026-11-15 21:25 WIB | Friendly greeting | Hermes gateway_routing / state.db |
| `PRJ2-S14` | `20261114_063848_48da5d66` | ARSIP | 2026-11-14 06:38 WIB | 2026-11-15 02:14 WIB | Daftar kebutuhan icon gestur jari | Hermes gateway_routing / state.db |
| `PRJ2-S13` | `20261112_162242_9aa3d097` | ARSIP | 2026-11-12 16:22 WIB | 2026-11-14 06:38 WIB | Lanjutan pembahasan sesi PA | Hermes gateway_routing / state.db |
| `PRJ2-S12` | `20261111_175904_c84e5168` | ARSIP | 2026-11-11 17:59 WIB | 2026-11-12 16:22 WIB | Analisis kode board.py | Hermes gateway_routing / state.db |
| `PRJ2-S11` | `20261111_152001_6bcd5346` | ARSIP | 2026-11-11 15:20 WIB | 2026-11-11 17:59 WIB | Lanjutkan mandat revisi NUI PA Sketchbook Universe | Hermes gateway_routing / state.db |
| `PRJ2-S10` | `20261111_080052_239a83` | ARSIP | 2026-11-11 08:00 WIB | 2026-11-11 15:20 WIB | Solusi Farchan Deano dengan PowerShell | Hermes gateway_routing / state.db |
| `PRJ2-S09` | `20261111_073900_daa44f7b` | ARSIP | 2026-11-11 07:39 WIB | 2026-11-11 08:15 WIB | Eksekusi mandat PA Sketchbook Universe | Hermes gateway_routing / state.db |
| `PRJ2-S08` | `20261110_220134_cb691b19` | ARSIP | 2026-11-10 22:01 WIB | 2026-11-11 07:39 WIB | Verifikasi implementasi mandat terakhir dan revisi pa | Hermes gateway_routing / state.db |
| `PRJ2-S07` | `20261110_194357_d3e318e2` | ARSIP | 2026-11-10 19:43 WIB | 2026-11-10 22:01 WIB | Lanjutkan implementasi PA Sketchbook Universe | Hermes gateway_routing / state.db |
| `PRJ2-S06` | `20261110_181138_f3da5b12` | ARSIP | 2026-11-10 18:11 WIB | 2026-11-10 19:43 WIB | Eksekusi PA Sketchbook Universe PRJ2-S05 | Hermes gateway_routing / state.db |
| `PRJ2-S05` | `20261110_163346_3f174e2f` | ARSIP | 2026-11-10 16:33 WIB | 2026-11-10 18:11 WIB | Audit visual screenshot 1-5, kemudi sudut speedometer, Awwwards transition, revisi rencana MD 100% matang | Hermes gateway_routing / state.db |
| `PRJ2-S04` | `20261110_150606_e40c159a` | ARSIP | 2026-11-10 15:06 WIB | 2026-11-10 16:33 WIB | Audit & revisi visual NUI PA (kamera bottom-left, animasi kartu, hint drag) | Hermes gateway_routing / state.db |
| `PRJ2-S03` | `20261110_122030_4c5f0d36` | ARSIP | 2026-11-10 12:20 WIB | 2026-11-10 15:06 WIB | Tambahkan sesi Farchan Deano ke indeks | Hermes gateway_routing / state.db |
| `PRJ2-S02` | `20261109_134817_09c138ca` | ARSIP | 2026-11-09 13:48 WIB | 2026-11-10 12:20 WIB | [Farchan Deano] jang ini session pa, masukin… | Hermes gateway_routing / state.db |
| `PRJ2-S01` | `20261104_101810_cb006b08` | ARSIP | 2026-11-04 10:18 WIB | 2026-11-09 13:48 WIB | Tes pesan Farchan Deano | Hermes gateway_routing / state.db |

#### Projects / canoPi Desktop (Topic 5) (`telegram:-1004325835124:5`)

| Alias | Native Session ID | Status | Mulai WIB | Akhir WIB | Ringkasan 1 baris | Asal bukti |
|---|---|---|---|---|---|---|
| `PRJ5-S01` | `20261104_102121_86196534` | NOW | 2026-11-04 10:21 WIB | — | Tes pesan masuk | Hermes gateway_routing / state.db |

#### Projects / Khatmine (Topic 8) (`telegram:-1004325835124:8`)

| Alias | Native Session ID | Status | Mulai WIB | Akhir WIB | Ringkasan 1 baris | Asal bukti |
|---|---|---|---|---|---|---|
| `PRJ8-S14` | `20261112_052523_c9ebee88` | NOW | 2026-11-12 05:25 WIB | — | Perbaiki revisi UI mobile Khatmine | Hermes gateway_routing / state.db |
| `PRJ8-S13` | `20261111_182451_aafdeefe` | ARSIP | 2026-11-11 18:24 WIB | 2026-11-12 05:25 WIB | Eksekusi 13 item revisi UI mobile Khatmine via Dalang mandat | Hermes gateway_routing / state.db |
| `PRJ8-S12` | `20261110_205427_bc66ba3a` | ARSIP | 2026-11-10 20:54 WIB | 2026-11-11 18:24 WIB | Lanjutkan proyek khatmine revisi UI mobile | Hermes gateway_routing / state.db |
| `PRJ8-S11` | `20261110_201408_0f2cadec` | ARSIP | 2026-11-10 20:14 WIB | 2026-11-10 20:54 WIB | [Farchan Deano] harusnya lu bahas ini ' | Hermes gateway_routing / state.db |
| `PRJ8-S10` | `20261110_110250_c46c0470` | ARSIP | 2026-11-10 11:02 WIB | 2026-11-10 20:14 WIB | Cari keberadaan Farchan Deano | Hermes gateway_routing / state.db |
| `PRJ8-S09` | `20261110_103712_910e73e3` | ARSIP | 2026-11-10 10:37 WIB | 2026-11-10 11:02 WIB | Melanjutkan pembahasan Farchan Deano | Hermes gateway_routing / state.db |
| `PRJ8-S08` | `20261110_065837_04013aab` | ARSIP | 2026-11-10 06:58 WIB | 2026-11-10 10:37 WIB | Identify Farchan Deano | Hermes gateway_routing / state.db |
| `PRJ8-S07` | `20261110_063427_53ce4bd6` | ARSIP | 2026-11-10 06:34 WIB | 2026-11-10 06:58 WIB | Lanjutkan percakapan sebelumnya | Hermes gateway_routing / state.db |
| `PRJ8-S06` | `20261110_060715_5e3ba38a` | ARSIP | 2026-11-10 06:07 WIB | 2026-11-10 06:34 WIB | Melanjutkan sesi Farchan Deano | Hermes gateway_routing / state.db |
| `PRJ8-S05` | `20261109_150806_f77872b5` | ARSIP | 2026-11-09 15:08 WIB | 2026-11-10 06:07 WIB | Melanjutkan percakapan Farchan Deano | Hermes gateway_routing / state.db |
| `PRJ8-S04` | `20261108_191533_bc598d2c` | ARSIP | 2026-11-08 19:15 WIB | 2026-11-09 15:08 WIB | Aktifkan session khatmine | Hermes gateway_routing / state.db |
| `PRJ8-S03` | `20261105_132001_9b2e3ca6` | ARSIP | 2026-11-05 13:20 WIB | 2026-11-08 19:15 WIB | Cari sesi khatmine sebelumnya | Hermes gateway_routing / state.db |
| `PRJ8-S02` | `20261105_125521_e510d0` | ARSIP | 2026-11-05 12:55 WIB | 2026-11-05 13:20 WIB | Orkestrasi migrasi dan modularisasi tech stack | Hermes gateway_routing / state.db |
| `PRJ8-S01` | `20261104_102241_46373455` | ARSIP | 2026-11-04 10:22 WIB | 2026-11-05 12:57 WIB | Chat connection test | Hermes gateway_routing / state.db |

#### Ujang Daily / Daily Assistant (`telegram:-1004421355449:5`)

| Alias | Native Session ID | Status | Mulai WIB | Akhir WIB | Ringkasan 1 baris | Asal bukti |
|---|---|---|---|---|---|---|
| `DA-S01` | `20261102_200216_c8459f4e` | NOW | 2026-11-02 20:02 WIB | — | Initialize Daily Assistant skill | Hermes gateway_routing / state.db |

#### Ujang Daily / Daily Briefing (`telegram:-1004421355449:6`)

| Alias | Native Session ID | Status | Mulai WIB | Akhir WIB | Ringkasan 1 baris | Asal bukti |
|---|---|---|---|---|---|---|
| `DB-S01` | `20261027_051624_2ebe334c` | NOW | 2026-10-27 05:16 WIB | — | Tes daily assistant | Hermes gateway_routing / state.db |

#### Ujang Daily / General (`telegram:-1004421355449:1`)

| Alias | Native Session ID | Status | Mulai WIB | Akhir WIB | Ringkasan 1 baris | Asal bukti |
|---|---|---|---|---|---|---|
| `DG-S01` | `20261026_164638_b48af45b` | NOW | 2026-10-26 16:46 WIB | — | Cek ID grup | Hermes gateway_routing / state.db |

#### Projects (Legacy Basic Group) (`telegram:-5327996327`)

| Alias | Native Session ID | Status | Mulai WIB | Akhir WIB | Ringkasan 1 baris | Asal bukti |
|---|---|---|---|---|---|---|
| `PRJ-LEGACY-S01` | `20261017_062322_a98dd366` | NOW | 2026-10-17 06:23 WIB | — | Lấy ID nhóm hiện tại | Hermes gateway_routing / state.db |

### 3. Unassigned / Legacy DM Sessions

> Sesi historis 1-on-1 DM Telegram (`chat_id: 931592129`). Dipertahankan sebagai arsip, tidak dipindahkan ke grup.

| Alias | Native Session ID | Telegram Key | Status | Mulai WIB | Ringkasan 1 baris | Asal bukti |
|---|---|---|---|---|---|---|
| `DM-20966-S01` | `20261123_142306_c506cee0` | `telegram:931592129:20966` | NOW | 2026-11-23 14:23 WIB | Tes pesan masuk #2 | Hermes state.db / transcript |
| `DM-3865-S01` | `20261115_075315_af5a931d` | `telegram:-1004325835124:3865` | NOW | 2026-11-15 07:53 WIB | Buat ulang project lu mabar identik | Hermes state.db / transcript |
| `DM-1874-S01` | `20261110_190516_5d5274cf` | `telegram:-1004325835124:1874` | NOW | 2026-11-10 19:05 WIB | Update proyek dalang-orch | Hermes state.db / transcript |
| `DM-7-S01` | `20261110_132128_06f96d9c` | `telegram:-1004421355449:7` | NOW | 2026-11-10 13:21 WIB | Pencarian alarm yang hilang | Hermes state.db / transcript |
| `DM-20660-S01` | `20261106_070126_5c98b9e3` | `telegram:931592129:20660` | NOW | 2026-11-06 07:01 WIB | Clarify meaning of jang | Hermes state.db / transcript |
| `DM-20409-S01` | `20261104_194124_9ff0a3d8` | `telegram:931592129:20409` | NOW | 2026-11-04 19:41 WIB | Riset gesture NUI PA & evaluasi watchdog | Hermes state.db / transcript |
| `DM-20231-S01` | `20261104_105301_4d4d11cd` | `telegram:931592129:20231` | NOW | 2026-11-04 10:53 WIB | Initial connection test #2 | Hermes state.db / transcript |
| `DM-16939-S09` | `20261104_072327_0c3450` | `telegram:931592129:16939` | ARSIP | 2026-11-04 07:23 WIB | Belum diringkas | Hermes state.db / transcript |
| `DM-20069-S01` | `20261104_065349_1cce7fab` | `telegram:931592129:20069` | NOW | 2026-11-04 06:53 WIB | Inquiry about jang | Hermes state.db / transcript |
| `DM-16939-S08` | `20261103_222123_2408ba` | `telegram:931592129:16939` | ARSIP | 2026-11-03 22:21 WIB | Belum diringkas | Hermes state.db / transcript |
| `DM-16939-S07` | `20261103_175553_01dfc5` | `telegram:931592129:16939` | ARSIP | 2026-11-03 17:55 WIB | Belum diringkas | Hermes state.db / transcript |
| `DM-16939-S06` | `20261103_173747_6962aa` | `telegram:931592129:16939` | ARSIP | 2026-11-03 17:37 WIB | Belum diringkas | Hermes state.db / transcript |
| `DM-16939-S05` | `20261103_130844_72441510` | `telegram:931592129:16939` | NOW | 2026-11-03 13:08 WIB | Pulihkan infrastruktur, koordinasikan 8 worker, versioning branch can | Hermes state.db / transcript |
| `DM-16939-S04` | `20261103_130812_7333ee0c` | `telegram:931592129:16939` | ARSIP | 2026-11-03 13:08 WIB | Belum diringkas | Hermes state.db / transcript |
| `DM-16939-S03` | `20261103_125351_18020e3f` | `telegram:931592129:16939` | ARSIP | 2026-11-03 12:53 WIB | Eksekusi mandat Ujang recovery 8 worker | Hermes state.db / transcript |
| `DM-15833-S03` | `20261102_160156_a675ac` | `telegram:931592129:15833` | ARSIP | 2026-11-02 16:01 WIB | Belum diringkas | Hermes state.db / transcript |
| `DM-13542-S02` | `20261102_141353_1763713d` | `telegram:931592129:13542` | NOW | 2026-11-02 14:13 WIB | Investigasi Mushaf Makkah untuk Khatmine | Hermes state.db / transcript |
| `DM-18822-S01` | `20261101_220011_bd4d5154` | `telegram:931592129:18822` | NOW | 2026-11-01 22:00 WIB | Konfigurasi model 9router Zed AI | Hermes state.db / transcript |
| `DM-13872-S02` | `20261031_142856_a825bce4` | `telegram:931592129:13872` | NOW | 2026-10-31 14:28 WIB | Export session ID to markdown | Hermes state.db / transcript |
| `DM-18184-S01` | `20261031_081901_4e748335` | `telegram:931592129:18184` | NOW | 2026-10-31 08:19 WIB | Sapaan santai bahasa Jawa | Hermes state.db / transcript |
| `DM-16939-S02` | `20261031_081555_3704356b` | `telegram:931592129:16939` | ARSIP | 2026-10-31 08:15 WIB | [Note: model was just switched from… | Hermes state.db / transcript |
| `DM-18080-S01` | `20261030_223038_691d4c3b` | `telegram:931592129:18080` | NOW | 2026-10-30 22:30 WIB | Pengerjaan tugas terminal VS Code | Hermes state.db / transcript |
| `DM-17634-S01` | `20261029_164301_faccf144` | `telegram:931592129:17634` | NOW | 2026-10-29 16:43 WIB | https://github.com/SehajveerSingh2005/bloom | Hermes state.db / transcript |
| `DM-15833-S02` | `20261029_123522_42a9b896` | `telegram:931592129:15833` | NOW | 2026-10-29 12:35 WIB | Lanjut wireframe CodeMirror 6 canopi-dev | Hermes state.db / transcript |
| `DM-16939-S01` | `20261027_215832_7c873700` | `telegram:931592129:16939` | ARSIP | 2026-10-27 21:58 WIB | Halo greeting conversation | Hermes state.db / transcript |
| `DM-16911-S01` | `20261027_212351_f78aae4b` | `telegram:931592129:16911` | NOW | 2026-10-27 21:23 WIB | Kontrol gerakan stickman ke bendera | Hermes state.db / transcript |
| `DM-16300-S01` | `20261027_091511_eb96df8d` | `telegram:931592129:16300` | NOW | 2026-10-27 09:15 WIB | Tes koneksi sistem | Hermes state.db / transcript |
| `DM-16287-S01` | `20261027_091439_ec3700c4` | `telegram:931592129:16287` | NOW | 2026-10-27 09:14 WIB | Eksekusi gameplay Sketchbook Universe Level 1 | Hermes state.db / transcript |
| `DM-16283-S01` | `20261027_091353_9ffd8ece` | `telegram:931592129:16283` | NOW | 2026-10-27 09:13 WIB | Perbaiki login captive portal VM 222 | Hermes state.db / transcript |
| `DM-15833-S04` | `20261025_153402_afc4d7c7` | `telegram:931592129:15833` | ARSIP | 2026-10-25 15:34 WIB | Testing chat response | Hermes state.db / transcript |
| `DM-15527-S01` | `20261024_205337_365186bb` | `telegram:931592129:15527` | NOW | 2026-10-24 20:53 WIB | Initial connection test | Hermes state.db / transcript |
| `DM-15519-S01` | `20261024_205316_2ac73d88` | `telegram:931592129:15519` | NOW | 2026-10-24 20:53 WIB | Otomatisasi backup Duplicacy dan migrasi WSL #2 | Hermes state.db / transcript |
| `DM-15496-S01` | `20261024_205033_23fa9d00` | `telegram:931592129:15496` | NOW | 2026-10-24 20:50 WIB | Otomatisasi backup Duplicacy dan migrasi WSL | Hermes state.db / transcript |
| `DM-15329-S01` | `20261022_145106_a8420490` | `telegram:931592129:15329` | NOW | 2026-10-22 14:51 WIB | Cek status SSH WSL | Hermes state.db / transcript |
| `DM-15229-S01` | `20261022_035034_83d01017` | `telegram:931592129:15229` | NOW | 2026-10-22 03:50 WIB | Lanjutkan khatmine tunnel mati | Hermes state.db / transcript |
| `DM-14434-S01` | `20261021_110128_c0338868` | `telegram:931592129:14434` | NOW | 2026-10-21 11:01 WIB | Check WSL project for fovene moments folder | Hermes state.db / transcript |
| `DM-14151-S01` | `20261020_203215_c0a150a6` | `telegram:931592129:14151` | NOW | 2026-10-20 20:32 WIB | jang lu inget canopi ga? lu cek di wsl project… | Hermes state.db / transcript |
| `DM-14111-S01` | `20261020_162520_5996866a` | `telegram:931592129:14111` | NOW | 2026-10-20 16:25 WIB | coba scrapping ethol.pens.ac.id dan cek ada API… | Hermes state.db / transcript |
| `DM-13872-S03` | `20261020_143019_1db30cb0` | `telegram:931592129:13872` | ARSIP | 2026-10-20 14:30 WIB | jang bisa ga ya lu benahin notion gw gitu? jadi… | Hermes state.db / transcript |
| `DM-13542-S03` | `20261020_052001_9b43d99f` | `telegram:931592129:13542` | ARSIP | 2026-10-20 05:20 WIB | Greeting and conversation start | Hermes state.db / transcript |
| `DM-10888-S01` | `20261018_114325_87604315` | `telegram:931592129:10888` | NOW | 2026-10-18 11:43 WIB | Job Watch Daily Surabaya remote | Hermes state.db / transcript |
| `DM-13077-S02` | `20261017_091720_648d68e1` | `telegram:931592129:13077` | ARSIP | 2026-10-17 09:17 WIB | Belum diringkas | Hermes state.db / transcript |
| `DM-13077-S01` | `20261017_091657_f7fd79a6` | `telegram:931592129:13077` | NOW | 2026-10-17 09:16 WIB | Penulisan sintaks kode | Hermes state.db / transcript |
| `DM-10387-S01` | `20261001_081104_4546f00f` | `telegram:931592129:10387` | NOW | 2026-10-01 08:11 WIB | Ingatkan folder airs demo | Hermes state.db / transcript |
| `DM-9040-S01` | `20260923_212348_35e05cd1` | `telegram:931592129:9040` | NOW | 2026-09-23 21:23 WIB | Belum diringkas | Hermes state.db / transcript |
| `DM-8784-S01` | `20260917_194217_aad0b3df` | `telegram:931592129:8784` | NOW | 2026-09-17 19:42 WIB | Nilai kesulitan course GCI World | Hermes state.db / transcript |
| `DM-8453-S01` | `20260913_054202_57c1be78` | `telegram:931592129:8453` | NOW | 2026-09-13 05:42 WIB | Analisis game literasi AI remaja | Hermes state.db / transcript |
| `DM-7924-S01` | `20260905_205157_b6ee8897` | `telegram:931592129:7924` | NOW | 2026-09-05 20:51 WIB | PA Sketchbook: SVG onboarding & stabilizer | Hermes state.db / transcript |
| `DM-7697-S01` | `20260905_155748_cfcfe7f5` | `telegram:931592129:7697` | NOW | 2026-09-05 15:57 WIB | Model yang digunakan | Hermes state.db / transcript |
| `DM-7239-S01` | `20260903_093302_15a4c56b` | `telegram:931592129:7239` | NOW | 2026-09-03 09:33 WIB | Bantu Digital Marketing | Hermes state.db / transcript |
| `DM-7083-S01` | `20260902_134758_15d1cdc5` | `telegram:931592129:7083` | NOW | 2026-09-02 13:47 WIB | Cek Jang masuk atau tidak | Hermes state.db / transcript |
| `DM-6098-S01` | `20260828_181234_7bab5f53` | `telegram:931592129:6098` | NOW | 2026-08-28 18:12 WIB | Uji respons percakapan | Hermes state.db / transcript |
| `DM-5677-S01` | `20260827_184326_571ca90d` | `telegram:931592129:5677` | NOW | 2026-08-27 18:43 WIB | Tes | Hermes state.db / transcript |
| `DM-5672-S01` | `20260827_183941_6e40a7c8` | `telegram:931592129:5672` | NOW | 2026-08-27 18:39 WIB | PA HITL | Hermes state.db / transcript |
| `DM-5650-S01` | `20260827_183706_7f0a7ea0` | `telegram:931592129:5650` | NOW | 2026-08-27 18:37 WIB | Discuss domain | Hermes state.db / transcript |
| `DM-ROOT-S04` | `20260827_180236_82bd28a0` | `telegram:931592129` | NOW | 2026-08-27 18:02 WIB | Setup OmniRoute terisolasi aman | Hermes state.db / transcript |
| `DM-ROOT-S03` | `20260824_121038_66b1b09b` | `telegram:931592129` | ARSIP | 2026-08-24 12:10 WIB | Establish orchestrator role boundaries | Hermes state.db / transcript |
| `DM-ROOT-S02` | `20260824_102233_d16e1b6e` | `telegram:931592129` | ARSIP | 2026-08-24 10:22 WIB | Konfirmasi pemahaman soal masalah | Hermes state.db / transcript |
| `DM-ROOT-S01` | `20260823_165730_62610beb` | `telegram:931592129` | ARSIP | 2026-08-23 16:57 WIB | Tanya siapa saya | Hermes state.db / transcript |

### 4. Metadata & Housekeeping Registry

- **Registry source:** Native Hermes session store (`state.db`) & gateway routing table (`gateway_routing`). File `INDEX.md` adalah proyeksi/cache deterministik.
- **Active routing:** Per `(profile, platform=telegram, chat_id, thread_id)`. Tiap forum topic supergroup terisolasi permanen.
- **Last sync:** 2026-12-28 19:18 WIB | **Sync status:** `OK` | **Last error:** `None`
- **Legend:** `NOW` = Terikat aktif ke Topic saat ini; `ARSIP` = Riwayat historis; `UNKNOWN` = Belum teridentifikasi; `RESTORED` = Sesi lama diikat kembali.
- **Housekeeping rules:** Penulisan atomik via `INDEX.md.tmp` + `os.replace`, eksklusif dengan flock `INDEX.md.lock`. Jangan edit manual tabel ini saat gateway aktif.
- **CLI Query:** Cek status aktif kapan saja dengan `python3 ~/.hermes/scripts/session_registry_manager.py current`.

## Catatan otoritas / konflik sumber

- `sketchbook-universe`: Monorepo resmi aktif. **Wajib membaca `AGENTS.md` (root monorepo) dan `contexts/can/AGENTS.md`** sebelum bekerja untuk mematuhi aturan repository bersama: batas kepemilikan (`frontend/implementation/` Can vs `backend/`/`frontend/admin/` Dias), pencegahan modifikasi sepihak kontrak API/kode pemilik lain, alur rilis/push, serta kepatuhan mandat versioning global M-030 (`VERSION`, `python3 scripts/bump_version.py`, dan `CHANGELOG.md` entri teratas). CHANGELOG.md WSL tidak otomatis identik dengan keputusan PA resmi di ChatGPT Project Sources. Salinan bertanda `shadow` atau `salinan audit` bukan master approved. NOW tidak mengesahkan keputusan baru tanpa bukti commit/tes.
- `khatmine`: Source resmi di `/home/user_06/projects/khatmine` (wrapper lama `khatmine-astrojs` sudah dihapus); Git root langsung di `/home/user_06/projects/khatmine`.
- Proyek lain mengikuti kebijakan changelog aslinya (release/Keep a Changelog untuk canoPi/fovene/khatmine, bukan keputusan produk PA).

## Aturan pemeliharaan

- INDEX diubah hanya jika proyek/alias, path, sumber otoritatif, atau cara akses berubah dan telah diverifikasi; bukan tiap pesan.
- README dan CHANGELOG tidak disalin ke VM111. NOW menyimpan status kerja saat ini, bukan keputusan produk.
- Tidak ada credential, secret, token, key, password, isi session, data pribadi, atau dump log dalam dokumen.
- Jangan aktifkan kembali `ai-projectmemo`. Repo memo khusus dan skill `project-memo` adalah rancangan historis yang telah ditinggalkan Owner. GitHub repository **source code** proyek tetap digunakan seperti biasa.

## Aturan Versioning & Dokumentasi Wajib (Global — Semua Proyek)

- **Versioning kode/rilis di `CHANGELOG.md` wajib mulai dari `0.0.1` (`0.0.x`).** Tidak langsung naik ke beta/rilis tanpa izin eksplisit Owner; format kumulatif terbaru di atas.
- **`NOW/<id>.md` TIDAK ada versioning** — murni snapshot status operasional terkini yang terus ditimpa di tempat (*in-place*, tanpa tumpuk riwayat).
- **`INDEX.md`** locator global penunjuk proyek.
- **Setiap kali ada perubahan proyek**, Ujang WAJIB otomatis mengupdate `CHANGELOG.md`, `NOW`, dan `INDEX` secara otonom tanpa menunggu disuruh.
- Aturan ini berlaku untuk **seluruh proyek** di registry INDEX ini (canoPi, PA Sketchbook, Khatmine, Fovene, dan proyek baru yang ditambahkan).
