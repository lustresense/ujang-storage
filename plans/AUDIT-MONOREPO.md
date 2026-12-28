# AUDIT MONOREPO V3 — SKETCHBOOK UNIVERSE & HITL

**Tanggal:** 9 November 2026  
**Auditor:** Ujang (IT Orchestrator, VM 111)  
**Target:** Evaluasi kesesuaian branch `feat/rest-api-can-dias-v1` terhadap **Mandat Monorepo V3** (Penyatuan penuh Can + Dias).  
**Metode:** READ-ONLY Deep Inspection pada host VM 111 dan WSL PC (`user_06@10.252.173.211`).

---

## 1. Identitas & Commit Provenance (Full SHA)

| Komponen / Branch | Lokasi Host / Repo | Commit SHA Lengkap | Author & Timestamp | Catatan Provenance |
|---|---|---|---|---|
| **Branch Feature Terkini** (`feat/rest-api-can-dias-v1`) | WSL `/home/user_06/projects/sketchbook-universe` | `d4bbaecfdf5d446560c0b4f9c28d90cbde0fa77d` | Ujang VM111 <agentops@vm111.local>, Mon Nov 9 14:57:04 2026 +0700 | Hasil implementasi API client, types, durable outbox, adapter wiring |
| **Branch `can` Asli (Base)** | Remote `lustresense/hitl-momo` | `8bc364021de741d0a296fab41e845ac2b9767f14` | Deano <lustresense@gmail.com>, Mon Nov 9 03:07:00 2026 +0000 | Commit master PA: DECISIONS PA-only, PRD 0.0.16 gate results, M-021 |
| **Branch `can` Terkini (Remote)** | Remote `lustresense/hitl-momo` | `d4bbaecfdf5d446560c0b4f9c28d90cbde0fa77d` | Ujang VM111 <agentops@vm111.local>, Mon Nov 9 14:57:04 2026 +0700 | Fast-forward dari `feat/rest-api-can-dias-v1` |
| **Partner Repo Dias (`main`)** | WSL `/home/user_06/projects/hitl-repo` (`MuhammadDias/HITL`) | `4cbb4f76cb1923867bd655eb94a347039de94bb0` | MuhammadDias <diasizzat222@gmail.com>, Tue Nov 3 12:20:53 2026 +0700 | Commit terakhir Dias: refactor input quality tests |

---

## 2. Kesalahan Arsitektur Utama (Root Architecture Gap)

### 2.1 Paradigma Dua Repo Terpisah vs Monorepo Bersatu V3
- **Kesalahan Pemahaman Ujang:** Implementasi sebelumnya memperlakukan proyek sebagai **dua repositori terpisah** (Can = client static frontend saja di `implementation/`, Dias = remote server eksternal di repository terpisah).
- **Mandat Sejati V3:** Proyek ini harus menjadi **Monorepo Lengkap Tunggal** yang menyatukan seluruh stack Can dan Dias di bawah satu repositori:
  ```text
  ROOT MONOREPO (Target V3)
  ├── backend/                 <-- FastAPI, Inference, SQLite, Auth (dari Dias)
  ├── frontend/
  │   ├── implementation/      <-- Game Siswa Next.js + KAPLAY (KODE RESMI CAN TERBARU)
  │   └── admin/               <-- Dashboard Guru & Superadmin Next.js 14 (dari Dias)
  ├── train/                   <-- Skrip training & dataset pipeline (dari Dias)
  ├── weights/                 <-- Model weights Keras/PyTorch (dari Dias)
  ├── docs/                    <-- Dokumentasi riset, proposal, & engineering
  ├── AGENTS.md                <-- Governance netral (Can + Dias terpisah jelas)
  ├── CHANGELOG.md             <-- Single engineering changelog di root
  ├── README.md                <-- Unified README monorepo
  └── docker-compose.yml       <-- Orkestrasi multi-service lokal
  ```

### 2.2 Hirarki Folder Mismatch
- Di branch `feat/rest-api-can-dias-v1`, game siswa Can masih berada di direktori `implementation/`, belum dipindahkan ke `frontend/implementation/`.
- Folder `backend/`, `frontend/admin/`, `train/`, dan `weights/` belum ada sama sekali di repository Can.

