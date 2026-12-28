# HASIL AUDIT NETRAL & KOMPREHENSIF CABANG MONOREPO: `test` vs `monorepo`

**Tanggal Audit:** 9 November 2026  
**Metode:** Read-Only Factual Audit, Git Introspection & Semantic Verification  
**Repositori Target:** `https://github.com/lustresense/hitl-momo.git`  
**Repositori Pembanding:** `https://github.com/MuhammadDias/HITL.git`  

---

## 1. Identifikasi & Provenance Komit

| Parameter | Cabang `test` | Cabang `monorepo` |
|---|---|---|
| **Commit SHA** | `7c563def88b5cfbc903f8eb97948942890d20a17` | `7803189601182f7fab8ace815165cdffde4e3cc8` |
| **Author** | `lustresense <farchandm@gmail.com>` | `Ujang VM111 <agentops@vm111.local>` |
| **Tanggal Commit** | Mon Nov 9 16:33:06 2026 +0700 | Mon Nov 9 16:03:41 2026 +0700 |
| **Lingkungan Pembuatan** | Host Windows (`E:/College/...`, tercatat di `docs/migration/FINAL_REPORT.md`) | Host WSL Linux (`/home/user_06/...`, tercatat di `docs/migration/FINAL_REPORT.md`) |
| **Pelaksana Terbukti** | **OMP (OpenCode / Windows)** | **Ujang (Hermes / WSL)** |
| **Parent Commit** | `ed5ea60` (Commit lama `main` 4 Agustus 2026) | `b2d79c7` (Root commit staging independen) |
| **Commit Can Asal** | `54ebec1830760fe0b692d7a40b25ceb041bfdef9` (4 November 2026) | `8bc364021de741d0a296fab41e845ac2b9767f14` (9 November 2026) |
| **Commit Dias Asal** | `81bab5eba9364d1daede82a5904c1a6e31f3553a` | `4cbb4f76cb1923867bd655eb94a347039de94bb0` |

---

## 2. Perbandingan Faktual Berdasarkan Mandat V3

### A. Frontend Game Siswa (`frontend/implementation/`)

| Aspek Pengujian | Cabang `test` (OMP) | Cabang `monorepo` (Ujang) | Fakta Baseline `origin/can` |
|---|---|---|---|
| **Jarak Riwayat dari Baseline** | **Tertinggal 77 komit** (berasal dari commit 4 Nov 2026 `54ebec1`) | **Sesuai baseline terbaru** (`8bc3640`) + layer REST API | Baseline terkini `can` adalah `8bc3640` |
| **Status PRD 0.0.16 (Seksi 13)** | **TIDAK ADA** (tertinggal sebelum PRD disahkan) | **LENGKAP 100%** | Disahkan di commit `8926992` |
| - `CenterOfPage.tsx` (Penutup) | Tidak ada | Ada (`src/components/ending/`) | Ada |
| - `BookFlip.tsx` (Transisi) | Tidak ada | Ada (`src/components/ui/`) | Ada |
| - `ThumbConfirm.tsx` (NUI) | Tidak ada | Ada (`src/components/ui/`) | Ada |
| - `MomoGuessChat.tsx` (Chat) | Tidak ada | Ada (`src/components/prediction/`) | Ada |
| - Modular CSS Token (`styles/*.css`) | Tidak ada (masih `globals.css` lama) | Ada (17 file modular partials) | Ada |
| **Integrasi REST API Client** | **TIDAK ADA** (`src/api/` kosong) | **LENGKAP** (`http-client`, `classroom-client`, `submission-client`, `outbox`, `submission-adapter`) | Sesuai desain Bagian II MASTER REST API |
| **Jumlah File Tes Vitest** | **49 file** | **100 file** | 99 file di `8bc3640` |
| **Jumlah Tes Unit PASS** | 329 tests (versi lama) | **667/667 tests PASS** | 646 tests di `8bc3640` |
| **Build Static Export** | Belum diuji di PRD baru | **16/16 halaman static export clean** | Clean |

---

