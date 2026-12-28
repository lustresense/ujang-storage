# Architectural Plan: Hybrid REST & Event-Driven Human-in-the-Loop AI Literacy Game

> **Document:** `revision-monorepo.md` / `2026-11-07-hybrid-architecture-rest-event-bridge.md`  
> **Status:** APPROVED PROPOSAL / LIVING PLAN  
> **Target Projects:** `sketchbook-universe` (Client Web Game, Next.js/KAPLAY) & `HITL` (AI Inference Service, FastAPI/PyTorch/VLM)  
> **Author:** Ujang (PM / Orchestrator) & Farchan Deano Muhammad (PO)  
> **Date:** 2026-11-07  

---

## 1. Executive Summary & Architectural Paradigm

### 1.1 The Core Problem Statement
Dalam observasi dan pengujian gameplay terkini, ditemukan dua tantangan utama:
1. **Visual Defect (Double Boxing):** Entitas hasil gambar siswa di dunia permainan KAPLAY saat ini terbungkus dalam balok persegi panjang pejal coklat/oranye (`k.rect`) berdimensi kaku ($80 \times 20\,\text{px}$). Gambar siswa tampak seperti stiker kecil yang dipaksa masuk ke dalam kotak kayu, bukan hasil gambar siswa yang langsung hidup menjadi objek dunia game dengan label tebakan AI melayang di atasnya.
2. **Integration Architecture (REST vs. Event-Driven vs. Monorepo):** Penggabungan repositori secara fisik (*monorepo brute-force*) antara client web (Next.js/Bun/Vite/WASM) dan model backend (Python/TensorFlow/PyTorch) menimbulkan konflik dependency dan build environment. Di sisi lain, mengandalkan **hanya REST** atau **hanya Event-Based** memiliki trade-off:
   - *Hanya REST:* Baik untuk inferensi deterministik, tetapi kaku untuk telemetri berkelanjutan, model warmup progresif, streaming dialog pedagogis Momo, atau pemantauan kelas secara real-time.
   - *Hanya Event/WebSocket:* Menimbulkan overhead stateful connection yang tidak perlu untuk klasifikasi sketsa satu kali klik.

### 1.2 The Hybrid Paradigm: "REST for Decision, Event for Evolution"
Pendekatan arsitektur optimal adalah **Hybrid Integration (REST + Event-Driven)**:
* **REST Synchronous Ladder (Command/Query):** Digunakan untuk interaksi diskrit yang membutuhkan kepastian respons instan ($<100\,\text{ms}$): `POST /predict`, `GET /health`, dan `GET /taxonomy`.
* **Event-Driven Asynchronous Ladder (Telemetry & Live Stream):** Digunakan untuk aliran data berkelanjutan dan background processing tanpa memblokir game loop:
  1. *Outbound Telemetry:* Client mengirimkan batch event (pilihan HITL, retry, redraw, hazard encounter) via asynchronous event-sink.
  2. *Inbound Pedagogical Streaming (LLM/VLM Reasoning):* Momo menghasilkan respons verbal cerdas dan umpan balik reflektif berbasis multimodal LLM melalui Server-Sent Events (SSE) atau WebSocket tanpa menahan jalannya platformer.
  3. *Classroom Multi-Client Monitoring:* Dashboard guru menerima state event siswa secara real-time.

---

## 2. Current Codebase Audit: Finding the Bottlenecks

### 2.1 The "Kotak Kaku" Root Cause in `sketchbook-universe` (branch `can`)
Audit pada berkas perenderan KAPLAY mengungkap penyebab visual balok kaku:

1. **`implementation/src/game/runtime/creation-renderer.ts` (Lines 35–42):**
   ```typescript
   // MASALAH: KAPLAY membuat balok pejal dengan outline tebal
   const art = k.add([
     k.rect(item.w, item.h), // Membuat balok kaku berukuran 80x20
     k.pos(item.x, item.y),
     k.color(rgb[0], rgb[1], rgb[2]), // Warna solid coklat/oranye
     k.outline(2, k.rgb(26, 26, 26)),
     "creation",
     { creationId: item.id, label: item.label, creationBehavior: item.behavior },
   ]);
   ```
2. **`implementation/src/game/sketch-renderer.ts` (Lines 122–126):**
   ```xml
   <!-- MASALAH: Di dalam SVG sprite terdapat kotak latar belakang karton -->
   <rect x="1" y="1" width="${safeW - 2}" height="${safeH - 2}" rx="3" ry="3" 
         fill="${bgFill}" stroke="${borderColor}" stroke-width="1.8" filter="url(#paper-shadow)" />
   ```