---

## 3. Audit Temuan File di Luar `implementation/` (Repo Can)

Semua file dan folder di luar `implementation/` pada repo Can diperiksa status keberadaan dan integritasnya:

| File / Folder | Ukuran / Isi | Status Integritas | Evaluasi Mandat V3 |
|---|---|---|---|
| `SOUL.md` | 29.548 bytes | **INTACT** | Berisi aturan karakter, tone of voice, dan batas kerja. Tidak hilang/berubah. |
| `DECISIONS.md` | 175.695 bytes | **INTACT** | Log keputusan produk PA historis dan lampiran lengkap GPT. Bersih dari commit engineering biasa. |
| `SOURCE_OF_TRUTH.md` | 2.921 bytes | **INTACT** | Definisi sumber kebenaran dokumen PA. |
| `PRD.md` & `SPEC.md` | 7.334 & 938 bytes | **INTACT** | Spesifikasi teknis dan product requirement game. |
| `WORKING_CONTEXT.md` | 4.451 bytes | **INTACT** | Konteks kerja AI runtime. |
| `PROJECT_MEMORY.md` | 2.692 bytes | **INTACT** | Catatan memori kerja proyek. |
| `SECURITY_GATE.md` | 37.834 bytes | **INTACT** | Protokol keamanan rilis dan pengujian. |
| `BAB_4_Implementasi_dan_Pengujian.md` | 26.703 bytes | **INTACT** | Naskah akademik bab 4. |
| `Laporan-Progres.md` & `.docx` | 123.383 & 77.521 bytes | **INTACT** | Laporan berkala kemajuan PA. |
| `DESIGN_RESEARCH.md` & `DESIGN_TOKENS_EXTRACTION.md` | 29.149 & 3.966 bytes | **INTACT** | Dokumentasi desain visual neo-sketch & token. |
| `.agents/rules/` | 6 berkas aturan | **INTACT** | `00-project-bootstrap`, `memory-policy`, `runtime-role`, `security-boundaries`, `source-authority`, `team-boundaries`. |
| `academic/`, `design/`, `docs/`, `figures/`, `meetings/`, `project/`, `research/`, `tools/` | Seluruh subfolder aset | **INTACT** | Seluruh aset proposal, slide, riset papers, dan tools tetap lengkap. |

**Kesimpulan Evaluasi Root:** **PASS** (Zero loss pada aset dan dokumen luar).

---

## 4. Audit Governance: `AGENTS.md` & `CHANGELOG.md`

### 4.1 Netralitas `AGENTS.md`
- **Kondisi Saat Ini:** File `/home/user_06/projects/sketchbook-universe/AGENTS.md` saat ini berbunyi:
  `"When the task is about the app, the working scope is the implementation/ folder. Read implementation/AGENTS.md."`
- **Temuan Cacat:** File ini ditulis eksklusif untuk Can/Frontend. Tidak ada definisi peran backend engineer, model trainer, dashboard admin, atau batasan host Dias.
- **Status:** **FAIL**. Harus direfaktor menjadi governance monorepo netral yang membedakan:
  1. Scope Game (`frontend/implementation/`)
  2. Scope Backend & Model (`backend/`, `weights/`, `train/`)
  3. Scope Admin Guru (`frontend/admin/`)

### 4.2 Single Engineering `CHANGELOG.md`
- **Kondisi Saat Ini:**
  - Repo Can hanya memiliki `implementation/CHANGELOG.md` (37.841 bytes). Root repo tidak memiliki `CHANGELOG.md`.
  - Repo Dias (`MuhammadDias/HITL`) sama sekali tidak memiliki `CHANGELOG.md`.
- **Temuan Cacat:** Monorepo V3 mewajibkan **satu root `CHANGELOG.md`** aktif berformat *Keep a Changelog* versi kumulatif `0.0.x` yang mencakup frontend, backend, admin, dan kontrak integrasi.
- **Status:** **FAIL**.

---

## 5. Audit Fitur Classroom Dias & Proteksi Collision