### B. Backend FastAPI & Admin Dashboard Dias

| Aspek | Cabang `test` (OMP) | Cabang `monorepo` (Ujang) | Evaluasi Objektif |
|---|---|---|---|
| **FastAPI Backend (`backend/app/`)** | Lengkap (`main.py`, `classroom.py`, `dashboard.py`, `db.py`, `inference.py`, `reports.py`) | Lengkap (`main.py`, `classroom.py`, `dashboard.py`, `db.py`, `inference.py`, `reports.py`) | **Imbang (Keduanya utuh)** |
| **Backend Dockerfile** | **Ada** (`backend/Dockerfile`, 28 baris) | Belum ada file Dockerfile mandiri | **`test` lebih unggul di poin ini** |
| **Admin Dashboard (`frontend/admin/`)** | Lengkap, Next.js build clean | Lengkap, Next.js build clean (7 halaman) | **Imbang (Keduanya build clean)** |
| **Admin Dockerfile** | **Ada** (`frontend/admin/Dockerfile`, 31 baris) | Belum ada file Dockerfile mandiri | **`test` lebih unggul di poin ini** |
| **Model Weights (`weights/`)** | 5 model Keras (`model_1`, `model_2`, `model_4`, `model_5`) | 5 model Keras yang sama | **Imbang (Keduanya utuh)** |
| **Training Scripts (`train/`)** | 3 script training (`01`, `02`, `06`) | 3 script training yang sama | **Imbang (Keduanya utuh)** |

---

### C. Container, Proxy & Deployment

| Aspek | Cabang `test` (OMP) | Cabang `monorepo` (Ujang) | Evaluasi Objektif |
|---|---|---|---|
| `docker-compose.yml` | 63 baris: service `backend`, `admin`, `caddy` | 37 baris: service `backend`, `admin`, `game` | **`test` lebih lengkap untuk produksi (memakai reverse proxy Caddy)** |
| Reverse Proxy Caddy | **Ada** (`deploy/Caddyfile`, 28 baris) | Belum ada folder `deploy/` | **`test` lebih unggul di poin ini** |
| `.dockerignore` | Ada di root dan `frontend/admin/` | Belum ada | **`test` lebih unggul di poin ini** |

---

### D. Governance & Router Netral

| Aspek | Cabang `test` (OMP) | Cabang `monorepo` (Ujang) | Kepatuhan Mandat V3 |
|---|---|---|---|
| **Root `AGENTS.md`** | Router netral 61 baris (patuh Seksi 7) | Router netral 61 baris (patuh Seksi 7) | **Keduanya 100% patuh** |
| **Deteksi `CLAUDE.md`** | **0 file (Bersih)** | **0 file (Bersih)** | **Keduanya 100% patuh** |
| **Root `CHANGELOG.md`** | Keep a Changelog (22 baris) | Keep a Changelog (48 baris) | **Keduanya patuh** |
| **Preservasi Governance Can** | `SOUL.md`, `DECISIONS.md`, `SOURCE_OF_TRUTH.md` tersimpan | `SOUL.md`, `DECISIONS.md`, `SOURCE_OF_TRUTH.md` tersimpan byte-identical | **Keduanya patuh** |
| **Duplikasi File** | **Banyak duplikasi** di `contexts/can/project-brain/` (dokumen proposal Word/PDF ganda tersalin di dalam konteks) | **Bersih & Rapi** (Governance flat di `contexts/can/`, materi proposal di root `academic/`, `design/`, `docs/`) | **`monorepo` lebih rapi & minim bloat** |
| **Root `README.md`** | 252 baris (struktur modular OMP) | 380 baris (mencakup 26 subbagian Seksi 9.1 Mandat V3) | **`monorepo` lebih komprehensif mengikuti spesifikasi mandat** |

---

### E. Kontrak REST & Integrasi Antar-Muka

