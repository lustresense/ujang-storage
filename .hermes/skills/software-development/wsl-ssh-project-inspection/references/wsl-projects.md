# Inventarisasi Project Owner di WSL (via SSH VM→WSL)

Update terakhir: 2026-10-20. Lokasi root: `/home/user_06/projects/`.

| Nama sebutan Owner | Path asli (WSL) | Repo Git? | Catatan |
|---|---|---|---|
| "kanopi", "canopi", "yang build", "yang v0.3" | `~/projects/canoPi-desktop-source-v0.3/canopi-release-build-8fa721e/` | YA (`.git`, branch `dev`) | Tauri + Vite desktop app (`canopi-desktop@1.0.0`). Remote = path lokal Windows `D:/dadang/Codes/...` (tanpa host) → NO pushable upstream, repo dibawa dari PC lain. Ada `_upstream/oh-my-pi`, `patches/omp/`. Saat terakhir dicek: 33 file dirty di branch `dev`. |
| (wrapper v0.3) | `~/projects/canoPi-desktop-source-v0.3/canoPi-desktop-source-v0.3/` | TIDAK | Folder nested dari extract zip, **KOSONG**, sampah. |
| "khatmine", "khatmine-astrojs" | `~/projects/khatmine-astrojs/khatmine-astrojs/` | TIDAK (fatal: not a git repository) | Astro 5 + React 19 + TS 5.7 + PostgreSQL, deploy Vercel. 3 lapis API (src/pages/api, src/app/api, backend/Express). Ada `.env.local` (jangan dibuka/copy isinya). File sampah: `%USERPROFILE%`, omp-session-*.html (18MB), server-7777.log. |
| "sketchbook-universe" | `~/projects/sketchbook-universe/` | belum dicek | Belum diinspeksi. |

Artefak non-project di `~/projects/`:
- `canoPi-desktop-source-v0.3.zip` (5.4 GB) + `khatmine-nextjs.zip` (245 MB) — arsip asli, jangan dihapus tanpa izin.
- `*.zip:Zone.Identifier` — artefak metadata download Windows.
- `v9.0.0 -GPT SolxClaude.md` — catatan lepas.

## Pola yang terbukti
- Folder wrapper bernama sama berisi folder sama yang kosong → cari `.git` dengan `find <path> -maxdepth 3 -name .git -type d`, jangan asumsi folder terluar = project.
- Owner menyebut project dengan nama build/sha (mis. "8fa721e") padahal maksudnya repo penuh. Konfirmasi via isi folder, bukan nama.
- `.config/canopi` di home WSL = config aplikasi canoPi yang terpasang, bukan source.
