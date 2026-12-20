# Rencana Hidup canoPi (Living Plan)

> **Status Dokumen:** DRAFT UNTUK REVIEW (Bukan Arsitektur Disetujui Owner).  
> **Status Performa:** **UNMEASURED** (Belum Diukur pada Windows Host).  
> **Status Seluruh Kode Baru:** **PLANNED** (Belum Ada Implementasi Kode Sumber).  
> **Otoritas Versi:** Promosi ke `0.1.0` / beta mutlak milik Owner. Metadata paket saat ini: `0.0.1` (cakupan rilis `0.0.x`).  
> **Protokol Pembaruan:** Dokumen tunggal diperbarui langsung di tempat (*updated in-place*). Riwayat ringkas (status terkini, langkah lanjut, ID bukti, backlog terkelola).

---

## 1. Sasaran & Batasan Kritis (Goal & Hard Invariants)

Membangun aplikasi desktop canoPi terintegrasi berbasis **Tauri/Rust + WebView2** pada Windows dengan empat pilar terpadu:
1. **Papan Kanban**: Proyeksi murni satu arah dari status mesin OMP/CNP via `get_state.todoPhases`. Bukan database tugas mandiri.
2. **Perutean Model Cerdas**: Integrasi logika perutean cerdas (*smart router*, *account pool*, *cooldown*, *session stickiness*, *SSE structured stream*) langsung di dalam backend/engine canoPi tanpa proses gateway HTTP terpisah (`localhost:20128` ditiadakan dari perspektif pengguna).
3. **Runtime Agen**: Mesin OMP dipin pada commit `2a2c6dcb` (OMP 18.6.1) yang di-patch menjadi `cnp-engine`. Host Tauri Rust mengontrol proses; tidak ada klaim rewrite total ke Rust.
4. **Koneksi Akun Langsung**: Pengguna menghubungkan akun langsung di antarmuka (OAuth bawaan atau API Key native sesuai kebutuhan penyedia). Tidak ada perantara gateway buatan atau konfigurasi baseURL manual.

### Invarian Keras
- **Desain Visual UI Terkunci**: Menggunakan antarmuka yang telah disetujui (`canopi-workspace.jsx` / `CanoPi.jsx`). Tidak ada perombakan estetika antarmuka.
- **Atribusi & Lisensi**: Kredit dan atribusi lisensi OMP wajib dipertahankan penuh.
- **Transparansi Biaya & Kuota**: Tidak ada *silent fallback* ke rute berbayar. Model gratisan berstatus kondisional; jika kuota habis, katalog kedaluwarsa, atau rute tidak tersedia, sistem wajib menampilkan status *explicit unavailable*.
- **Keamanan IPC**: Mempertahankan kepercayaan eksplisit pada endpoint (*endpoint trust allowlist*). Larang keras `eval` arbitrer atau bypass kapabilitas. Seluruh token rahasia disensor (*redacted*) dari log.
- **Kredensial Sisi Backend**: Token sesi dan penyegaran (*refresh*) dikelola oleh engine backend, bukan disimpan di `localStorage` peramban.

---

## 2. Arsitektur & Batas Tanggung Jawab (Usulan Terbuka)

| Lapisan | Tanggung Jawab Inti | Bukti Status Saat Ini | Status Rencana |
|---|---|---|---|
| **Antarmuka (UI)** | React 19 / WebView2: Visual papan Kanban, pemilihan model, form koneksi akun, obrolan agen | `src/app/CanoPi.jsx` (2081 `ProviderSetupSection`, 2336 `nativeConnect`) | Terkunci / Preserved |
| **Batas IPC** | Komunikasi terstruktur Rust ↔ JS via framing RPC bertipe | `src-tauri/src/rpc_framing.rs`, `main.rs:75` RPC allowlist | Pertahankan Trust |
| **Runtime Mesin** | Fork OMP (`cnp-engine`) dengan antrian event berbatas | `src/runtime/*.mjs`, `scripts/patch-omp.mjs` | Audit Runtime Wajib |
| **Perutean Internal** | Smart router, cooldown, pool akun, adaptasi SSE | Eksternal: `external/9router-study/` (studi artefak) | PLANNED (Tanpa Gateway HTTP) |
| **Koneksi Kredensial** | Penanganan native OAuth + native API key | `main.rs:2250` (`hasKey`), `provider-login.mjs:79-110` | PLANNED (Unifikasi Status) |
| **Sinkronisasi Kanban** | Proyeksi atomik `get_state.todoPhases` | `docs/PRD.md:85,258-265` | PLANNED (Read-Only Default) |