3. **`implementation/src/game/runtime/creations.ts`:**
   Dimensi objek ($w, h$) diwariskan dari `geometry.object` statis level (biasanya $80 \times 20\,\text{px}$), sehingga rasio gambar bebas siswa (misal tangga vertikal atau tali melengkung) dipaksa mengkerut ke dalam dimensi platform horisontal.

### 2.2 Wire Protocol Alignment with Partner Backend (`MuhammadDias/HITL`)
Pemeriksaan kode membuktikan bahwa protokol jaringan antara client dan backend **sebenarnya sudah cocok (100% wire-compatible)**:
* **Frontend (`partner-http-provider.ts`):** Mengirim `{ "drawing": DrawingInput }` dan memvalidasi `{ "candidates": [{ "label", "confidence" }, ...] }`.
* **Backend (`backend/app/main.py` di repo Dias):**
  ```python
  class DrawingPayload(BaseModel):
      drawing: dict

  @app.post("/predict")
  def predict(payload: DrawingPayload):
      candidates = predict_from_drawing(payload.drawing)
      return {"candidates": candidates}
  ```
Kedua sistem siap disambungkan tanpa perlu refactor struktur payload wire level rendah.

---

## 3. Hybrid Architecture Specification (REST + Event-Driven)

```
+-----------------------------------------------------------------------------------+
|                        CLIENT: Sketchbook Universe (Next.js)                      |
|                                                                                   |
|   +-----------------------+   Touchless Mid-Air    +--------------------------+   |
|   |   MediaPipe Hands     | ---------------------> |    Drawing Canvas        |   |
|   |  (One Euro Filter)    |    Pinch Gesture       |  (Raw Vector Strokes)    |   |
|   +-----------------------+                        +--------------------------+   |
|                                                                 |                 |
|               +-------------------------------------------------+                 |
|               |                                                 |                 |
|   [1] SYNCHRONOUS PREDICT (REST)             [2] ASYNC TELEMETRY & VLM (EVENT)    |
+---------------+-------------------------------------------------+-----------------+
                | POST /predict (JSON Strokes)                    | POST /events (Batch Sink)
                |                                                 | GET /stream/momo (SSE)
                v                                                 v
+-----------------------------------------------------------------------------------+
|                           AI BACKEND: HITL Service (FastAPI)                      |
|                                                                                   |
|   +-------------------------+                       +-------------------------+   |
|   |   FastAPI REST Engine   |                       |   Event & Telemetry Hub |   |
|   +-------------------------+                       +-------------------------+   |
|                |                                                 |                |
|       +--------+--------+                               +--------+--------+       |
|       |                 |                               |                 |       |
|       v                 v                               v                 v       |
|  [MobileNetV2]    [VLM Engine]                     [SQLite Logs]    [Momo Stream] |
|  Local PyTorch    Gemini Flash                     HITL Analytics   Reflective    |
|  (20ms, Top-3)    (Zero-Shot ID)                   Data Store       Pedagogical   |
|                                                                     Dialogues     |
+-----------------------------------------------------------------------------------+
```

### 3.1 REST Communication Ladder (Fast, Deterministic, Stateless)
Digunakan saat alur eksekusi membutuhkan umpan balik segera:

1. **`POST /predict`:**
   * *Tujuan:* Menghasilkan tebakan Top-3 begitu siswa menyelesaikan goresan dan menekan tombol evaluasi.
   * *Latency Budget:* $<100\,\text{ms}$ (MobileNetV2) atau $<600\,\text{ms}$ (VLM).
   * *Header:* `Content-Type: application/json`, `X-Contract-Version: 1.0.0`.
   * *Request:*
     ```json
     {
       "drawing": {
         "strokes": [[{"x": 0.1, "y": 0.2}, {"x": 0.3, "y": 0.5}]],
         "aspectRatio": 1.4,
         "hasInk": true
       },
       "levelId": "level-3-lorong-duri",
       "attemptId": "att-20261107-001"
     }
     ```
   * *Response:*
     ```json
     {
       "candidates": [
         { "label": "papan", "confidence": 0.74, "affordance": "solid" },
         { "label": "tali", "confidence": 0.18, "affordance": "dynamic" },
         { "label": "duri", "confidence": 0.08, "affordance": "danger" }
       ],
       "provenance": {
         "model": "mobilenetv2-hitl-v1",
         "latencyMs": 28
       }
     }
     ```
2. **`GET /health`:**
   * *Tujuan:* Verifikasi model neural telah di-warmup di GPU/CPU host.
3. **`GET /taxonomy/bridge`:**
   * *Tujuan:* Mendistribusikan kamus pemetaan terkini antara label model dan affordance mekanik level.

### 3.2 Event-Driven Communication Ladder (Decoupled, Streaming, Telemetry)
Digunakan untuk komunikasi asinkron yang tidak boleh memperlambat rendering game loop:

1. **Outbound Event Sink (`POST /api/events/batch` atau WebSocket Client -> Server):**
   * *Tujuan:* Menyimpan setiap kejadian mikro tanpa menghentikan thread permainan:
     * `DRAWING_STROKE_APPEND`
     * `PREDICTION_REVEALED`
     * `DECISION_COMMITTED` (Payload: `{ decisionType: "OVERRIDE", chosenLabel: "papan", rejectedRank1: "tali" }`)
     * `HAZARD_COLLISION`
     * `STAGE_CLEARED`
   * *Implementasi Client:* Menggunakan ring-buffer sink (`implementation/src/events/http-batch-sink.ts`) yang mengirim data setiap 5 detik atau saat perpindahan stage.
2. **Inbound Pedagogical Dialog Stream (`GET /stream/momo/dialogue` via Server-Sent Events):**
   * *Tujuan:* Menghadirkan agen pedagogis Momo yang benar-benar cerdas dan reflektif menggunakan VLM/LLM multimodal.
   * *Alur Kerja:*
     1. Siswa memilih `Override` pada Level 3 karena menghindari duri.
     2. Event `DECISION_COMMITTED` terkirim ke backend.
     3. Backend memicu prompt evaluasi ke LLM (Gemini 3.8 Flash via 9Router):
        > *"Siswa NRP 5323600012 baru saja menolak tebakan rank-1 AI (tali) dan memilih Override (papan kayu) pada rintangan jurang duri. Buat 1 kalimat pujian reflektif khas karakter Momo (layang-layang sahabat belajar) yang mengapresiasi evaluasi kritisnya!"*
     4. Backend me-stream teks respons ke frontend via SSE.
     5. Balon dialog Momo (`MomoBubble.tsx`) menampilkan ketikan teks bertahap (*typewriter effect*) tanpa menghentikan karakter Thinman yang sedang berjalan.
3. **Classroom Observation Bus (Teacher Dashboard):**
   * WebSocket room yang memancarkan persentase siswa yang terkena automation bias vs. yang berhasil melakukan override secara langsung ke layar pengajar.

---

## 4. UI/UX & Engine Re-engineering: Membebaskan Gambar dari "Kotak Kaku"

Untuk mewujudkan keinginan Owner: *"hasil gambar user langsung jadi barangnya, tebakan AI cuma melabeli"*, dilakukan tiga perubahan arsitektural pada visual engine:

### 4.1 Menghilangkan Double Boxing di `creation-renderer.ts`
* **Sebelumnya:**
  Membuat `k.rect(item.w, item.h)` berwarna solid coklat/oranye yang menutupi area permainan.
* **Sesudahnya (Pure Transparent Cutout):**
  1. Hapus komponen `k.rect` dan `k.color` dari root entity.
  2. Entity utama di KAPLAY dibuat sebagai node posisi transparan (`k.pos(item.x, item.y)`).
  3. Masukkan SVG sprite siswa sebagai visual utama tanpa latar belakang kotak.
  4. Tambahkan filter drop-shadow halus (efek stiker kertas die-cut neo-brutalis) langsung pada outline garis goresan siswa.

### 4.2 Dynamic Bounding Box Sizing Berdasarkan Goresan Asli
* **Sebelumnya:**
  Dimensi objek selalu dipaksa ke $80 \times 20\,\text{px}$. Gambar tangga atau tiang vertikal menjadi terdistorsi dan gepeng.
* **Sesudahnya:**
  Saat siswa menekan tombol selesai menggambar, sistem menghitung *Extents / Bounding Box* nyata dari kumpulan stroke siswa:
  $$W_{\text{stroke}} = \max(x) - \min(x), \quad H_{\text{stroke}} = \max(y) - \min(y)$$
  Dimensi collider fisik KAPLAY menyesuaikan bounding box alami gambar siswa (dengan batas minimum $40\,\text{px}$ dan maksimum $240\,\text{px}$), sehingga bentuk fisik di game mencerminkan proporsi asli gambar siswa.

### 4.3 Redesign Floating Label Badge
Badge tebakan AI diposisikan melayang (*floating pill badge*) secara anggun di atas gambar siswa:
* Menampilkan teks label tebakan terpilih (misal: `PAPAN` atau `TANGGA`).
* Indikator affordance: Icon kecil Solid/Walkable (hijau/krem), Hazard (merah dengan tanda seru `!`), atau Dynamic (biru).
* Persentase konfidensi model (misal: `78% match`).
* Siswa melihat dengan sangat jelas: **"Ini gambar gue sendiri, dan AI memberikan atribusi sifat fisik pada gambar gue!"**

---

## 5. Strategi "Pake LLM" (Multimodal VLM Zero-Shot Classifier)

### 5.1 Mengapa Opsi VLM Sangat Efektif?
Model CNN konvensional (seperti MobileNetV2 lokal) membutuhkan ribuan dataset gambar baru setiap kali kita menambah kosakata level bahasa Indonesia (`papan`, `tangga`, `balok`, `duri`).