### 5.1 Fitur Classroom di Backend & Frontend Dias
Pada commit `4cbb4f7` repo `MuhammadDias/HITL`:
1. `backend/app/classroom.py`:
   - `GET /api/join/{token}`: Mengembalikan `class_name`, `school_name`, `student_count`, dan `taken_numbers`.
   - `POST /api/join/{token}/students`: Menerima `number` dan `name`, memasukkan ke tabel `students`, dan mengembalikan `student_id`.
   - `POST /api/submissions`: Menyimpan hasil goresan, kandidat tebakan, jenis keputusan (`accept/correct/override`), dan label final ke SQLite.
2. `frontend/admin/`:
   - Dashboard guru/admin lengkap (Next.js 14) untuk membuat sekolah, guru, kelas, memantau galeri jawaban siswa, dan export CSV/ZIP.
3. `frontend/implementation/src/classroom/session.ts` (DIAS HISTORIS):
   - Membaca query string URL `?kelas=<token>` (catatan: Can sebelumnya menggunakan `?join=`).
   - Menyimpan sesi siswa ke `localStorage` (`sketchbook.classToken`, `sketchbook.classStudent`).
   - Interseptor event `decision_made` untuk auto-post ke `/api/submissions`.

### 5.2 Risiko Fatal Overwrite Game Siswa
- **Peringatan Kritis:** Di repo Dias terdapat folder `frontend/implementation/`. Folder ini adalah salinan game siswa Can yang **sangat usang (outdated)**.
- **Bukti Ketertinggalan Frontend Dias:**
  - Tidak memiliki Character A SVG Rig & pose math.
  - Tidak memiliki PRD 0.0.16 (Wave wakes Momo, BookFlip, ThumbConfirm progress ring, Momo guess chat, Pusat Halaman).
  - Test suite hanya 28 file tes (versi awal), sedangkan Can memiliki **100 test files (667 tests PASS)**.
- **Ketetapan Audit:** Pada saat migrasi ke monorepo, folder `frontend/implementation/` **WAJIB 100% menggunakan source Can terbaru** (`implementation/`). Frontend usang Dias di `frontend/implementation/` harus dibuang total dan digantikan oleh Can. Fitur `?kelas=` dari Dias diserap ke dalam arsitektur baru Can.
- **Status:** **PASS** (Celah teridentifikasi dan terlindungi dari regresi).

---

## 6. Audit REST Contract, Model Weights, & Docker Compose

### 6.1 Kontrak REST & Taxonomy Mismatch
- **Wire Compatibility:** Struktur drawing `{ "drawing": { "strokes": [...] } }` cocok antara Can dan Dias (`inference.py:_draw_stroke_28`).
- **Taxonomy Mismatch (Cacat Semantik Model):**
  - Model MobileNetV2 Dias di `weights/model_4_mobilenetv2_best.keras` dilatih pada 20 kategori QuickDraw:
    `apple, banana, bicycle, bird, book, car, cat, cloud, dog, fish, flower, house, moon, star, sun, tree, airplane, sailboat, chair, mountain`.
  - Game Can membutuhkan kosakata: `balok, batu, duri, ember, papan, tali, tangga`.
  - **Dampak:** Model Dias saat ini belum mengenali kosakata game siswa; respons akan selalu menghasilkan OOV (*out-of-vocabulary*) jika tidak menggunakan semantic affordance bridge atau retraining.
- **Status:** **FAIL** (Perlu Affordance Bridge / Zero-Shot Adapter di backend).

### 6.2 Path Model & Training Artefak
- Di repo Dias, model didefinisikan di `backend/app/config.py`: `MODEL_PATH = "weights/"` dan `inference.py`: `weights/model_4_mobilenetv2_best.keras`.
- Di repo Can, folder `weights/` belum ada.
- **Status:** **FAIL** (Folder `weights/` dan `train/` harus diimpor dari Dias).