*Catatan Penyimpanan*: Pemanfaatan SQLite pada studi 9router tidak serta merta ditransplantasikan ke canoPi. Status database lokal canoPi belum terverifikasi penuh dan memerlukan audit.

---

## 3. Tech Stack & Kondisi Terverifikasi (Preflight Baseline)

- **Frontend**: React 19 (`^19.1.0`), Vite (`^6.3.0`); Tauri menggunakan OS WebView (Windows: WebView2). Tidak menetapkan CSS framework tambahan tanpa bukti kebutuhan.
- **Host Desktop**: Tauri 2.x, Rust 2021.
- **Engine Runtime**: Pinned OMP 18.6.1 (`2a2c6dcb`). Memerlukan audit metadata build apakah dijalankan via Node, Bun, atau biner native (dilarang menebak).
- **Pengujian**: `node --test` (14 file tes unit, total 95 tes: 94 lolos, 1 gagal terkait biner `esbuild` Windows saat diuji di Linux).
  - *File tes eksisting yang wajib digunakan kembali*:
    `tests/oauth-login.test.mjs`, `tests/provider-onboarding.test.mjs`, `tests/smart-router-preset.test.mjs`, `tests/event-queue.test.mjs`, `tests/workspace-persistence.test.mjs`, `tests/projection.test.mjs`, `tests/rpc-framing.test.mjs`, `tests/tool-activity.test.mjs`, `tests/markdown-gfm.test.mjs`, `tests/package-contract.test.mjs`, `tests/preservation.test.mjs`, `tests/syntax.test.mjs`, `tests/live-projection.test.mjs`, `tests/frame-model.test.mjs`.
- **Kesenjangan Autentikasi Faktual**:
  - `src/app/CanoPi.jsx:2081,2116-2117,2304`: Form `ProviderSetupSection` menuntut API key untuk mengaktifkan tombol simpan.
  - `src/app/CanoPi.jsx:2336-2344`: Alur `nativeConnect` untuk OAuth sudah ada secara terpisah.
  - `src-tauri/src/main.rs:2250`: Verifikasi kesiapan akun hanya mengecek `hasKey` (YAML), belum memvalidasi kesiapan sesi OAuth aktif.
- **Antrian Bounded Faktual**:
  - `src/runtime/event-queue.mjs:58` (`BoundedEventQueue`) dan baris 178–179 (`createFrameAdmission`, batas 500) sudah ada di kode. Kondensasi event diizinkan pada beban puncak, tetapi state final tugas tidak boleh hilang.

---

## 4. Rencana Kerja Bertahap (Seluruhnya Berstatus PLANNED)

*Setiap jalur berkas baru di bawah bersifat usulan kondisional (proposed conditional) berdasarkan hasil pembuktian fase sebelumnya.*

### FASE 0: Riset Cakupan, Audit Runtime & Baseline Performa Windows (Prioritas Teratas)

#### [PLANNED] Tugas 0.1: Pengambilan Baseline Performa Windows Nyata
- **Tujuan**: Mengukur baseline performa awal pada host Windows tanpa menambahkan dependensi telemetri berat.
- **Sifat Data**: Eksploratori (bukan klaim statistik p95 yang percaya diri dari sampel kecil).
- **Prosedur Pengukuran**:
  - Startup: 10 kali peluncuran dingin (*cold start*), 5 kali peluncuran hangat (*warm start*). Catat jumlah hitungan murni dan variasi.
  - Memori: Total working set dan private commit (gabungan proses Tauri Rust + child WebView2 + child engine process).
  - CPU & Tampilan: CPU saat *idle*, kelancaran antarmuka / frame drop saat streaming log tugas panjang.
- **Keluaran**: Dokumen `docs/PERFORMANCE_BASELINE.md` berisi angka faktual perangkat uji. Tidak ada angka batas performa rekaan; seluruh gate performa diturunkan dari baseline ini.

#### [PLANNED] Tugas 0.2: Audit Lingkungan Runtime Mesin & Build Script
- **Tujuan**: Memastikan runtime engine (`cnp-engine`) beroperasi stabil menggunakan konfigurasi yang tepat (verifikasi metadata Node vs Bun vs binary native).
- **Fokus Inspeksi**: `scripts/build-engine.ps1`, `scripts/patch-omp.mjs` (khususnya bootstrap providerless baris 30), `patches/omp/`.
- **Kriteria Keamanan**: Menjamin skrip build mesin dapat dijalankan pada lingkungan terisolasi tanpa merusak working tree git lokal.