| Aspek Kontrak | Cabang `test` (OMP) | Cabang `monorepo` (Ujang) | Evaluasi Objektif |
|---|---|---|---|
| `contracts/API_INVENTORY.md` | 31 baris (ringkas) | 45 baris (lengkap: rute admin, kelas, submission, outcome) | **`monorepo` lebih lengkap** |
| `contracts/fixtures/` | 2 fixture sample | **6 golden JSON fixture** (`predict`, `submission`, `outcome` req/res) | **`monorepo` memenuhi standar pengujian kontrak** |
| Outbox Queue di Browser | **Tidak ada** | **Ada** (IndexedDB + Memory, exponential backoff, jitter) | **`monorepo` memenuhi syarat non-blocking gameplay** |
| Vocabulary Gap | Belum dijembatani | Belum dijembatani | **Keduanya memiliki gap yang sama (20 kelas QuickDraw vs kosakata affordance)** |

---

## 3. Matriks Kekurangan / Gap Tiap Cabang

### Kekurangan pada Cabang `test` (OMP):
1. **Regresi Frontend Kritis (P0):** Mengambil commit Can 4 November (`54ebec1`), sehingga kehilangan 77 komit hasil kerja Owner (seluruh PRD 0.0.16, rig karakter A, NUI gesture, Momo guide, 51 file pengujian).
2. **Ketiadaan Client REST Game (P0):** Game siswa di `test` tidak memiliki kode antrean outbox, pengiriman submission, atau student token handler.
3. **Penyimpangan Pohon Git (P1):** Bercabang dari commit lama `main` (`ed5ea60` Agustus 2026), bukan turunan dari riwayat `can`.
4. **Bloat Penyimpanan Dokumen (P2):** Folder `contexts/can/project-brain/` memuat duplikasi file binary PDF/DOCX proposal berukuran puluhan megabyte.

### Kekurangan pada Cabang `monorepo` (Ujang):
1. **Ketiadaan Berkas Kontainerisasi Mandiri (P1):** Belum menyertakan `backend/Dockerfile` dan `frontend/admin/Dockerfile` yang sudah dibuat di `test`.
2. **Ketiadaan Konfigurasi Reverse Proxy (P1):** Belum menyertakan `deploy/Caddyfile` dan aturan `.dockerignore`.
3. **Ketiadaan Berkas Non-Fungsional (P2):** Belum ada `LICENSE.md` dan folder `Proposal/` di root.
4. **Ukuran Blob Git (P2):** Bobot model `.keras` di-commit langsung tanpa Git LFS.

---

## 4. Kesimpulan & Rekomendasi Netral

### Apakah Salah Satu Sudah 100% Sempurna?
**BELUM.** Keduanya memiliki kelebihan dan kekurangan yang saling melengkapi:
- Cabang `monorepo` (Ujang) **unggul mutlak pada kebenaran kode aplikasi siswa (frontend game), kelengkapan PRD 0.0.16, kepatuhan 667 unit test, dan implementasi layer client REST/outbox**.
- Cabang `test` (OMP) **unggul pada kelengkapan infrastruktur Docker/Caddy (Dockerfile backend, Dockerfile admin, Caddyfile, dan .dockerignore)**.

### Rekomendasi Basis & Solusi Penggabungan Terbaik:
**Jadikan cabang `monorepo` sebagai BASIS UTAMA KODE, lalu cherry-pick / salin aset infrastruktur container dari `test`.**

**Alasan Teknis yang Tidak Terbantahkan:**
1. Mengembalikan 77 komit fitur game (PRD 0.0.16, 51 file tes) ke cabang `test` membutuhkan refactor/merge ulang yang sangat besar dan berisiko konflik tinggi.
2. Sebaliknya, mengambil aset container (`backend/Dockerfile`, `frontend/admin/Dockerfile`, `deploy/Caddyfile`, `.dockerignore`, `LICENSE.md`) dari `test` ke `monorepo` hanya membutuhkan penyalinan 5 file independen tanpa risiko konflik kode runtime.
3. Dengan menggabungkan 5 file infrastruktur tersebut ke dalam basis `monorepo`, monorepo akan mencapai **100% kepatuhan fungsional game, pengujian unit, tata kelola, dan kesiapan deploy container**.