### 6.3 Docker Compose
- Di repo Dias HEAD (`4cbb4f7`), berkas `docker-compose.yml` **tidak ada di Git commit** (sebelumnya hanya ada di working tree atau sandbox).
- Monorepo V3 membutuhkan satu `docker-compose.yml` bersih di root yang menjalankan:
  1. Service `backend` (FastAPI pada port 8000)
  2. Service `admin` (Next.js Dashboard pada port 3002)
  3. Service `game` / `proxy` (Reverse proxy Caddy / Static server pada port 80/443 dan 3000)
- **Status:** **FAIL**.

---

## 7. Matriks Acceptance Mandate V3

| ID Mandat | Kriteria Mandat V3 | Bukti Pengujian / Kode | Status |
|---|---|---|:---:|
| **V3-01** | Game Can menjadi `frontend/implementation/` | Source masih di root `implementation/` | **FAIL** |
| **V3-02** | Backend FastAPI Dias masuk monorepo | `backend/` ada di `hitl-repo`, belum masuk Can | **FAIL** |
| **V3-03** | Admin Dashboard Dias masuk monorepo | `frontend/admin/` ada di `hitl-repo`, belum masuk Can | **FAIL** |
| **V3-04** | Training skrip & weights masuk monorepo | `train/` & `weights/` ada di `hitl-repo`, belum masuk Can | **FAIL** |
| **V3-05** | Preservasi file luar `implementation/` (SOUL, DECISIONS, docs) | Diperiksa: seluruh dokumen PA & aset utuh 100% | **PASS** |
| **V3-06** | Netralitas root `AGENTS.md` | `AGENTS.md` masih Can-centric | **FAIL** |
| **V3-07** | Single engineering `CHANGELOG.md` di root | Masih terisolasi di `implementation/CHANGELOG.md` | **FAIL** |
| **V3-08** | Proteksi game Can dari overwrite frontend usang Dias | Terbukti frontend Dias usang; rencana migrasi mengunci Can | **PASS** |
| **V3-09** | Integrasi alur kelas (`?kelas=` / `?join=`) | Clients, durable outbox, hook telah dibuat; routing butuh sinkronisasi query | **PASS** |
| **V3-10** | Unit test & build game Can | 667/667 Vitest tests PASS (100 files), Next static export build exit 0 | **PASS** |
| **V3-11** | Cross-repo live integration test E2E | Backend dan Frontend belum dijalankan bersamaan dalam satu compose | **NOT TESTED** |

---

## 8. Snapshot ZIP Artefak Source

Sesuai instruksi audit eksternal, snapshot source branch `feat/rest-api-can-dias-v1` telah dibuat tanpa `.git`, file secret/token, `.env`, dependency `node_modules`, atau build cache:
- **Lokasi Snapshot Bersih (Ringkas untuk Audit Kode & Media Delivery):**
  `/home/agentops/.hermes/cache/snapshots/sketchbook-universe-src-audit.zip` (Ukuran: 46 MB)
- **Lokasi Snapshot Komprehensif (Lengkap di disk VM111):**
  `/home/agentops/.hermes/cache/snapshots/sketchbook-universe-feat-rest-api-can-dias-v1.zip` (Ukuran: 602 MB)

---

## 9. Rencana Koreksi Menuju Monorepo V3 Sempurna

Tanpa melakukan mutasi sebelum persetujuan Owner, berikut rencana aksi nyata:
1. **Restrukturisasi Direktori:**
   - Pindahkan `implementation/` -> `frontend/implementation/`.
   - Impor `backend/`, `frontend/admin/`, `train/`, dan `weights/` dari `MuhammadDias/HITL`.
2. **Koreksi Tata Kelola & Dokumentasi:**
   - Buat `CHANGELOG.md` monorepo tunggal di root.
   - Refaktor root `AGENTS.md` agar netral mengatur 3 domain (Game, Backend, Admin).
   - Tulis root `README.md` monorepo yang memandu menjalankan seluruh stack.
3. **Penyelarasan Classroom & Kontrak:**
   - Dukung query `?kelas=` dan `?join=` di `useClassroomSession.ts`.
   - Buat `docker-compose.yml` untuk menjalankan Backend (8000), Admin (3002), dan Game (3000).
   - Pasang Affordance Bridge di FastAPI backend agar 20 label QuickDraw model Dias dapat dimainkan di Level 1–3 Can.