#### [PLANNED] Tugas 0.3: Perumusan Kontrak Status Autentikasi Terpadu
- **Tujuan**: Menyelaraskan status autentikasi antara backend Rust, runtime mesin, dan antarmuka React.
- **Rancangan**:
  - UI mendukung pilihan metode sesuai kemampuan penyedia (OAuth akun langsung atau API key native).
  - Backend menyediakan status terpadu (`ProviderAuthStatus`: `configured`, `authType`, `tokenUsable`, `activeModels`).
  - Menghilangkan asumsi konfigurasi gateway perantara.

---

### FASE 1: Integrasi Logika Perutean Tanpa Gateway Mandiri

#### [PLANNED] Tugas 1.1: Pemetaan Logika Perutean 9router ke Backend canoPi
- **Tujuan**: Mengadopsi mekanisme perutean dari artefak riset (chunk 5308 *smart routing*, chunk 238 *account pool & cooldown*, chunk 5330 *OAuth refresh/SSE*) ke dalam backend mesin canoPi.
- **Batas Desain**: Router menjadi komponen internal (dapat berupa modul JS runtime atau modul internal Rust) tanpa membuka HTTP port terpisah.
- **Verifikasi**: Memanfaatkan rangkaian uji `tests/smart-router-preset.test.mjs` dan `tests/oauth-login.test.mjs`.

#### [PLANNED] Tugas 1.2: Penanganan Kuota & Penyegaran Sesi
- **Tujuan**: Backend mengelola penyegaran token OAuth sebelum kedaluwarsa.
- **Prinsip**: Jika model gratisan tidak dapat dijangkau atau kuota penyedia habis, kembalikan status *unavailable* yang eksplisit ke UI; dilarang keras mengalihkan ke rute berbayar tanpa persetujuan pengguna.

---

### FASE 2: Sinkronisasi Papan Kanban Mesin

#### [PLANNED] Tugas 2.1: Implementasi Proyeksi Atomik `todoPhases`
- **Tujuan**: Menyinkronkan papan Kanban UI langsung dari `get_state.todoPhases` mesin OMP/CNP.
- **Aturan State**:
  - Status kanonik mutlak: `pending`, `in_progress`, `blocked`, `completed`, `abandoned`.
  - UI bersifat *read-only* secara default. Dilarang menambahkan interaksi Drag-and-Drop lokal sebelum sistem kontrol konflik konkuren teruji.
  - Event menginvalidasi state; lakukan coalesced `get_state`, lalu atomic replace projection. Terapkan snapshot/frame hanya jika `session_key` dan `generation` cocok persis dengan sesi/proses aktif; abaikan seluruh balasan generasi lain, bukan hanya yang lebih rendah.
  - Kunci kartu `(session, phase index, task index, content hash)` hanya UI hint, bukan stable task ID mesin. Reorder/rename wajib merekonsiliasi selection tanpa mengarang identitas atau task baru.
- **Verifikasi**: Pengujian pada `tests/projection.test.mjs` dan `tests/live-projection.test.mjs`.

#### [PLANNED] Tugas 2.2: Uji Ketahanan Antrian Berbatas (*Bounded Queue Acceptance*)
- **Tujuan**: Menguji ketahanan `BoundedEventQueue` di bawah beban lonjakan event tinggi.
- **Kriteria**: Sistem mengizinkan kondensasi data riwayat menengah (*intermediate event condensation*), namun state kritis final (posisi kartu, penyelesaian tugas) tidak boleh hilang atau menyebabkan pembengkakan memori React yang tidak terkontrol.

---

### FASE 3: Pengujian Alur Nyata Windows Native (End-to-End User Flow)

#### [PLANNED] Tugas 3.1: Pengujian Alur Pengguna Riil pada Sesi yang Sama
- **Tujuan**: Menguji alur lengkap pada lingkungan Windows nyata (bukan sekadar fixture sintetik):
  1. *Connect*: Menghubungkan akun provider via OAuth / input API Key native.
  2. *Select*: Memilih model gratisan yang tersedia dari katalog.
  3. *Prompt*: Mengirimkan instruksi tugas ke agen.
  4. *Tools*: Mesin mengeksekusi alat bantu (*tool execution*).
  5. *Stream*: Aliran teks respon diterima lancar di UI.
  6. *Abort*: Pengguna membatalkan eksekusi di tengah proses; proses terminasi bersih tanpa zombie process.
  7. *Reopen & Kanban*: Menutup dan membuka kembali aplikasi pada sesi yang sama (*same-session*); memverifikasi state Kanban terekonstruksi utuh dan konsisten.

