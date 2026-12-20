# MASTER DESIGN REST API — Sketchbook Universe

**Tanggal:** 9 November 2026  
**Status:** Rancangan implementasi dan pembagian pekerjaan, **bukan bukti sudah diimplementasikan, disetujui Dias, atau lolos E2E**.  
**Keputusan Owner:** Integrasi antardeployment memakai **REST API over HTTPS saja**. Tidak memakai WebSocket, SSE, GraphQL, message broker, atau API inference dalam repo Can. Event internal React/game boleh tetap ada sebagai mekanisme UI, **bukan transport backend**.  
**Repo Can:** <https://github.com/lustresense/hitl-momo/tree/can>  
**Repo Dias:** <https://github.com/MuhammadDias/HITL/tree/main>  
**Batas audit:** inspeksi kode publik via raw GitHub pada 9 November 2026, tanpa clone Git lokal, tanpa deploy, tanpa mengakses database produksi, dan tanpa benchmark. Path usulan di bawah diberi penanda **[USULAN]**, tidak diklaim sudah ada. API tambahan dan detail auth/retensi tetap membutuhkan kesepakatan kedua penulis.

> **Keputusan arsitektur yang dipakai dokumen ini:** Satu backend HTTP milik Dias, satu game siswa milik Can, satu dashboard guru milik Dias. Kode implementasi tetap di repo masing-masing. HTTP client hanya ada di Can dan dashboard Dias. Skema bersama dikunci dari OpenAPI milik Dias dan diuji dari dua repo.

---

# TABLE OF CONTENTS

## BAGIAN I — MASTER OVERVIEW DAN KLAIM KEPEMILIKAN