Dengan mengintegrasikan multimodal VLM (Gemini 3.8 Flash atau GPT-4o-mini via 9Router):
1. **Zero-Shot Comprehension:** VLM dapat langsung memahami gambar coretan kasar anak SMP dan mengasosiasikannya ke dalam kosakata Indonesia serta fungsi mekanik game.
2. **Rich Semantic Affordance Extraction:**
   Prompt VLM dapat meminta output JSON terstruktur:
   ```json
   {
     "candidates": [
       { "label": "papan", "confidence": 0.82, "affordance": "solid", "rationale": "Goresan garis horizontal tebal menyerupai balok penyeberangan." },
       { "label": "jembatan", "confidence": 0.12, "affordance": "solid", "rationale": "Bentuk memanjang menghubungkan dua sisi." },
       { "label": "tali", "confidence": 0.06, "affordance": "dynamic", "rationale": "Garis agak melengkung seperti kawat lentur." }
     ]
   }
   ```
3. **Pluggable Multi-Backend Pattern:**
   Backend FastAPI dapat dikonfigurasi melalui environment variable `CLASSIFIER_BACKEND`:
   * `CLASSIFIER_BACKEND=local`: Memakai MobileNetV2 lokal milik Dias (ultra-cepat, offline, latensi $<25\,\text{ms}$).
   * `CLASSIFIER_BACKEND=vlm`: Memakai Gemini 3.8 Flash via API (luwes, kaya konteks bahasa Indonesia, nol taxonomy mismatch).
   * `CLASSIFIER_BACKEND=hybrid`: MobileNetV2 jalan duluan; jika entropi tinggi / tebakan ambigu, fallback ke VLM.

---

## 6. Actionable Implementation Breakdown (Bite-Sized Tasks)

### Phase 1: Visual Cutout Engine & Floating Badge (Client-Side)
- **Task 1.1:** Hapus `k.rect` dan background fill padat di `implementation/src/game/runtime/creation-renderer.ts`.
- **Task 1.2:** Ubah `generateSketchSvg` di `implementation/src/game/sketch-renderer.ts` agar menghasilkan background transparan murni (`fill="none"`) dengan stroke hitam bertekstur stiker.
- **Task 1.3:** Sesuaikan penempatan floating label pill chip agar dinamis mengikuti tinggi puncak stroke tertinggi siswa.
- **Task 1.4:** Jalankan suite pengujian Vitest dan Playwright untuk memastikan tidak ada regresi koordinat platforming.

### Phase 2: REST & Event Hybrid Hub (Backend-Side)
- **Task 2.1:** Tambahkan endpoint SSE `GET /api/stream/momo` di backend FastAPI untuk streaming dialog reflektif pedagogis.
- **Task 2.2:** Tambahkan modul `vlm_classifier.py` di backend yang membungkus pemanggilan multimodal API dengan schema output valid.
- **Task 2.3:** Tambahkan switch konfigurasi `CLASSIFIER_BACKEND=mobilenet|vlm|hybrid` di `config.py`.
- **Task 2.4:** Tulis unit test pytest untuk memvalidasi skema payload `POST /predict` dan streaming SSE.

### Phase 3: Client Integration & Telemetry Tap
- **Task 3.1:** Hubungkan `DrawingFlowScreen.tsx` dengan endpoint partner via variabel lingkungan `NEXT_PUBLIC_PREDICTION_ENDPOINT`.
- **Task 3.2:** Integrasikan `MomoChat.tsx` untuk mendengarkan stream SSE saat siswa melakukan aksi `OVERRIDE`.
- **Task 3.3:** Verifikasi end-to-end journey menggunakan Playwright headless browser.

---

## 7. Verification & Quality Gates

| Gate | Target Metrik | Metode Verifikasi |
| :--- | :--- | :--- |
| **Visual Invariant** | Nol kotak pejal coklat; gambar tampil sebagai cutout transparan | Visual inspect via Playwright snapshot |
| **REST Latency** | $<100\,\text{ms}$ (Local) / $<750\,\text{ms}$ (VLM) | cURL benchmark / telemetry logs |
| **Event Non-Blocking** | 60 FPS stabil di browser saat telemetri terkirim | Chrome DevTools Performance Profiler |
| **Type Safety** | Nol error TypeScript pada compiler client | `npm run typecheck` (TS 5.x) |
| **Regression Safety** | 558/558 Vitest pass & 19/19 E2E Playwright pass | Automated CI pipeline run |

---
*Dokumen ini disimpan permanen sebagai panduan implementasi resmi di `.hermes/plans/revision-monorepo.md` tanpa memodifikasi repositori kode secara langsung.*