---

### FASE 4: Resolusi Dokumen & Tata Kelola Rilis

#### [PLANNED] Tugas 4.1: ADR Resolusi Otoritas PRD
- **Tujuan**: Menyelesaikan ambiguitas antara `docs/PRD.md` (v3.0, 1030 baris), `PRD.md` root (v0.3), dan `SPEC.md` melalui keputusan arsitektural resmi yang disepakati Owner.

#### [PLANNED] Tugas 4.2: Audit Lisensi & Kepatuhan Atribusi
- **Tujuan**: Memastikan kredit asal OMP dan lisensi ketergantungan pihak ketiga tercantum lengkap dan benar sebelum persiapan versi beta.

---

## 5. Daftar Ketidaktahuan & Backlog Riset (Dapat Diedit di Tempat)

| Target / Topik | Status | Pertanyaan Riset / Hal yang Wajib Dibuktikan |
|---|---|---|
| **Katalog Model Gratisan** | Belum pasti | Sumber API/katalog mana yang menyediakan daftar model gratisan, seberapa sering kuota diperbarui, dan mekanisme deteksi kedaluwarsa? |
| **Matriks Dukungan Provider** | Sebagian | Pemetaan lengkap provider yang mendukung OAuth langsung (seperti alur 9router) vs provider yang mutlak butuh native API key. |
| **Karakteristik Child Process** | Perlu Uji | Perilaku child process `cnp-engine` saat host Tauri mengalami crash atau force-close di Windows (memastikan tidak ada leak proses di background). |
| **Resolusi esbuild Linux vs Windows** | 1 Kegagalan | Menuntaskan kegagalan uji `markdown-gfm` akibat perbedaan binary esbuild platform-spesifik. |

---

## 5B. Riset Fitur Kompetitif & Usulan Tambah (Backlog)

Sumber: Dorchestrator, Vibe Kanban, AgentKan, ClaudeKanBan, OMP native (terverifikasi via web search + OMP GitHub/docs).

| Fitur | Sumber | Relevansi canoPi | Status Rencana |
|---|---|---|---|
| **Inline Diff Review per Kartu** | Dorchestrator, Vibe Kanban, AgentKan | Klik task → visual diff file sebelum accept; cocok review PR agent | BACKLOG |
| **Git Worktree Isolation per Task/Agen** | Vibe Kanban, Dorchestrator | Setiap worker branch terisolasi; multi-agent tidak tabrak edit | BACKLOG |
| **Browser Surface / Live Preview** | OMP native (browser tool), Vibe Kanban | Panel kanan preview web/QA visual; OMP sudah punya browser bawaan | BACKLOG |
| **Model Roles per Tugas (Fast/Heavy/Cheap)** | OMP native (model roles), Vibe Kanban | Tombol simpel routing otomatis; tidak perlu pilih manual tiap prompt | BACKLOG |
| **Session Journal / Checkpoint di Done** | ClaudeKanBan (Agent Diary), Dorchestrator (skills) | Ringkasan keputusan + file terdampak + rollback 1-klik saat Done | BACKLOG |
| **LSP/DAP Visual Status** | OMP native (LSP, DAP debugger) | Error lint/breakpoint tampil ringkas di editor UI tanpa terminal manual | BACKLOG |
| **Collab / Share Read-Only Session** | OMP native (`/collab`) | QR/link share sesi ke teman/peer review tanpa ekspos kunci | BACKLOG |
| **Voice Input / Voice Modes** | OMP native | Aksesibilitas & kecepatan input; opsional | BACKLOG |

*Catatan*: Semua usulan di atas **tidak mengubah UI visual yang terkunci**. Integrasi melalui panel samping, modal kartu, atau status bar yang sudah ada. Tidak ada perombakan tata letak utama.

---

## 6. Bukti REA & Backlog Berkelanjutan

Seluruh jalur studi relatif ke `/home/user_06/projects/external/9router-study/`. Bukti statis tidak membuktikan integrasi canoPi atau perilaku produksi.