1. [Hasil audit kode yang **sudah ada**](#1-hasil-audit-kode-yang-sudah-ada)
2. [Arsitektur akhir dan pemisahan deployment](#2-arsitektur-akhir-dan-pemisahan-deployment)
3. [Ownership dan batas kerja Can vs Dias](#3-ownership-dan-batas-kerja-can-vs-dias)
4. [Inventaris **seluruh** REST endpoint](#4-inventaris-seluruh-rest-endpoint)
5. [Kontrak data global dan konvensi](#5-kontrak-data-global-dan-konvensi)
6. [Sequence, identitas siswa, dan lifecycle](#6-sequence-identitas-siswa-dan-lifecycle)

## BAGIAN II — CAN / UJANG: GAME, HTTP CLIENT, DEPLOY FRONTEND

7. [Scope Can dan folder yang dikerjakan](#7-scope-can-dan-folder-yang-dikerjakan)
8. [Implementasi Can endpoint per endpoint](#8-implementasi-can-endpoint-per-endpoint)
9. [State machine, hubungan prediksi dan keputusan](#9-state-machine-hubungan-prediksi-dan-keputusan)
10. [HTTP client, retry queue, UX, dan keamanan di browser](#10-http-client-retry-queue-ux-dan-keamanan-di-browser)
11. [Build, deployment, dan acceptance Can](#11-build-deployment-dan-acceptance-can)

## BAGIAN III — DIAS: FASTAPI, MODEL, DATABASE, DASHBOARD

12. [Scope Dias dan folder yang dikerjakan](#12-scope-dias-dan-folder-yang-dikerjakan)
13. [Detail kontrak backend setiap endpoint siswa](#13-detail-kontrak-backend-setiap-endpoint-siswa)
14. [Endpoint dashboard/admin yang sudah ada](#14-endpoint-dashboardadmin-yang-sudah-ada)
15. [Desain database dan integritas data](#15-desain-database-dan-integritas-data)
16. [Security, performance, deployment, dan acceptance Dias](#16-security-performance-deployment-dan-acceptance-dias)

## BAGIAN IV — INTEGRASI BERSAMA DAN HANDOFF

17. [Sumber kontrak, kompatibilitas, versioning](#17-sumber-kontrak-kompatibilitas-versioning)
18. [Urutan implementasi, dependency, dan milestone](#18-urutan-implementasi-dependency-dan-milestone)
19. [Matriks contract test dan E2E lintas deployment](#19-matriks-contract-test-dan-e2e-lintas-deployment)
20. [Hal yang tidak boleh dibangun, risiko, dan belum dikunci](#20-hal-yang-tidak-boleh-dibangun-risiko-dan-belum-dikunci)
21. [Handoff siap kirim ke Ujang dan Dias](#21-handoff-siap-kirim-ke-ujang-dan-dias)
22. [Referensi kode yang diverifikasi](#22-referensi-kode-yang-diverifikasi)

---

# BAGIAN I — MASTER OVERVIEW DAN KLAIM KEPEMILIKAN

## 1. Hasil audit kode yang sudah ada

**Jangan menilai berdasarkan README historis semata.** Kode aktual menunjukkan hal berikut.

| Temuan | Can, branch `can` | Dias, branch `main` | Arti bagi integrasi |
|---|---|---|---|
| Aplikasi game | `implementation/package.json`, Next.js 14, React 18, Kaplay | `frontend/implementation/` juga memiliki game siswa | **Game resmi: Can**. Game Dias jangan dijadikan frontend produksi kedua. Jangan hapus dulu tanpa verifikasi bersama. |
| Mode deploy | `implementation/next.config.mjs` memakai `output: 'export'` | Compose Dias saat audit memasukkan service `web` untuk game Dias | Can bisa dihosting sebagai static site terpisah. Compose Dias perlu direstrukturisasi tanpa membuang backend/admin. |
| Prediksi | `implementation/src/prediction/partner-http-provider.ts` sudah melakukan POST, timeout, validasi Top-3 | `backend/app/main.py` memiliki `POST /predict`, `backend/app/inference.py` mengubah stroke ke tensor lalu inferensi | **Integrasi sebagian tersedia**, tetapi belum dites HTTP end-to-end. |
| Format drawing | `DrawingInput.strokes`, `hasInk`, `aspectRatio` pada `src/domain/types.ts` | `predict` menerima `drawing: dict`, inference membaca `drawing.strokes` dan `x/y` | Bentuk stroke inti cocok. Validasi server masih harus diperketat. |
| Decision HITL | State machine `accept/correct/override`, internal event `decision_made` | `POST /api/submissions` sudah menyimpan tiga jenis keputusan | Can **belum terlihat** memiliki perekam submission kelas pada file yang diverifikasi; perlu dibangun/diintegrasikan, jangan mengasumsikan sudah hidup. |
| Event internal | `src/domain/events.ts` dan `src/events/http-batch-sink.ts` adalah **draft**, server endpoint belum disepakati | Tidak ada endpoint event batch yang diverifikasi pada source backend | **Jangan aktifkan `NEXT_PUBLIC_EVENT_ENDPOINT`** untuk implementasi REST-only ini. |
| Kelas/siswa | Login/registrasi siswa bukan bagian yang tampak di `useLevelSession.ts`/`SketchbookApp.tsx` yang diperiksa | `GET /api/join/{token}`, `POST /api/join/{token}/students` sudah ada | Can perlu flow join dan student session client. |
| Keamanan kelas | Tidak ada klaim session-token siswa yang sudah terpasang | `join` hanya mengembalikan `student_id`; submission mempercayai `student_id` dan `candidates` dari browser | Harus diperkuat **sebelum** menyebut data sebagai hasil prediksi terverifikasi. |
| Admin/dashboard | Bukan scope Can | `backend/app/dashboard.py`, `frontend/admin/` sudah ada | Admin dan laporan dimiliki Dias. |
| Database | Tidak ada database server di static Can | `backend/app/db.py`, SQLite `submissions` | Semua persistent record kelas dikelola Dias. |

**Tiga koreksi atas desain lebih awal:**

1. Dalam `partner-http-provider.ts`, konteks opsional Can **saat ini dikirim sebagai `levelId`/`attemptId` camelCase**, bukan `level_id`/`attempt_id`. Jangan menyisipkan contoh body snake_case tanpa mengubah adapter dan tes.
2. Validator Can sekarang mengembalikan `candidates` dan provider meneruskan `provenance`, sehingga tambahan `predictionId` dari server **belum otomatis ikut tersimpan** dalam state game. Ini wajib diperbaiki bila memakai prediction receipt.
3. Source Can yang diperiksa saat audit tidak membuktikan file `implementation/src/classroom/session.ts` telah ada. File itu tidak boleh disebut sebagai implementasi Can yang sudah jadi. Di desain ini, modul classroom/client di Can adalah **pekerjaan baru**.

Label status di dokumen: **ADA** = endpoint/file terlihat pada source, bukan bukti live; **UBAH** = endpoint sudah ada tetapi kontraknya perlu diperluas; **BARU** = belum ditemukan dan harus ditambahkan; **OPSIONAL** = jangan dikerjakan sebelum ada kebutuhan yang diputuskan.

## 2. Arsitektur akhir dan pemisahan deployment

```text
                         PENGGUNA
        ┌────────────────────────┴─────────────────────────┐
        ▼                                                  ▼
  SISWA SMP                                            GURU/ADMIN
  Browser                                              Browser
        │                                                  │
        ▼                                                  ▼
┌─────────────────────────┐                      ┌────────────────────────┐
│ DEPLOY CAN              │                      │ DEPLOY DIAS            │
│ game.example.com        │                      │ admin.example.com      │
│ Next.js STATIC EXPORT   │                      │ Dashboard guru/admin   │
│ canvas + MediaPipe      │                      │ Auth admin, reports    │
│ UI Momo + Kaplay        │                      └───────────┬────────────┘
│ Accept/Correct/Override │                                  │ HTTPS REST
│ local retry queue       │                                  │
└──────────┬──────────────┘                                  │
           │ HTTPS REST                                     │
           │ /predict, /api/join, /api/submissions           │
           └──────────────────┬───────────────────────────────┘
                              ▼
                  ┌─────────────────────────┐
                  │ DEPLOY DIAS              │
                  │ api.example.com          │
                  │ FastAPI                  │
                  │ Model CNN + preprocessing│
                  │ Session/receipt/validation│
                  │ SQLite persistent volume│
                  └─────────────────────────┘
```

Semua host `*.example.com` **placeholder**, bukan domain yang telah ditentukan. Browser **langsung** memanggil HTTPS API Dias. Tidak ada server/API proxy tambahan di Can, tidak ada server inference di Can, tidak ada duplikasi database, dan tidak ada dua dashboard. Browser tetap melakukan rendering/physics/hand tracking secara lokal.

**Konsekuensi performa:** `POST /predict` memang harus ditunggu sebelum Top-3 bisa ditampilkan. `POST /api/submissions` **tidak boleh menahan animasi / gameplay**, tetapi perlu durable queue bila pencatatan penelitian tidak boleh hilang. Dashboard dan export tidak berada di jalur gameplay. Tidak ada jaminan anti-lag sebelum p50/p95 diuji di perangkat/jaringan target.

## 3. Ownership dan batas kerja Can vs Dias

| Unit pekerjaan / artefak | Pemilik kode | Pemanggil | Server yang menjalankan | Batas yang jelas |
|---|---|---|---|---|
| Canvas, kamera, input, normalisasi stroke ke `DrawingInput` | **Can** | Game Can | Browser siswa | Tidak mengirim frame kamera per frame |
| Top-3 popup, Accept/Correct/Override, behavior resolver, Momo | **Can** | Game Can | Browser siswa | Keputusan dan gameplay mengikuti label akhir siswa, bukan otomatis top-1 |
| HTTP API client siswa (predict, join, submissions, outcome) | **Can** | Game Can | Browser siswa | Klien saja, **tidak menerbitkan endpoint API publik** |
| Antrean retry keputusan dan outcome di browser | **Can** | Game Can | Browser siswa | Menunggu ACK server, tidak mengklaim tersimpan terlalu awal |
| `POST /predict`, model loading, label canonical | **Dias** | Can | FastAPI Dias | Model/confidence dihitung Dias, bukan Can |
| `GET/POST /api/join/...` dan student session | **Dias** | Can | FastAPI Dias | Issuer dan verifier session berada di backend |
| `POST /api/submissions`, PATCH outcome, validasi ownership | **Dias** | Can | FastAPI Dias | DB, idempotency, audit attribution di server |
| API admin/auth/kelas/export | **Dias** | Dashboard Dias | FastAPI Dias | Game Can tidak perlu admin credential |
| Dashboard | **Dias** | Guru | Hosting Dias | Tidak memodifikasi UI/game Can |
| OpenAPI resmi | **Dias** penanggung jawab publikasi; **disepakati bersama** | Can + Dias | Git tagged artifact, docs backend | Dias tidak boleh breaking-change sepihak; Can tidak mengedit master server tanpa review |
| Integrasi/contract test | **Can dan Dias** | CI kedua repo | Test env kedua tim | Hasil mock bukan bukti backend live |

**Claim matrix:** Jika masalah berasal dari *schema/HTTP status* yang server kirim, Dias yang mengubah backend dan golden response; jika berasal dari *cara game membentuk request, menyimpan token, atau menggunakan response*, Can yang mengubah adapter. Jika label model berbeda dengan vocabulary game, Dias memberi katalog label model dan Can menentukan mapping behavior level. Jika dashboard salah menginterpretasi decision, Dias memeriksa query; Can memeriksa event/POST yang dikirim.

## 4. Inventaris seluruh REST endpoint

### 4.1 Endpoint yang dipakai game Can

| Method/path pada API Dias | Status | Dipakai kapan | Caller Can | Kebutuhan utama | Owner server |
|---|---|---|---|---|---|
| `GET /health` | **ADA** | Smoke check/deployment, bukan polling per frame | Ops/CI Can | `200 {"status":"ok"}` hanya liveness | Dias |
| `GET /api/v1/model-info` | **BARU** | Awal sesi atau cache katalog | API client Can | Model version, kategori canonical, protocol version | Dias |
| `GET /api/join/{token}` | **ADA** | Siswa membuka link kelas | Classroom client Can | Info kelas untuk join; minimalisasi data siswa lain | Dias |
| `POST /api/join/{token}/students` | **UBAH** | Siswa bergabung | Classroom client Can | Keluarkan student session token terikat kelas/siswa | Dias |
| `POST /predict` | **UBAH** | Satu gambar disubmit | Prediction provider Can | Top-3 + `predictionId` + `modelVersion` | Dias |
| `POST /api/submissions` | **UBAH** | Accept/Correct/Override selesai | Submission client Can | Simpan receipt keputusan, idempotent | Dias |
| `PATCH /api/submissions/{id}/outcome` | **BARU** | Hasil gameplay sudah diketahui | Outcome client Can | Simpan outcome final dan retry count | Dias |

**7 endpoint client-facing** pada rancangan ini: 5 sudah ada secara path (termasuk health) dan 2 baru; sebagian endpoint existing perlu penambahan kontrak. `GET /health` tidak perlu dikirim setiap murid menggambar.

### 4.2 Endpoint khusus dashboard Dias (sudah ada)

| Method/path | Pemakai | Pemilik | Penanda |
|---|---|---|---|
| `POST /api/auth/login` | Dashboard login | Dias | ADA |
| `GET /api/auth/me` | Dashboard sesi admin | Dias | ADA |
| `POST /api/auth/logout` | Dashboard logout | Dias | ADA |
| `GET /api/schools` | Superadmin | Dias | ADA |
| `POST /api/schools` | Superadmin | Dias | ADA |
| `GET /api/schools/{school_id}` | Superadmin | Dias | ADA |
| `POST /api/schools/{school_id}/admins` | Superadmin | Dias | ADA |
| `GET /api/classes` | Admin/superadmin | Dias | ADA |
| `POST /api/classes` | Admin/superadmin | Dias | ADA |
| `GET /api/classes/{class_id}` | Admin/superadmin | Dias | ADA |
| `DELETE /api/classes/{class_id}` | Admin/superadmin | Dias | ADA |
| `GET /api/classes/{class_id}/submissions` | Dashboard kelas | Dias | ADA |
| `GET /api/submissions/{submission_id}/image.png` | Galeri | Dias | ADA |
| `GET /api/classes/{class_id}/export.csv` | Superadmin | Dias | ADA |
| `GET /api/classes/{class_id}/export.zip` | Superadmin | Dias | ADA |

Daftar di atas diperiksa dari `backend/app/dashboard.py`. Jangan memindahkan endpoint admin ke Can; jangan memanggilnya memakai token siswa. Proteksi admin/school isolation tetap berlaku. Saat audit, `backend/app/auth.py` masih mengizinkan token melalui query untuk beberapa penggunaan image/download; ini perlu dipertimbangkan ulang karena risiko kebocoran melalui log/referrer.

### 4.3 API yang **tidak** dibuat sekarang

- Tidak ada `POST /api/events/batch` karena **REST-only dan scope minimum integrasi**; sink event HTTP draft Can tetap nonaktif.
- Tidak ada `WS /predict`, streaming model, live dashboard SSE, Redis/Kafka/RabbitMQ, GraphQL, GRPC.
- Tidak ada duplikat `POST /predict` di server Can.
- Tidak ada API untuk setiap stroke pointer atau setiap update fisika.
- Tidak ada login admin/guru di frontend Can.

Jika penelitian kemudian mewajibkan sequence redraw/interaksi granular, desain endpoint REST **terpisah** berdasarkan kebutuhan evaluasi yang benar-benar diputuskan. Jangan menyebut data `submissions + outcome` sudah merekam semua perilaku siswa.

## 5. Kontrak data global dan konvensi

### 5.1 Konvensi naming yang menghindari mismatch

**Keputusan implementasi yang direkomendasikan:**

- JSON `/predict` menggunakan `drawing`, dengan optional `levelId`, `attemptId`, `contractVersion` **camelCase**, karena Can `partner-http-provider.ts` sudah mendukung ini di balik `NEXT_PUBLIC_PREDICTION_SEND_CONTEXT`.
- JSON `/predict` **response** mengandung `candidates`, `predictionId`, `modelVersion`, `contractVersion`, menambah field secara additive ke respons Dias yang sekarang hanya `candidates`.
- JSON endpoint `/api/submissions` menggunakan `level_id`, `attempt_id`, `prediction_id`, `decision_type`, `source_rank`, `final_label`, **snake_case**, konsisten dengan Pydantic dan endpoint Dias yang sudah ada. Pemetaan **hanya di adapter HTTP Can**, bukan mengubah seluruh tipe domain game.
- Di FastAPI, beri Pydantic alias eksplisit hanya untuk field camelCase di prediksi. Jangan menerima dua nama field ambigu tanpa tes.
- Seluruh timestamp server UTC ISO-8601; ID server adalah opaque identifier (jangan asumsikan integer kecuali memang endpoint mengembalikan integer). `student_id` bukan credential.
- `decision_type`: `accept | correct | override`; `outcome`: `success | fail` (mengikuti event `gameplay_result` Can); `behavior`: `solid | danger | unresolved` (per level, bukan klasifikasi model global).

**Jangan campur:** `attemptId` dari game = identitas satu gambar/percobaan; `predictionId` dari server = receipt prediksi; `submission_key` dari browser = idempotency untuk POST keputusan; `submission.id` dari server = ID record DB; `student_session_token` = credential sesi siswa. Ini lima konsep berbeda.

### 5.2 Drawing contract

```json
{
  "drawing": {
    "strokes": [
      [{"x": 0.12, "y": 0.25}, {"x": 0.21, "y": 0.36}],
      [{"x": 0.48, "y": 0.62}, {"x": 0.66, "y": 0.68}]
    ],
    "hasInk": true,
    "aspectRatio": 1.0
  }
}
```

Kedua repo sudah punya jalur stroke `x,y`. `width` point opsional bila backend mendukung, tetapi Can tidak perlu mengirimkannya. Rentang koordinat `x,y` finite [0,1], stroke count dan total point harus dibatasi server, `hasInk=true` tidak dipercaya begitu saja tanpa stroke aktual. `aspectRatio` harus positif finite. Jumlah maksimal 20.000 point saat submission **sudah terlihat** dalam `classroom.py`, tetapi sebaiknya dibuat konsisten untuk `/predict` dan dilengkapi body-size limit. Ini limit eksisting, bukan hasil benchmark performa.

**Aspek konsekuensi:** model Dias memproses stroke menjadi raster 28×28 di `inference.py`; jangan kirim PNG lalu menganggap same input contract. Aspek/orientasi dan normalisasi bbox diuji golden fixture antara browser dan backend untuk memastikan tidak mendistorsi label.

### 5.3 Prediksi bukan kebenaran dan demo bukan pengujian penelitian

Confidence adalah skor model, bukan bukti benar. Top-3 harus tiga kandidat unik, confidence finite dalam [0,1], urut menurun; tidak perlu memaksa jumlah ketiganya = 1. Data dari `MockPredictionProvider` Can **tidak boleh** tercatat sebagai prediksi `partner` yang terverifikasi. Tampilkan kesalahan jaringan sebagai error/retry, jangan diam-diam mengganti ke mock. Validasi semantic label dilakukan di client dan server menurut masing-masing scope.

### 5.4 Envelope error REST standar **[USULAN]**

```json
{
  "error": {
    "code": "PREDICTION_NOT_FOUND",
    "message": "Prediksi tidak tersedia atau kedaluwarsa.",
    "requestId": "req-example"
  }
}
```

Dias dapat mempertahankan error FastAPI/Pydantic lama untuk endpoint lama selama migrasi; Can membuat adapter error ke kategori `timeout`, `network`, `invalid-response`, `unauthorized`, `conflict`, `server-error`. Jangan memaksa detail stack trace, ID siswa, token, atau data pribadi masuk pesan pengguna. Header `X-Request-ID` opsional untuk korelasi log internal, bukan credential.

## 6. Sequence, identitas siswa, dan lifecycle

```text
GURU (Dias Admin) ── create class ──► API Dias ──► join link
                                              │
SISWA buka game Can + token kelas ◄────────────┘
  │
  ├── GET /api/join/{token}               -> metadata kelas
  ├── POST /api/join/{token}/students     -> student session token [BARU dalam respons]
  ├── menggambar di browser, stroke lokal
  ├── POST /predict                       -> Top-3 + predictionId [UBAH]
  ├── Accept / Correct / Override         -> label final + behavior LOCAL
  ├── POST /api/submissions               -> id submission [UBAH]
  │      ╰─ antrean reliable; gameplay TIDAK menunggu network ACK
  ├── local gameplay / Kaplay
  ├── PATCH /api/submissions/{id}/outcome -> hasil permainan [BARU]
  └── guru membuka dashboard             -> API kelas/submission/export
```

**Mode bermain tanpa link kelas:** `POST /predict` tetap boleh dilakukan bila server membuka mode demo terbatas. Tidak perlu join. **Tidak membuat submission** yang berpura-pura berasal dari siswa kelas. Prediksi publik dibatasi rate/body dan tidak menyimpan identitas siswa. Mode kelas menggunakan sesi siswa; kebijakan siapa boleh join dan bagaimana verifikasi nomor absen masih harus ditentukan bersama sekolah.

**Aturan penting untuk riset:** Setelah browser mendapat prediction receipt, metadata Top-3 asli disimpan atau dibuktikan secara server-side oleh Dias. Saat POST keputusan, server mengambil confidence dari receipt, **bukan** percaya pengiriman candidates oleh browser. Receipt untuk kelas perlu diikat ke student session, hash gambar canonical, attempt, dan model version; receipt kedaluwarsa harus ditangani eksplisit. Ini tambahan desain, bukan perilaku backend sekarang.

---

# BAGIAN II — CAN / UJANG: GAME, HTTP CLIENT, DEPLOY FRONTEND

## 7. Scope Can dan folder yang dikerjakan

**Repo:** `lustresense/hitl-momo`, **branch integrasi:** `can` (buat branch kerja fitur/PR, jangan mutasi langsung `can` tanpa review). Root aplikasi **saat audit:** `implementation/`.

| Path | Status | Tindakan Can |
|---|---|---|
| `implementation/src/domain/types.ts` | ADA | Perluas tipe `PredictionResult` dengan `predictionId?`, `modelVersion?` atau gunakan tipe transport terpisah dan buat pemetaan eksplisit. Domain gameplay jangan bergantung pada DB. |
| `implementation/src/prediction/partner-http-provider.ts` | ADA | Pertahankan fetch/abort/validasi. Parse dan teruskan metadata receipt + token provider terikat sesi kelas. |
| `implementation/src/prediction/validation.ts` | ADA | Validasi tambahan `predictionId`, `modelVersion` tanpa membuang field; ketat untuk mode kelas yang memerlukan receipt. |
| `implementation/src/prediction/model-contract.ts` | ADA DRAFT | Sinkronkan hanya setelah OpenAPI Dias disepakati; hilangkan contoh lawas yang menyesatkan. |
| `implementation/src/config/env.ts` | ADA | Tambah `NEXT_PUBLIC_API_BASE_URL` / konfigurasi path secara konsisten. Pertahankan mode `partner` vs `mock` terpisah. |
| `implementation/src/app/state-machine.ts` | ADA | Jadikan snapshot prediction+attempt+decision tersedia untuk builder submission. Jangan kirim POST langsung dari pure state machine kalau mencampur domain dengan jaringan. |
| `implementation/src/app/hooks/useLevelSession.ts` | ADA | Menautkan controller, provider, dan layer classroom/session. Event sink draft tidak dijadikan transport submission penelitian. |
| `implementation/src/domain/events.ts` | ADA DRAFT | Boleh untuk observasi internal UI. `decision_made` **tidak membawa stroke atau predictionId**, jadi tidak cukup dipakai sendirian untuk membentuk submission. |
| `implementation/src/events/http-batch-sink.ts` | ADA DRAFT | Jangan gunakan sebagai penyimpanan keputusan inti. Queue ini mengizinkan drop oldest dan best-effort, bukan ledger penelitian. |
| `implementation/src/api/http-client.ts` | **[USULAN BARU]** | Wrapper fetch JSON, base URL, error parse, request cancellation dan auth. |
| `implementation/src/api/classroom-client.ts` | **[USULAN BARU]** | GET join info, POST join siswa, lifecycle student session. |
| `implementation/src/api/submission-client.ts` | **[USULAN BARU]** | POST submission + PATCH outcome, typed response, idempotency. |
| `implementation/src/api/outbox.ts` | **[USULAN BARU]** | Durable queue IndexedDB untuk submission/outcome, ownership dan retry. Bisa nama/path lain **setelah audit struktur aktual**, tidak harus literal. |
| `implementation/src/app/hooks/useClassroomSession.ts` | **[USULAN BARU]** | Menghubungkan join link → student token → HTTP client. |
| `implementation/tests/` atau folder test existing | perlu cek nama folder | Tambah consumer/contract/error/retry tests dan E2E normal UI. |
| `implementation/.env.example` atau sample env yang benar-benar ada | verifikasi dahulu | Isi public build variables, tanpa secret. |

**Tidak boleh dibuat di Can:** `backend/` baru, model Keras, migrasi SQLite, auth guru, dashboard baru, server Next.js API routes. Kode Can tetap bisa berjalan saat backend mock untuk UI, tetapi mode `partner` saat evaluasi harus gagal jelas bila API gagal.

## 8. Implementasi Can endpoint per endpoint

### CAN-01 — `GET /api/join/{token}`

- **Trigger:** siswa membuka game melalui link kelas yang guru buat pada dashboard Dias.
- **Caller:** [USULAN] `api/classroom-client.ts`.
- **Request:** token di path; tidak perlu student credential sebelum join.
- **Response yang sudah ada:** `class_name`, `school_name`, `student_count`, `taken_numbers`.
- **UI Can:** layar identifikasi kelas, pemilihan nomor absen, nama yang diperlukan. Hindari menampilkan daftar identitas siswa lain; `taken_numbers` cukup sebagai petunjuk occupied, bukan bukti auth.
- **Failure:** `404` link salah; `429` rate limit; jaringan offline -> tombol coba lagi. Jangan memindahkan murid ke kelas lain diam-diam.

### CAN-02 — `POST /api/join/{token}/students`

Request existing:

```json
{"number": 7, "name": "Nama samaran"}
```

Response **target baru**:

```json
{
  "student_id": 12,
  "number": 7,
  "name": "Nama samaran",
  "class_name": "Kelas 7A",
  "student_session_token": "opaque-token-dari-server",
  "expires_in": 7200
}
```

`expires_in` contoh parameter rancangan, **bukan TTL yang sudah diputuskan**. Token hanya disimpan klien runtime atau storage yang dipilih setelah threat review, tidak dimasukkan ke `NEXT_PUBLIC_*`, URL, analytics, console, atau screenshot. Sesi dikeluarkan Dias; Can tidak membuat token sendiri.

**Catatan keamanan:** endpoint Dias yang ada menggunakan `ON CONFLICT (class_id, number) DO UPDATE SET name = ...`, sehingga siapa pun dengan link dapat mengambil alih nomor yang sama. Token sesi saja tidak cukup untuk membuktikan siswa yang benar. Untuk uji penelitian nyata, perlu aturan join/rejoin yang disetujui guru, misalnya code per-seat atau mekanisme kelas yang mengunci identitas. Jangan diam-diam menganggap nama/nomor absen sebagai auth kuat.

### CAN-03 — `GET /api/v1/model-info` [BARU]

Response contoh yang harus diberikan Dias:

```json
{
  "contractVersion": "1.0",
  "modelVersion": "model-deploy-placeholder",
  "labels": ["apple", "banana", "cat"],
  "topK": 3,
  "coordinateSystem": "bbox-normalized-0-1"
}
```

Label di atas **contoh**, bukan katalog terverifikasi. Can menyimpan cache per deployment/versi. Jangan minta metadata setiap frame. Can menentukan `behaviorMap` per level, tidak memaksa Dias mengganti kategori model agar cocok dengan nama objek gameplay. Jika vocabulary game belum mendukung label respons, tampilkan fallback `unresolved` atau error sesuai aturan level yang dipilih, bukan memalsukan label.

### CAN-04 — `POST /predict` [UBAH]

Can sudah punya `PartnerHttpPredictionProvider.predict()` dan `AbortController` default 8 detik. Jalur existing harus dipertahankan. **Jangan kirim gambar sebagai base64 atau stream kamera.**

Request target:

```json
{
  "drawing": {
    "strokes": [[{"x": 0.1, "y": 0.2}, {"x": 0.2, "y": 0.4}]],
    "hasInk": true,
    "aspectRatio": 1
  },
  "attemptId": "1b75642c-aefa-44f7-9aee-986e4d501d5e",
  "levelId": "level-1",
  "contractVersion": "1.0"
}
```

Response target, **nilai contoh**:

```json
{
  "candidates": [
    {"label": "apple", "confidence": 0.72},
    {"label": "banana", "confidence": 0.18},
    {"label": "cat", "confidence": 0.05}
  ],
  "predictionId": "pred_example_123",
  "modelVersion": "model-deploy-placeholder",
  "contractVersion": "1.0"
}
```

**Implementasi wajib:** `PredictionResult`/validator/provider meneruskan `predictionId`, bukan hanya `candidates`. Mode kelas menuntut receipt; kalau receipt hilang, keputusan boleh dipakai untuk demo interaksi tetapi tidak boleh dicatat sebagai verified submission penelitian. `sendContext` yang sekarang default OFF dinyalakan **setelah** Dias mendukung alias dan preflight CORS. `Authorization` bearer ditambahkan runtime dari sesi siswa, tidak dari variabel build publik.

**Error UI:** failed/timeout tetap mempertahankan stroke; ada retry dan redraw. No silent mock fallback. Abort request usang jika user berpindah level atau sketsa berubah, dan pastikan respons lama tidak menimpa state baru (stale-response guard dengan attempt key).

### CAN-05 — `POST /api/submissions` [UBAH]

Request target dengan sesi siswa (`Authorization: Bearer <student_session_token>`):

```json
{
  "submission_key": "7b0a20bb-5bc7-4516-b6a4-d1bc6ed4c212",
  "attempt_id": "1b75642c-aefa-44f7-9aee-986e4d501d5e",
  "prediction_id": "pred_example_123",
  "level_id": "level-1",
  "strokes": [[{"x": 0.1, "y": 0.2}, {"x": 0.2, "y": 0.4}]],
  "decision_type": "correct",
  "source_rank": 2,
  "final_label": "banana",
  "redraw_count": 0
}
```

**Can mengirim:** stroke dari `FlowController.drawingInput`, metadata prediction yang baru dilestarikan, keputusan final dari `FlowController.decision`, attempt dan submission idempotency key yang dibuat sekali per keputusan. **Bukan** dari event `decision_made` saja karena event existing tidak menyertakan stroke/receipt/confidence. Can tidak mengirim `student_id` yang dipakai server untuk mengotorisasi; server mengambil dari token. Can tidak mengirim `candidates` sebagai sumber kebenaran terverifikasi.

Response pertama `201`:

```json
{"id": 321, "status": "stored"}
```

Retry dengan key+payload sama mengembalikan ID yang sama, status `200` atau `201` **harus dikunci dalam OpenAPI**; key sama tapi payload beda `409`. Hasil gameplay mulai setelah keputusan, **tidak menunggu** POST. Simpan job pengiriman ke IndexedDB sebelum janji “akan direkam”; hapus queue hanya ketika server ACK. Jika user menutup tab dan browser memblok storage, beritahu bahwa pencatatan belum terjamin.

### CAN-06 — `PATCH /api/submissions/{id}/outcome` [BARU]

```json
{"outcome": "success", "behavior": "solid", "retry_count": 1}
```

Response target `200 {"id":321,"status":"stored"}`. Pemicu berasal dari `recordGameplayAttempt()` dan retry count, **bukan** prediksi AI. Outcome hanya dikirim setelah Can menerima submission server ID. Jika gameplay selesai sebelum POST keputusan sukses, antrean outcome menunggu ACK submission. Jika ada beberapa gameplay attempt, desain endpoint ini mencatat **outcome final/agregat** saja. Jangan salah klaim bahwa semua retry/interaksi sudah tersimpan detail.

### CAN-07 — `GET /health` (opsional untuk CI)

Tidak wajib untuk siswa. Gunakan smoke test deployment CI, bukan setiap game load atau render frame. Backend status sehat tidak membuktikan model inference, DB, maupun dashboard berfungsi; perlu E2E sintetis terpisah.

## 9. State machine, hubungan prediksi dan keputusan

Titik integrasi yang sudah tampak di `state-machine.ts`:

- `submitDrawing()` menyimpan `drawingInput`, mengirim event internal, lalu `runPrediction()`.
- `runPrediction()` menyimpan `prediction`, masuk `evaluating`.
- `applyDecision()` menyimpan `decision` + `behavior`, berpindah `falling`, memancarkan `decision_made`.
- `recordGameplayAttempt()` memancarkan `gameplay_result`.

**Tambahkan orchestration adapter di luar pure state machine:** baca snapshot drawing+prediction+decision yang konsisten per `attemptId`, buat satu `submission_key`, enqueue HTTP POST; saat `gameplay_result`, buat outcome yang dipasangkan ke attempt/submission yang tepat. Jangan mengikat “last submission global” karena siswa bisa membuat objek lain sebelum request sebelumnya selesai. Semua key harus per-attempt/per-creation.

`Redraw` berarti percobaan baru, bukan keputusan keempat. Bila siswa menggambar ulang setelah prediksi lalu mendapat prediksi baru, jangan kirim submission untuk sketsa yang tidak pernah diputuskan. `redraw_count` pada submission akhir hanya ringkasan recovery bila definisinya disepakati, bukan seluruh rekaman history. Correct menerima rank 2/3, Override tidak punya source rank; backend memastikan label final konsisten dengan receipt.

## 10. HTTP client, retry queue, UX, dan keamanan di browser

### 10.1 Konfigurasi public build [USULAN]

```dotenv
NEXT_PUBLIC_PREDICTION_MODE=partner
NEXT_PUBLIC_API_BASE_URL=https://api.example.com
NEXT_PUBLIC_PREDICTION_ENDPOINT=https://api.example.com/predict
NEXT_PUBLIC_PREDICTION_SEND_CONTEXT=true
NEXT_PUBLIC_PREDICTION_TIMEOUT_MS=8000
# REST-only: jangan set NEXT_PUBLIC_EVENT_ENDPOINT
```

`NEXT_PUBLIC_API_BASE_URL` baru dan perlu implementasi; variabel `PREDICTION_ENDPOINT` existing. Semuanya ter-bundle pada **build time** karena Next.js static export. Ganti host API => rebuild frontend jika konfig hanya lewat `NEXT_PUBLIC_*`. Jangan menyimpan private API key, admin token, atau `student_session_token` di build env.

### 10.2 Durable queue untuk record inti

- Gunakan IndexedDB dengan dua jenis job `submission` dan `outcome` atau satu queue berjenis. Tidak perlu library antrean server.
- Job dibuat **sebelum** request HTTP dan mengandung key stabil; `pending → sending → acknowledged` untuk UI, `retryable-error` bila jaringan/5xx/429/timeout, `blocked` bila auth expired/permanent 4xx.
- Jangan drop oldest secara diam-diam. Jika kuota browser habis, tampilkan status “Belum tersimpan” dan jangan mengklaim complete dataset.
- Retry exponential backoff, bounded + jitter (angka uji harus dikalibrasi), retry saat `online`/halaman aktif; jangan spin saat offline.
- Jangan kirim submission duplikat dengan key baru karena retry timeout. Server dedup dengan key lama.
- Respons `409` harus diperiksa: kalau idempotency collision payload berbeda, berhenti dan laporkan ke error log, jangan replace data silently.
- `401/403` stop retry sampai student session sah; jangan mencoba admin auth. `422/413` dianggap invalid/permanent, tampilkan error dan simpan untuk audit lokal sebatas kebijakan privasi.
- Request tidak boleh menahan frame Kaplay, hand tracking, atau user input. Simpan queue asinkron.
- Jangan mengklaim `sendBeacon` = tersimpan di server; ACK yang benar hanya dari HTTP response yang terobservasi. Browser background delivery best-effort.

### 10.3 Ketentuan keamanan browser

- Hanya HTTPS di production; atur `connect-src` CSP sesuai host API; credential per siswa; CORS adalah kontrol browser **bukan** autentikasi.
- Jangan kirim secret admin atau nama/nomor absen melalui telemetry draft; jangan log request headers authorization.
- Gunakan token join hanya untuk proses join, bukan bukti kepemilikan record setelah session dibuat.
- Saat token sesi tidak valid/kedaluwarsa, jangan memasukkan request keputusan ke endpoint tanpa identitas, dan jangan mendiamkan kegagalan.
- Jangan menyimpan hasil `mock` sebagai `partner`; provenance harus ikut dalam metadata UI dan audit jika diperlukan.

## 11. Build, deployment, dan acceptance Can

### Deployment Can

1. Audit branch `can` dan buat branch implementasi API, jangan menghapus gameplay/perubahan visual.
2. `npm ci`, `npm run typecheck`, `npm test`, `npm run build`; validasi static export menghasilkan output yang benar.
3. Host `implementation/out/` pada static hosting/CDN yang dipilih Can. **Jangan** memakai `next start` sebagai runtime static export, walaupun script `start` masih tertera di `package.json`.
4. Build environment menunjuk origin HTTPS Dias dan CORS Dias mengizinkan origin Can yang riil.
5. Bila deployment game pernah dilakukan lewat tunnel/dev server, itu **bukan** otomatis bukti static deployment baru; verifikasi URL, TLS, preload asset, refresh deep link, performance, dan CSP.

### Checklist acceptance Can

- [ ] Link kelas → join → session token dipakai tanpa mengekspos token di URL/log.
- [ ] Input pointer/touch dan input kamera yang memang terpasang menghasilkan schema drawing sama.
- [ ] POST `/predict` menunjukkan Top-3 real, confidence terurut, modelVersion dan predictionId tidak hilang.
- [ ] Salah format, OOV, gagal CORS, 5xx, timeout → UI recovery, bukan mock diam-diam.
- [ ] `accept`, `correct` rank 2/3, `override` → keputusan game benar, label final bukan selalu top1.
- [ ] Redraw sebelum keputusan tidak membuat submission palsu.
- [ ] Satu keputusan membuat **satu** submission_key stabil; retry offline/online menghasilkan satu DB row.
- [ ] Gameplay tetap bisa bergerak ketika POST pending.
- [ ] Outcome disimpan hanya sesudah submission_id diketahui, dan berpasangan ke objek/attempt yang tepat.
- [ ] Tidak ada HTTP request ke event endpoint draft pada mode REST-only.
- [ ] Screenshot + video fresh pointer normal membuktikan gameplay/keputusan; tidak force click/test hook.

---

# BAGIAN III — DIAS: FASTAPI, MODEL, DATABASE, DASHBOARD

## 12. Scope Dias dan folder yang dikerjakan

**Repo:** `MuhammadDias/HITL`, branch baseline `main` (buat branch feature/PR). Endpoint publik tetap dilayani **satu** FastAPI.

| Path | Status | Tindakan Dias |
|---|---|---|
| `backend/app/main.py` | ADA | Pertahankan `/predict`, `/health`; model request/response Pydantic typed + metadata; pindahkan CORS allowlist ke konfigurasi environment. |
| `backend/app/inference.py` | ADA | Pertahankan inferensi+warmup; validasi drawing sebelum rasterisasi, tangani model version/catalog. |
| `backend/app/classroom.py` | ADA | Pertahankan join/submissions routes, migrasikan session auth dan receipt verification secara additive. |
| `backend/app/db.py` | ADA | Migrations idempotent, constraints/indeks/backup, tables prediction receipt/student sessions/outcome. |
| `backend/app/auth.py` | ADA | Admin auth tetap terpisah dari student session. Audit token via query parameter dan log. |
| `backend/app/dashboard.py` | ADA | Admin endpoint yang sudah ada tetap berfungsi; sesuaikan stats/export untuk provenance/outcome bila diperlukan. |
| `backend/app/reports.py` | ADA dari import | Preserve render PNG/export; jangan mengganti data stroke jadi upload file tanpa alasan. |
| `backend/app/schemas/*.py` atau sejenis | **[USULAN]** | Typed Pydantic schemas, alias predict camelCase, submission snake_case. Temukan lokasi yang cocok dari struktur aktual. |
| `backend/app/model_info.py` | **[USULAN]** | `GET /api/v1/model-info` atau fungsi sederhana di existing router. |
| `backend/app/student_sessions.py` | **[USULAN]** | Issue/validate student token, expiry/revocation. |
| `backend/app/prediction_receipts.py` | **[USULAN]** | Simpan receipt+canonical hash+model version dan cari by prediction ID. |
| `backend/app/migrations/` | **[USULAN]** | Migrasi DB aman, jangan hanya menambah `CREATE TABLE` dan mengasumsikan existing table berubah. |
| `frontend/admin/` | ADA | Konsumsi API dashboard sendiri; ganti link game ke deployment Can. |
| `docker-compose.yml` dan `deploy/Caddyfile` | ADA | Lepaskan ketergantungan pada `web` game Dias sambil mempertahankan reverse proxy/HTTPS untuk API dan dashboard. |
| `contracts/openapi.json` (atau `.yaml`) | **[USULAN]** | Artefak OpenAPI terbitan FastAPI, dibekukan/tag, golden fixtures, API changelog. |

**Jangan melakukan:** rewrite Next.js game Can, deploy game Dias sebagai aplikasi resmi tanpa kesepakatan, menjadikan FastAPI engine gameplay per frame, menambahkan broker tanpa ukuran kebutuhan, atau mengganti seluruh SQLite menjadi Postgres tanpa benchmark.

## 13. Detail kontrak backend setiap endpoint siswa

### DIAS-01 — `GET /health` [ADA]

Sekarang sudah `200 {"status":"ok"}` di `main.py`. Tetap sebagai *liveness* sederhana. Untuk monitoring deployment yang perlu memastikan model/DB sehat dapat dibuat readiness check internal terpisah, **jangan** memaksa `/health` publik melakukan inferensi mahal per hit. Tidak ada request game per frame.

### DIAS-02 — `GET /api/v1/model-info` [BARU]

- Sumber `labels` = kategori aktual (`config.CATEGORIES`) dan manifest artefak model yang benar-benar ter-load.
- Model version harus berasal dari release/artefak/manifest, bukan request browser atau string palsu.
- `topK=3`, coordinate schema, contract version; jangan mengungkap path filesystem/model secret.
- Cache metadata sesuai release; refresh sesudah model deploy. Jika berubah, kontrak Can mengetes vocabulary.

### DIAS-03 — `GET /api/join/{token}` [ADA]

Saat ini mengembalikan info kelas termasuk `taken_numbers`. Pertahankan minimal yang dibutuhkan UI Can. Endpoint memakai link kelas yang dapat dibagikan, jadi rate limit dan hindari membuka nama siswa secara publik. 404 untuk token invalid; jangan berikan detail internal sekolah yang tidak perlu.

### DIAS-04 — `POST /api/join/{token}/students` [UBAH]

Existing body `number` dan `name`. Existing response belum memberi student auth. Tambahkan penerbitan student session token server-side dan pemetaan ke `class_id`, `student_id`, `expires_at` dengan token opaque random yang disimpan hashed bila implementasi memadai. **Jangan pakai sesi admin `users/sessions` sebagai student session**, karena security domain dan role-nya berbeda.

**Syarat desain:** Rejoin tidak boleh membiarkan orang dengan link + nomor absen mengambil alih record siswa lain. Tentukan kebijakan teacher-approved rejoin atau claim-code per siswa sebelum uji kelas nyata. Mode prototype boleh tetap ditandai weak identity, tetapi data itu jangan diklaim identitas siswa terautentikasi. Agar tetap sederhana, tidak perlu OAuth sekolah untuk scope awal bila code per-seat sudah memadai.

### DIAS-05 — `POST /predict` [ADA/UBAH]

Request existing `DrawingPayload` hanya `drawing: dict`. Tambahkan field opsional **camelCase** `attemptId`, `levelId`, `contractVersion`. Validasi field `drawing` di server (bukan `dict` bebas) dan batasi body size/total points serta nonfinite. Response tetap `candidates` agar client lama bisa jalan, tambah `predictionId`, `modelVersion`, `contractVersion`.

**Prediction receipt kelas:**
- Generate ID server opaque, rekam waktu, student/class owner (bila token ada), attempt, hash gambar canonical (mis. canonical JSON terstandar dan SHA-256), model version, Top-3 asli dan status/expiry.
- Receipt diciptakan hanya untuk mode kelas bila ingin menjaga mode demo tetap stateless. Saat server gagal menyimpan receipt pada mode kelas, prediksi yang hendak dicatat sebagai data verified harus dikategorikan error; jangan sukses seolah receipt ada padahal DB gagal.
- Jangan menyimpan raw stroke dua kali di receipt jika hash sudah cukup dan submission akan menyimpan stroke. Simpan Top-3 + hash + owner; ini menjaga ukuran DB. Retention/TTL harus cukup untuk retry submission yang wajar, **belum ditetapkan**.
- Jika receipt sudah dikonsumsi, tentukan aturan satu keputusan per receipt (recommended), replay dengan key sama tetap idempotent.
- Public demo: boleh `predictionId: null`, tetapi jangan bisa mengirim submission penelitian memakai null receipt.

**Hindari celah:** validasi array stroke sebelum `drawing_to_tensor` karena `float(...)` pada nilai aneh/nan/inf berpotensi error; rate limit inference, request queue/concurrency sesuai hasil load test; beri error HTTP jelas. Startup `load_model()` sudah ada, jangan reload setiap request.

### DIAS-06 — `POST /api/submissions` [ADA/UBAH]

Existing menerima `join_token`, `student_id`, `candidates`, `decision_type`, `source_rank`, `final_label`, dan langsung `INSERT`. **Rancangan baru**:

- Authorization bearer student session wajib untuk record *verified*; identitas siswa diambil dari sesi, tidak dari JSON `student_id`.
- Wajib `submission_key` unik per siswa/kelas; collision key dan payload berbeda -> 409; retry identik -> ID yang sama. Buat unique constraint dan lakukan transaksi untuk atomic dedup, bukan hanya SELECT lalu INSERT tanpa locking.
- `prediction_id` wajib untuk kelas verified; cek receipt milik siswa sama, belum expired/invalid, hash drawing sesuai, level/attempt konsisten, dan Top-3 asli dari server.
- `decision_type=accept` -> `source_rank=1`, final_label kandidat #1.
- `decision_type=correct` -> `source_rank∈{2,3}`, final_label cocok kandidat #2/#3.
- `decision_type=override` -> `source_rank=null`, final_label harus legal menurut vocabulary override yang disepakati. Apakah override label bisa kebetulan sama dengan kandidat perlu definisi keputusan UI Can, bukan aturan asal server.
- `redraw_count` boleh disimpan sebagai agregat bila field dan interpretasinya sudah disepakati. Jangan langsung dianggap history lengkap.
- Server menulis snapshot candidates dan confidence dari receipt, menandai `provenance=partner_verified` hanya bila semua cek lolos. `legacy/unverified` dari data lama jangan dicampur dalam analisis terverifikasi.
- Respons pertama 201 ID baru, retry identik respons sesuai OpenAPI (recommended 200), semua response deterministik.

**Migrasi backwards-compatible:** existing dashboard membaca tabel `submissions` dan kolom `top1_label`, `top1_confidence`. Tambah data tanpa membuang kolom lama yang masih dibaca laporan. Legacy endpoint bisa sementara diterima di mode migrasi **terpisah dan diberi provenance lemah**, bukan mencampurnya sebagai verified. Hapus jalur lama hanya setelah Can dan dashboard compatibility tests lulus.

### DIAS-07 — `PATCH /api/submissions/{id}/outcome` [BARU]

- Bearer student session, cari submission yang dimiliki siswa di kelas yang benar.
- Body `outcome: success|fail`, `behavior: solid|danger|unresolved`, `retry_count` nonnegative integer.
- Catat outcome **final/agregat** untuk record ini, waktu update server, dan versi data. Rute ini tidak boleh menulis ke submission siswa lain hanya dengan menebak ID.
- PATCH ulang body sama idempotent; PATCH body berbeda setelah final perlu konflik 409 atau aturan versioning yang disepakati agar hasil tidak di-overwrite diam-diam.
- Jika diperlukan multi-attempt detail kelak, lebih tepat tambah record child attempts via endpoint REST tersendiri daripada memaksa PATCH tunggal menjadi event log; itu **scope baru**.
- Jangan menuntut game menunggu response PATCH sebelum menyelesaikan level; hasil dikirim dari queue Can.

### Tabel status HTTP bersama

| Status | Kapan | Perilaku Can |
|---|---|---|
| 200 | GET/PATCH berhasil, retry idempotent yang disepakati | Terima body dan tandai ack |
| 201 | Record baru dibuat | Simpan server ID, hapus queue job sukses |
| 400 / 422 | Body/decision invalid | Jangan retry tanpa perubahan payload, log code aman |
| 401 | Token siswa invalid/expired | Tahan queue, minta sesi valid/rejoin sesuai kebijakan |
| 403 | Record bukan milik siswa | Jangan retry atau tampilkan data orang lain |
| 404 | Join token/receipt/submission tidak ada | UI error jelas, audit apakah expired/stale |
| 409 | Key collision/decision conflict/outcome conflict | Hentikan silent retry, tampilkan diagnostik |
| 408 / 429 | Timeout/rate limit | Retry dengan backoff, hormati `Retry-After` jika ada |
| 413 | Gambar terlalu besar | Tolak dan minta perbaikan input, jangan terus retry |
| 5xx / jaringan | Server unavailable | Queue + retry idempotent, gameplay tetap lokal |

## 14. Endpoint dashboard/admin yang sudah ada

Milik Dias sepenuhnya, **bukan** bagian dari client game Can. Backend `dashboard.py` memuat auth, school, admin, class CRUD, submissions, image PNG, export. Lindungi melalui role `admin/superadmin` sesuai kode sekarang dan audit setiap query lintas sekolah. Jika laporan hendak menampilkan `modelVersion`, `provenance`, `outcome`, `redraw_count`, dan confidence yang berasal dari receipt, Dias menyesuaikan `reports.py`, `dashboard.py`, dan frontend/admin **tanpa** memaksa Can mengerjakan dashboard.

**Status kode existing:** export CSV/ZIP dibatasi superadmin pada source yang diperiksa; jangan mengasumsikan guru biasa sudah bisa ekspor. Ini bisa menjadi kebijakan akses tersendiri, bukan fitur yang diam-diam diubah.

## 15. Desain database dan integritas data

### Tabel existing yang terbukti

`schools`, `users`, `sessions` (ADMIN), `classes`, `students`, `submissions` dalam `backend/app/db.py`. Data stroke dan candidates disimpan JSON string; gambar PNG untuk galeri dapat dire-render dari stroke. Tetap pertahankan penyimpanan koordinat, tidak perlu upload berkas image.

### Data tambahan minimum [USULAN SKEMA, bukan tabel yang sudah ada]

| Entity/kolom | Isi minimum | Alasannya |
|---|---|---|
| `student_sessions` | token hash/id, student_id, class_id, issued/expires/revoked timestamp | Auth kelas terpisah dari admin |
| `prediction_receipts` | prediction_id, student/class owner, attempt_id, level_id, drawing_hash, top3_json, model_version, issued/expires, consumed marker | Pastikan confidence yang dicatat berasal dari server |
| `submissions` tambahan | submission_key UNIQUE per owner, attempt_id, prediction_id FK, provenance, redraw_count, schema_version | Dedup, link prediksi/keputusan, pisah legacy |
| `submission_outcomes` atau kolom di `submissions` | outcome, behavior, retry_count, updated_at, final marker | Hasil gameplay per submission |

Pilihan menambah **kolom vs tabel** diserahkan pada Dias berdasarkan migrasi schema existing dan kebutuhan query. Jangan mengaku nama tabel di atas wajib. Hindari penggandaan raw strokes pada prediksi dan submission kecuali audit menuntutnya. Pertahankan indeks per kelas/siswa dan buat indeks prediction/submission_key yang dibutuhkan; sesuaikan uniqueness dengan SQL constraint, transaction, concurrency tests.

**Migrasi aman:** backup DB asli dan model sebelum schema change; migration versioning; dry-run pada copy DB; rollback yang sudah diuji; cek foreign keys; jangan `DROP TABLE` demi meloloskan test; data lama tetap bisa di-export; test dengan data kelas existing, bukan hanya DB kosong.

**SQLite:** untuk pilot satu server dengan skala terbatas wajar dipertahankan bila benchmark memenuhi. Set busy timeout dan transaksi singkat, pertimbangkan WAL sesuai filesystem/backup, tetapi jangan otomatis klaim WAL menyelesaikan multiwriter karena SQLite tetap satu writer pada satu saat. DB persistent volume hanya pada backend Dias. Backup berkala teruji restore-nya, akses DB tidak publik.

## 16. Security, performance, deployment, dan acceptance Dias

### 16.1 Security minimum

1. HTTPS dan allowlist CORS origin **game Can dan admin Dias**. Source `main.py` saat audit memakai `allow_origins=["*"]` sekaligus `allow_credentials=True`; perbaiki sesuai model auth yang dipilih, bukan menambah wildcard untuk sementara produksi.
2. Validate class/student owner pada **setiap** submission dan outcome; ID numerik saja tidak mengizinkan write.
3. Token siswa dan admin terpisah; revoke/expiry; server tidak log token/PII. Join token dalam URL perlu perlakuan privasi dan pembatasan abuse.
4. Rate limit inferensi dan join, validasi max request body, finite coordinates, total points, model concurrency, error sanitization. Tidak ada eval/input file arbitrer.
5. Prediction receipt diproteksi dari replay lintas student/class; request idempotency per-owner.
6. Query admin selalu diperiksa school isolation. Periksa special-case image/export yang pernah memakai query token agar tidak bocor lewat referrer/log.
7. Pastikan CORS bukan auth; server-to-server request tanpa browser tetap perlu autentikasi untuk record privat.

### 16.2 Kinerja dan anti-lag

- Warmup model pada startup **sudah ada** di `main.py`/`inference.py`; satu request inference tidak boleh load model ulang.
- Ukur waktu `preprocess`, `model.predict`, serialisasi, DB receipt write, total HTTP, p50/p95/p99, concurrency, RAM/CPU; target disepakati dari benchmark perangkat/jaringan sekolah, **bukan angka karangan**.
- Input strokes kecil dibanding frame kamera, tetapi point count dan serialisasi tetap harus dibatasi. Jangan compress/protocol ganti sebelum profil menunjukkan bottleneck.
- Prediction receipt ditulis ringkas; DB write jangan menahan game selain waktu respons prediksi yang diperlukan.
- Dashboard query dan export besar dijalankan di luar jalur inference, dengan indeks dan pagination jika jumlah data membutuhkannya.
- Backend overload: `429/503` jelas dan `Retry-After`, bukan request yang menggantung tak terbatas.

### 16.3 Deployment Dias

**Yang ada:** `docker-compose.yml` memuat `backend`, `admin`, `web` dan `Caddyfile` menerima `/api/*`, `/predict`, `/health`, `/admin*`, lalu serving `/` dari game Dias. **Yang dikehendaki:** game siswa resmi di deployment Can. Dias merancang stack backend+admin+HTTPS proxy yang tetap hidup tanpa bergantung pada game Dias.

- Jangan asal menghapus service `web` karena saat ini service itu juga memegang port 80/443, mount Caddyfile dan certificate volumes. Pisahkan Caddy ke service `proxy` baru atau adopsi front proxy lain yang benar-benar teruji. **Perubahan ini harus mempertahankan routing `/api/*`, `/predict`, `/health`, `/admin` dan TLS.**
- `admin` mendapat public game URL Can yang sebenarnya, bukan `PUBLIC_URL` backend yang sebelumnya menunjuk game dalam compose.
- Wajib volume persisten SQLite, immutable model artifact/tag yang dapat di-rollback, config env non-secret untuk origin, secret di server env, health check.
- Backend API host boleh sama dengan dashboard berbeda path, atau domain berbeda; pilih berdasarkan deployment aktual Dias. Can cukup satu `API_BASE_URL` dan `PREDICTION_ENDPOINT` build-time yang menunjuk origin itu.
- Tidak perlu menyalakan dua server game siswa. Jangan buang source game historis sebelum kontrak terverifikasi dan disetujui untuk arsip.

### Checklist acceptance Dias

- [ ] Unit test validasi stroke: kosong, huge, NaN, Infinity, nested wrong types, max points.
- [ ] Model warmed up, response Top-3 sesuai vocabulary model aktual, confidence finite terurut.
- [ ] `predictionId` kelas tersimpan dan milik student, cross-student receipt ditolak.
- [ ] Browser tidak bisa mengubah Top-3/confidence pada submission verified.
- [ ] Join/rejoin tidak bisa mengambil alih nomor absen tanpa mekanisme identitas yang dipilih.
- [ ] Submission idempotency atomic, duplicate request menghasilkan satu row; conflicting key 409.
- [ ] `accept/correct/override` sesuai receipt; label tak legal ditolak.
- [ ] PATCH outcome hanya owner, ulang identik aman, conflict tidak silent overwrite.
- [ ] Migrasi menjaga semua row lama, report lama dan export tetap terbaca.
- [ ] CORS origin Can/Admin + preflight authorization benar.
- [ ] Dashboard role separation, school isolation, image PNG, export, dan logout lulus.
- [ ] Compose baru backend+admin+proxy berhasil HTTPS, reverse proxy tidak butuh game lama.
- [ ] Benchmark p50/p95/p99 dan concurrency terdokumentasi, storage backup-restore diuji.

---

# BAGIAN IV — INTEGRASI BERSAMA DAN HANDOFF

## 17. Sumber kontrak, kompatibilitas, versioning

**Satu sumber kebenaran:** FastAPI Dias menghasilkan OpenAPI dari Pydantic/routers, di-freeze sebagai artefak release (contoh path `[USULAN] HITL/contracts/openapi.json`). Can tidak menulis ulang master OpenAPI secara manual. Can boleh menyimpan snapshot spesifikasi/tag + generated TS types di repo sendiri untuk memastikan type-check tidak berubah sepihak.

```
Dias: backend models + routes ──> /openapi.json ──> versioned contract release
                                                      │
Can: consumer test <── contract snapshot/type generation ◄┘
```

**Rule kompatibilitas:** Additive field pada respons existing diperbolehkan apabila client toleran; jangan menghapus/mengubah tipe field yang dipakai tanpa bump versi dan migrasi bersama. `/predict` tetap path lama, tidak perlu versi path baru saat sekadar menambah metadata. Jika kelak breaking change, lakukan versioned route atau coordinated release yang terdokumentasi. `contractVersion` contoh `1.0` **versi target rancangan**, bukan versi release terpasang.

**Checklist lock kontrak yang harus ditandatangani kedua tim sebelum coding:**

1. Naming `/predict` camelCase context+response; `/api/submissions` snake_case, serta serialisasi `drawing.strokes`.
2. Mode kelas vs demo, kapan `predictionId` null atau wajib.
3. Makna idempotency key dan status retry; expiry receipt minimal mencukupi retry; kegagalan offline.
4. `override` final label berasal dari vocabulary apa dan apakah boleh sama dengan kandidat Top-3.
5. Model vocabulary sebenarnya vs daftar label setiap level; snapshot modelVersion.
6. Authentication dan prosedur join/rejoin siswa saat uji SMP, retensi data dan consent/sekolah.
7. Apakah outcome final tunggal cukup atau penelitian membutuhkan *semua* attempt dan redraw. Tidak boleh memperluas scope diam-diam.
8. Public API domain, admin domain, game domain, CORS, staging/production ownership dan kunci rollback.

## 18. Urutan implementasi, dependency, dan milestone

| Tahap | Can | Dias | Gate bersama |
|---|---|---|---|
| A. Snapshot baseline | Catat branch/SHA aktual, backup, test existing; inventaris adapter | Catat branch/SHA, model, DB backup, test endpoint existing | Path dan status source terkini disepakati, tidak bergantung README lama |
| B. Kontrak | Buat consumer fixtures dari bentuk JSON target | Buat Pydantic schemas/OpenAPI response + golden JSON | JSON contract test lulus *offline* di dua repo |
| C. Security dan prediction | Pertahankan provider, bawa receipt/metadata, implement student auth adapter | Student session, receipt, predict metadata, body validation | Test prediksi 3 label, cross-student, 422/timeout |
| D. Decision storage | Buat classroom flow, durable queue, create submission | Idempotent submission+receipt lookup+migrasi DB | Exact-once **effect** via idempotency, bukan klaim exactly-once network |
| E. Gameplay outcome | Pairing outcome ke submission + retry | Outcome PATCH + dashboard/report mapping jika perlu | Accept/Correct/Override + gameplay E2E |
| F. Deployment | Static frontend host dan env ke API | API+dashboard+proxy/HTTPS, tidak menerbitkan game siswa duplikat | CORS, TLS, rate limits, recoverability, pilot smoke test |
| G. Benchmark/release | Browser render FPS, network latency, error recovery | Model latency, concurrency, DB read/write, backup | p50/p95/failed requests dan video fresh; tidak klaim siap tanpa bukti |

**Dependencies:** Bisa kerja paralel untuk unit test masing-masing, tetapi Can baru bisa menjalankan live integration sesudah endpoint Dias tersedia di staging. Dias tidak menunggu Can untuk membuat backend/migrations. Satu `contracts/openapi` release adalah handshake, bukan merge repo. Jangan menunda pekerjaan Can non-HTTP yang independen hanya karena backend masih dikembangkan.

## 19. Matriks contract test dan E2E lintas deployment

| ID | Skenario | Ekspektasi bukti | Owner test |
|---|---|---|---|
| CT-01 | Drawing valid → predict | HTTP real 200, Top-3 valid, metadata receipt | Dias provider + Can consumer |
| CT-02 | Drawing invalid/NaN/empty/huge | 4xx typed, UI tidak membentuk skor palsu | Berdua |
| CT-03 | Predict timeout/network | UI recovery dan stroke tetap ada | Can |
| CT-04 | Unknown/changed model label | Mapping/fallback sesuai aturan level, bukan crash | Can dengan fixture Dias |
| CT-05 | Link kelas valid/invalid | Join UI dan 404 sesuai contract | Berdua |
| CT-06 | Student A mencoba memakai ID student B | Server menolak, tidak ada record B | Dias |
| CT-07 | Receipt student A dipakai student B | 403/404, tidak cross-account | Dias |
| CT-08 | Accept rank1 | 1 submission, Top-3 server canonical | Berdua |
| CT-09 | Correct rank2/rank3 | Final label/rank konsisten, tercatat | Berdua |
| CT-10 | Override | Source rank null, label sesuai vocabulary legal | Berdua |
| CT-11 | Submission retry 2x key sama | 1 row dan ID stabil | Dias + Can queue |
| CT-12 | Submission key sama payload beda | 409, tidak overwrite | Dias |
| CT-13 | Browser offline sesudah decision | Gameplay lanjut, outbox pending, sync saat kembali | Can |
| CT-14 | Outcome datang sebelum create ACK | Klien menunggu ID, hasil tak hilang | Can |
| CT-15 | PATCH outcome silang akun | Server menolak, row tidak berubah | Dias |
| CT-16 | Dashboard class view/filter/render PNG/export | Row yang sama, visual cocok stroke, role aman | Dias |
| CT-17 | Ganti model version | Metadata/receipt tetap tertaut model yang melakukan inferensi | Dias |
| CT-18 | CORS preflight dari game Can | Allowlist+Authorization works, origin tak sah ditolak | Berdua |
| CT-19 | Dashboard heavy load + inference | p50/p95, error rate, RAM/CPU tercatat tanpa klaim zero-lag | Berdua |
| CT-20 | Deployment rollback / DB restore | Service pulih, data lama tetap bisa dibaca, fitur baru tidak menipu status | Dias + Can |
| CT-21 | Demo tanpa kelas | Predict jalan sesuai policy, tidak membuat fake student submission | Berdua |
| CT-22 | Redraw sebelum keputusan, multiple objects | Tidak ada submission hantu; outcome dipasangkan ke attempt benar | Can + Dias DB |

Evidence minimum: per test catat commit SHA kedua repo, base URL staging (tanpa secret), schema version, timestamp UTC, status HTTP, sanitised request/response, jumlah row DB yang relevan, dan untuk game video E2E fresh normal pointer/keyboard. Tes mock/synthetic diberi label **MOCK**, bukan dianggap bukti jaringan antarhosting.

## 20. Hal yang tidak boleh dibangun, risiko, dan belum dikunci

### Jangan overbuild

- Tidak perlu API Gateway buatan sendiri di Can.
- Tidak perlu database client-side sebagai sumber kebenaran (IndexedDB hanya outbox sementara).
- Tidak perlu Redis/Kafka/WebSocket/SSE/realtime ML streaming.
- Tidak perlu dua game siswa atau dua backend prediksi.
- Tidak perlu migrasi Postgres tanpa hasil concurrency benchmark.
- Tidak perlu menyimpan screenshot PNG dari setiap stroke; JSON koordinat sudah tersedia untuk inferensi/galeri.
- Tidak perlu mengirim HTTP pada setiap gesture/physics frame.

### Risiko yang sengaja belum dianggap selesai

- **Keputusan REST adalah keputusan Owner**, bukan otomatis kesepakatan Dias soal endpoint detail.
- Backend source yang diamati saat audit `POST /predict` **belum menyimpan** prediksi, `POST /api/submissions` **belum memverifikasi** confidence dari server, dan student token **belum ada**.
- Can source yang dilihat **belum membuktikan** classroom session/submission HTTP client, receipt propagation, atau durable research outbox telah diterapkan.
- `POST /api/submissions` existing tidak otomatis mencatat hasil gameplay/redraw; kontrak target menambahkan outcome final, belum entire interaction history.
- Browser bisa kehilangan IndexedDB (private mode, quota, user delete), sehingga **bukan jaminan 100% delivery**. Untuk evaluasi penting, tampilkan status dan reconcile jumlah jawaban per kelas.
- UI demo tanpa kelas tidak menghasilkan data dashboard dan jangan disebut penelitian kelas.
- Retensi data anak, consent, akses guru, SLA/target p95, model labels, pilihan hosting/domain, teacher join security, dan versi schema final masih perlu ditentukan berdasarkan kebutuhan nyata.

## 21. Handoff siap kirim ke Ujang dan Dias

### Pesan pendek untuk Can / Ujang

> Ujang, eksekusi **Bagian II (7–11)** dari MASTER DESIGN API terlampir. Ini REST-only. Repo `lustresense/hitl-momo` branch `can` adalah owner game dan HTTP client **tanpa backend sendiri**. Audit source/commit aktual sebelum edit, pertahankan state machine, UI, gameplay, dan mode mock sebagai mode demo terlabel. Implement student join/client, prediksi receipt propagation, submission+outcome dengan durable retry dan consumer contract tests. Jangan menganggap endpoint Dias yang baru sudah tersedia. Jangan deploy sebagai integrated PASS sebelum HTTP nyata ke staging Dias, validasi lintas repo, video gameplay fresh, dan data muncul di dashboard. Laporkan blockers yang memang perlu kontrak Dias, bukan mengarang mock PASS.

### Pesan pendek untuk Dias

> Dias, eksekusi **Bagian III (12–16)** dari MASTER DESIGN API terlampir. Repo `MuhammadDias/HITL` menjadi owner **satu** FastAPI/model/SQLite/admin dashboard dan penerbit OpenAPI. Pertahankan endpoint existing, tambah session siswa, prediction receipt+model version, idempotency submission, outcome PATCH, validasi owner dan CORS, migrasi DB aman. Reorganisasi Compose supaya deploy backend+admin tidak bergantung pada game siswa di repo Dias; game resmi dideploy Can. Kirim tagged OpenAPI, golden JSON, staging URL dan hasil test yang benar, agar Can bisa mengetes client. Jangan klaim integrasi selesai berdasarkan tes server-only.

### Definition of Done bersama

**Bukan “semua file sudah dibuat”.** Selesai jika Can game dan Dias API pada deploy masing-masing benar-benar terhubung via HTTPS, tiga keputusan HITL dari Top-3 model nyata mengalir ke gameplay lokal, submission dan outcome masuk tepat satu kali secara efek DB, terlihat oleh dashboard guru sesuai hak akses, kelas lain tidak dapat membaca/menulis data yang bukan miliknya, error jaringan pulih tanpa mock palsu, dan tes/benchmark plus bukti disimpan dengan SHA dua repo.

## 22. Referensi kode yang diverifikasi

**Can:**

- `implementation/package.json`: <https://raw.githubusercontent.com/lustresense/hitl-momo/can/implementation/package.json>
- `implementation/next.config.mjs`: <https://raw.githubusercontent.com/lustresense/hitl-momo/can/implementation/next.config.mjs>
- `implementation/src/domain/types.ts`: <https://raw.githubusercontent.com/lustresense/hitl-momo/can/implementation/src/domain/types.ts>
- `implementation/src/domain/events.ts`: <https://raw.githubusercontent.com/lustresense/hitl-momo/can/implementation/src/domain/events.ts>
- `implementation/src/app/state-machine.ts`: <https://raw.githubusercontent.com/lustresense/hitl-momo/can/implementation/src/app/state-machine.ts>
- `implementation/src/app/hooks/useLevelSession.ts`: <https://raw.githubusercontent.com/lustresense/hitl-momo/can/implementation/src/app/hooks/useLevelSession.ts>
- `implementation/src/prediction/partner-http-provider.ts`: <https://raw.githubusercontent.com/lustresense/hitl-momo/can/implementation/src/prediction/partner-http-provider.ts>
- `implementation/src/prediction/validation.ts`: <https://raw.githubusercontent.com/lustresense/hitl-momo/can/implementation/src/prediction/validation.ts>
- `implementation/src/prediction/model-contract.ts`: <https://raw.githubusercontent.com/lustresense/hitl-momo/can/implementation/src/prediction/model-contract.ts>
- `implementation/src/config/env.ts`: <https://raw.githubusercontent.com/lustresense/hitl-momo/can/implementation/src/config/env.ts>
- `implementation/src/events/index.ts`: <https://raw.githubusercontent.com/lustresense/hitl-momo/can/implementation/src/events/index.ts>
- `implementation/src/events/http-batch-sink.ts`: <https://raw.githubusercontent.com/lustresense/hitl-momo/can/implementation/src/events/http-batch-sink.ts>

**Dias:**

- `backend/app/main.py`: <https://raw.githubusercontent.com/MuhammadDias/HITL/main/backend/app/main.py>
- `backend/app/inference.py`: <https://raw.githubusercontent.com/MuhammadDias/HITL/main/backend/app/inference.py>
- `backend/app/classroom.py`: <https://raw.githubusercontent.com/MuhammadDias/HITL/main/backend/app/classroom.py>
- `backend/app/db.py`: <https://raw.githubusercontent.com/MuhammadDias/HITL/main/backend/app/db.py>
- `backend/app/auth.py`: <https://raw.githubusercontent.com/MuhammadDias/HITL/main/backend/app/auth.py>
- `backend/app/dashboard.py`: <https://raw.githubusercontent.com/MuhammadDias/HITL/main/backend/app/dashboard.py>
- `docker-compose.yml`: <https://raw.githubusercontent.com/MuhammadDias/HITL/main/docker-compose.yml>
- `deploy/Caddyfile`: <https://raw.githubusercontent.com/MuhammadDias/HITL/main/deploy/Caddyfile>

**Catatan audit:** Branch `can` dan `main` dapat berubah setelah 9 November 2026. Dokumen ini sengaja tidak mengarang commit SHA yang tidak diambil dari remote pada sesi ini. File/paket yang disebut **[USULAN]** tidak dinyatakan sudah tersedia. Tidak ada tes live deployment atau akses database dilakukan untuk pembuatan desain ini.