| Target | Versi/pin | Pertanyaan | Evidence | Keputusan/status |
|---|---|---|---|---|
| 9Router routing | Paket terpasang `0.5.111`, bukan asumsi HEAD GitHub | Pemilihan model vs akun, fallback, cooldown, stickiness, streaming | `evidence-routing-01/bundle.json`, `ev_0b0200bf9344e32657305884c108601d164494e13b13426f4575ec7de9bb7fe0`; lima bundle, exit 0 | Studi terarah selesai; adaptasi BELUM |
| 9Router connect/model | Paket `0.5.111` | Login akun, refresh, katalog model menggunakan auth akun tanpa gateway key | `evidence-connect-01/bundle.json`, `ev_3c7927994e07e4d1ead3cca64e290e8aa58f8ea3e3130e2f071f95a180e9b5e7`; dua route, exit 0 | Studi statis selesai; acceptance runtime BELUM |
| OMP menjadi CNP | Pin spesifikasi `2a2c6dcbbb558c0f8145f67f28b3370984f2bf60` | Batas provider/auth/router, tool/worker lifecycle, provenance | `scripts/build-engine.ps1`, `scripts/patch-omp.mjs`, `patches/omp/`; checkout `upstream/oh-my-pi` belum ada saat inspeksi | Audit kode engine belum lengkap; jangan klaim runtime telah sesuai pin |
| Referensi berikutnya dari Owner | Belum dipilih | Satu pertanyaan mekanisme dan manfaat canoPi per target | Belum ada | BACKLOG; tidak otomatis clone/install/eksekusi semua target |

Setiap target baru ditambahkan dengan URL/path, versi/commit, hash artefak, lisensi, pertanyaan, command/exit, evidence, batas coverage, applicability, keputusan dan next action. Hash yang belum dicatat berstatus **BELUM**, bukan diisi angka rekaan. REA 6.8.0 dipakai untuk temuan di atas; hasil graph wajib dikonfirmasi ke kode. SQL di chunk `9100.js` pernah salah diklasifikasikan sebagai kandidat endpoint jaringan. Temuan otomatis bukan vonis arsitektur/bug.

`FINDINGS-CANOPI.md` adalah laporan studi pendukung, bukan plan kedua. Tidak menyalin akun/token 9Router. Lisensi target dan kompatibilitas distribusi wajib dicek sebelum adopsi kode.

## 7. Modularitas & Performa: Gate Implementasi

### [PLANNED] Tugas M1: Peta ownership, reuse sebelum ekstraksi
- Inspeksi kontrak CNP dahulu; tetapkan satu pemilik auth/refresh dan satu pemilik routing. Jangan menduplikasi adapter provider di Rust dan engine.
- Runtime UI `src/runtime/*.mjs` adalah bridge/projection, bukan bukti bahwa inti engine OMP berada di folder itu.
- Usulan batas: UI/presentation, session projection, IPC validation, host supervisor, engine orchestration, auth/provider adapter, router, persistence. File baru ditentukan setelah peta dependency; jangan membagi monolit hanya berdasarkan ukuran file.
- Pertahankan protokol RPC upstream dan allowlist/validasi yang sudah ada. Schema/versioning tambahan hanya jika gap teruji; jangan membuat dua schema mandiri yang drift.
- Uji: tidak ada import cycle lintas boundary; event/tool/session memiliki owner jelas; cancellation, timeout, cleanup, dan migrasi state teruji; auth tidak bocor ke UI/log. Perubahan kecil, satu mutator per scope.

### [PLANNED] Tugas P1: Matriks ukur sebelum/sesudah
- Windows nyata: catat CPU/RAM/GPU/storage/OS, versi WebView2, mode build release, SHA engine/app, kondisi antivirus dan definisi cold/warm. Jangan membandingkan debug vs release atau hardware berbeda tanpa label.
- Ukur seluruh process tree: host Rust, semua WebView2 relevan, CNP, child tool/browser. Working set dan private commit dilaporkan terpisah; jangan menjumlahkan shared memory lalu mengklaim RAM fisik presisi.
- Skenario: home tanpa network/login; idle; satu agen; dua worker + Kanban refetch (PRD); tiga/lima agen jika didukung; burst streaming/tool events; riwayat/board panjang; pergantian sesi; abort; reopen; crash/recovery; sesi panjang dan cleanup.
- Ulang workload terkontrol minimal lima kali sebagai eksplorasi; startup 10 cold/5 warm juga eksplorasi. Catat raw samples, p50/p95, jumlah sampel dan keterbatasannya; tambah sampel sebelum keputusan berbasis tail latency. Tidak menyebut p95 stabil dari sampel kecil.
- Metrik: startup ke UI usable dan engine ready secara terpisah; CPU idle; RAM per proses/total; UI interaction/stream latency p50/p95; frame stalls; snapshot sync latency; queue occupancy/drop/condensation; proses/handle tertinggal; pertumbuhan RAM setelah recovery; ukuran installer/disk.
- Pisahkan waktu provider/network dan token throughput dari overhead lokal canoPi. Mock/replay deterministik untuk perbandingan lokal, lalu uji provider nyata terpisah tanpa menyebut fixture sebagai acceptance produksi.
- Batas numerik final ditetapkan dari baseline dan kebutuhan interaksi, tercatat sebelum optimasi. Sesudah itu setiap perubahan harus memenuhi budget dan tidak regresi pada workload yang sama. Baseline bukan alasan menganggap aplikasi lambat sudah cukup baik.
- Lazy init engine/surface, batching render, virtualisasi dan backpressure adalah kandidat berdasarkan profiling, bukan perintah universal. Home tidak menunggu login/network. Jangan mengurangi fitur native untuk memalsukan hasil ringan.
- Tidak menambah telemetry permanen/dependency profiler secara otomatis. Mulai external measurement; debug instrumentation lokal opt-in bila perlu. Belum ada hasil pengukuran, belum boleh klaim **enteng banget**.

### [PLANNED] Tugas T1: Siklus tes per vertical slice
1. Pilih satu gap terverifikasi; tulis fixture/tes gagal paling sempit.
2. Jalankan dan simpan kegagalan; implementasi terkecil hanya setelah izin eksekusi.
3. Jalankan kembali tes, review diff, validasi kontrak dan regresi relevan.
4. Untuk OAuth/UI: gunakan `node --test tests/oauth-login.test.mjs tests/provider-onboarding.test.mjs`; ekspektasi nanti seluruh assertion relevan lulus, bukan klaim telah dijalankan pada plan ini.
5. Untuk projection/queue: `node --test tests/event-queue.test.mjs tests/projection.test.mjs tests/live-projection.test.mjs tests/frame-model.test.mjs`.
6. Untuk transport/preset: `node --test tests/rpc-framing.test.mjs tests/smart-router-preset.test.mjs`; preset lulus belum membuktikan router internal. Tambahkan tes router setelah kontrak ditetapkan: model/account selection, error class, cooldown, cancel, partial stream, tool-call integrity, tanpa replay side-effect otomatis.
7. Full static regression nantinya `node --test src/runtime/*.test.mjs tests/*.test.mjs`. Masalah dependency lintas Windows/Linux diselesaikan di environment yang benar setelah izin, tanpa menimpa dependency host lain.
8. Acceptance Windows wajib menjalankan connect akun, model, prompt, tool, stream, abort, reopen dan Kanban sesi yang benar. Uji dalam workspace disposable; jangan menguji tool destruktif pada data pengguna. Login/biaya tetap mengikuti izin Owner.
9. Simpan hasil runtime, SHA/diff, kegagalan dan pengukuran. Tidak otomatis commit/push/deploy atau promosi versi.

## 8. Log Status & Keputusan (Ringkas)

- **2026-10-27**: Draf rencana hidup kanonik disusun.
  - *Status*: Review teknis Parent dilakukan; sasaran Owner dicatat. Keputusan desain usulan belum otomatis disetujui Owner, implementasi belum dimulai.
  - *Langkah Berikutnya*: Lanjut riset REA sesuai target Owner, tutup gap kontrak auth/engine, ukur baseline performa Windows saat eksekusi diizinkan. Jangan implementasi aplikasi hanya karena plan ini tersimpan.
  - *Pembaruan*: Ubah task terkait menjadi `PLANNED`, `IN_PROGRESS`, `BLOCKED`, atau `VERIFIED` disertai bukti dan next action. Hapus asumsi yang terbantah, jangan append log panjang; tidak membuat plan aktif baru per sesi.
  - *Artefak kanonik*: `<repo>/.hermes/plans/2026-10-27-canopi-living-plan.md`. Salinan VM hanya staging/export review, bukan sumber eksekusi kedua.

---
*Dokumen ini merupakan satu-satunya rencana hidup kanonik canoPi. Pembaruan dilakukan langsung di tempat.*
