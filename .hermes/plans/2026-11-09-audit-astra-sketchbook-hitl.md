# Laporan Audit Teknis Mendalam: `sketchbook-universe` (branch `can`) & `MuhammadDias/HITL`

> **Auditor:** Worker `cx/gpt-6-astra` & Ujang (Orchestrator)  
> **Target Analisis:**  
> - Client: `/home/user_06/projects/sketchbook-universe` (WSL branch `can`, commit `7613bd34bd5b273a4a20ed41b38f8f1c5f456608`)  
> - Partner: `https://github.com/MuhammadDias/HITL` (branch `main`, commit `81bab5eba9364d1daede82a5904c1a6e31f3553a`)  
> **Status Repositori:** READ-ONLY (100% Bersih, Tidak Ada Perubahan di Repo)  
> **Tanggal Audit:** 2026-11-09  

---

## 1. Masalah Visual "Double Boxing" (Balok Kotak Kaku)

### 1.1 Lokasi Kode Persis
Investigasi kode menemukan bahwa efek "balok kaku" terjadi akibat penumpukan dua lapisan kotak (*double boxing*) dan pemaksaan dimensi tetap:

1. **Lapisan 1 (KAPLAY Canvas): `implementation/src/game/runtime/creation-renderer.ts` (baris 38–45)**
   ```typescript
   const art = k.add([
     k.rect(item.w, item.h), // <-- Balok kaku
     k.pos(item.x, item.y),
     k.color(rgb[0], rgb[1], rgb[2]), // Warna padat (solid: coklat, danger: oranye)
     k.outline(2, k.rgb(26, 26, 26)),
     "creation",
   ]);
   ```
2. **Lapisan 2 (SVG Texture): `implementation/src/game/sketch-renderer.ts` (baris 144–148)**
   ```xml
   <rect x="1" y="1" width="${safeW - 2}" height="${safeH - 2}" rx="3" ry="3" 
         fill="${bgFill}" stroke="${borderColor}" stroke-width="1.8" filter="url(#paper-shadow)" />
   <line x1="4" y1="${safeH - 3}" x2="${safeW - 4}" y2="${safeH - 3}" ... />
   ```
   *Temuan Kritis:* Menghapus salah satu lapisan saja tidak cukup. Jika hanya menghapus `k.rect`, SVG masih merender kertas karton persegi. Keduanya harus dibersihkan.
3. **Pemaksaan Dimensi Balok: `implementation/src/game/stage-geometry.ts` (baris 76) & `creations.ts` (baris 46–51)**
   - Ukuran objek di-hardcode ke `g.object = { w: 80 * scale, h: 12 * scale }`.
   - Di `sketch-renderer.ts:88–101`, penskalaan stroke menggunakan *uniform contain*. Karena wadahnya adalah balok pipih ($80 \times 12$), gambar siswa yang berbentuk kotak atau tinggi dipaksa mengecil drastis di tengah balok tipis tersebut.
4. **Collider Fisik Terlalu Luas: `creation-renderer.ts` (baris 79–81)**
   - Collider aktif menggunakan seluruh dimensi balok `k.area(rectArea(k, item.w, item.h))`, bukan mengikuti batas nyata tinta gambar siswa.
5. **Floating Pill Sudah Ada Tapi Label Salah: `creation-renderer.ts` (baris 46–61)**
   - Badge pill di atas objek sudah ada, tetapi teksnya mengambil `item.label` (label final manusia setelah keputusan), bukan membedakan antara tebakan awal AI (`aiGuessLabel`) dan keputusan akhir siswa (`finalLabel`).

### 1.2 Rencana Solusi Teknis Perbaikan Visual
1. **Pure Transparent Cutout:**
   - Di `creation-renderer.ts`: Hapus `k.rect(item.w, item.h)`, `k.color(...)`, dan `k.outline(...)`. Jadikan entitas root KAPLAY murni node posisi transparan: `k.pos(item.x, item.y)`.
   - Di `sketch-renderer.ts`: Hapus elemen `<rect fill="${bgFill}">` dan garis tekstur. Hasil render SVG adalah goresan tinta transparan murni dengan efek filter drop-shadow mengikuti siluet stroke (stiker die-cut neo-brutalis).
2. **Dynamic Bounding Box Sizing (`computeCreationGeometry`):**
   - Buat fungsi murni untuk menghitung bounding box alami dari kumpulan koordinat stroke siswa:
     $$w_{\text{raw}} = \max(x) - \min(x), \quad h_{\text{raw}} = \max(y) - \min(y)$$
   - Penskalaan proporsional seragam (misal rentang $40\,\text{px} \le w, h \le 180\,\text{px}$).
   - Simpan `visualBounds` dan `colliderBounds` di `WorldCreation` agar collider fisik mengikuti bentuk asli gambar, bukan balok $80 \times 12$.
3. **Refactor Floating Pill Badge:**
   - Posisikan chip melayang tepat di atas titik puncak visual gambar siswa.
   - Format tampilan: `[Icon Affordance] [Tebakan AI: "Papan" (78%)]` untuk memperjelas bahwa gambar adalah hasil karya siswa, dan AI hanya memberikan atribusi prediksi.

---

## 2. Audit Integrasi REST: Kompatibel Struktural, Gagal Semantik

### 2.1 Analisis Kompatibilitas Wire Protocol
* **Client (`partner-http-provider.ts:80–170`):**
  Mengirim `POST /predict` dengan body `{"drawing": DrawingInput}`. Timeout default 8 detik, validasi Top-3 dengan confidence $[0, 1]$.
* **Partner Backend (`MuhammadDias/HITL`):**
  - `backend/app/main.py:31–43`: Menerima `DrawingPayload(drawing: dict)` dan mengembalikan `{"candidates": candidates}`.
  - Secara struktur data HTTP, client dan backend **sudah 100% cocok**.

### 2.2 Temuan Fatal: Taxonomy Mismatch (Model Tidak Kenal Kosakata Game)
* Di backend partner `inference.py:140–158`, label diambil dari root `config.py:8–13`.
* Daftar 20 kelas model MobileNetV2 partner saat ini adalah:
  `apple, banana, bicycle, bird, book, car, cat, cloud, dog, fish, flower, house, moon, star, sun, tree, airplane, sailboat, chair, mountain`.
* **Kenyataan:** Model **sama sekali tidak memiliki kelas `papan`, `tangga`, `balok`, `tali`, atau `duri`**.
* Jika frontend langsung disambungkan ke endpoint partner saat ini, model hanya akan menebak "apple" atau "banana", yang kemudian di-fallback oleh game menjadi "objek-netral" yang tidak bisa dimainkan.

### 2.3 Solusi Integrasi
1. **Solusi Jangka Pendek (VLM Zero-Shot via 9Router):** Pasang backend classifier alternatif berbasis Gemini 3.8 Flash di FastAPI yang langsung memetakan gambar siswa ke kosakata game Indonesia (`papan`, `tangga`, `tali`, `duri`).
2. **Solusi Jangka Menengah (Cross-Taxonomy Affordance Bridge):** Petakan 20 kelas QuickDraw model Dias ke affordance game (misal: `chair/book` $\to$ `papan`, `bicycle/airplane` $\to$ `tangga`, `sun/star` $\to$ `duri`).

---

## 3. Audit Telemetry & Event System: Ditemukan Bug Kehilangan Data

### 3.1 Bug pada `http-batch-sink.ts` (Client)
Pemeriksaan kode mendalam pada sistem event client menemukan celah kehilangan log telemetri:
1. **False Delivery via `sendBeacon` (baris 319–347):**
   Ketika tab ditutup / navigasi berpindah, `navigator.sendBeacon()` mengembalikan `true`. Kode menganggap data sudah terkirim ke server dan langsung menghapus antrean di `localStorage`. Padahal nilai `true` hanya menandakan browser menerima antrean, bukan server sudah menerima (ACK). Jika jaringan putus, log hilang permanen.
2. **Unconfirmed Keepalive Dihapus (baris 312, 336, 347):**
   Event keepalive yang belum terkonfirmasi disimpan pada variabel lokal. Eksekusi `dispose()` berikutnya menghapus salinan tersebut sebelum sempat di-reconcile.
3. **Duplicate Event ID lolos (baris 367–368):**
   Koleksi `seen` tidak diperbarui setelah insert, memungkinkan duplikasi event masuk ke dalam storage.

### 3.2 Status Backend Partner Terkait Event
* Di repo partner (`MuhammadDias/HITL`), sudah ada endpoint `POST /api/submissions` (`classroom.py:78–113`).
* Namun endpoint ini ditujukan untuk **pengumpulan tugas siswa** (memerlukan `join_token` dan `student_id`), **bukan telemetry batch sink** untuk log gameplay mikro.
* *Rekomendasi:* Buat endpoint terpisah `POST /api/events/batch` dengan skema transaksi: server menyimpan ke SQLite dan mengembalikan daftar ID event yang berhasil di-ACK.

---

## 4. Desain Arsitektur Hybrid (REST + Event-Driven SSE)

### 4.1 Mengapa Harus Hybrid?
1. **REST (`POST /predict`):** Idempoten, stateless, dan deterministik. Sangat tepat untuk siklus inferensi cepat ($<100\,\text{ms}$) begitu siswa selesai menggambar.
2. **Event-Driven SSE (`GET /api/stream/momo`):**
   * Siswa tidak boleh menunggu dialog reflektif Momo selesai dipikirkan sebelum mulai bermain.
   * Saat siswa memilih `Override` di Level 3 (menghindari duri), event terkirim ke server.
   * Server memicu LLM/VLM secara asinkron dan me-stream teks dialog ke frontend via SSE (`text/event-stream`). Karakter Thinman tetap dapat berlari dan melompat sementara balon dialog Momo mengetik teks refleksi secara dinamis.

### 4.2 Spesifikasi Kontrak SSE Dialog Momo
```http
POST /api/reflections
Request: { "sessionId", "attemptId", "triggerEvent": "DECISION_OVERRIDE", "levelId": "level-3" }
Response: 202 Accepted { "reflectionId": "ref-9812", "streamUrl": "/api/reflections/ref-9812/events" }

GET /api/reflections/ref-9812/events
Accept: text/event-stream
Response:
event: reflection.delta
data: {"text": "Wah, kamu memilih Override "}

event: reflection.delta
data: {"text": "karena melihat duri tajam di bawah ya? Analisis yang hebat!"}

event: reflection.done
data: {"reflectionId": "ref-9812"}
```

---

## 5. Rencana Kerja & Urutan Prioritas Implementasi

| Prioritas | Komponen | Tindakan Konkret |
| :--- | :--- | :--- |
| **P0** | **Vocabulary & Bridge** | Pasang VLM zero-shot handler atau Semantic Affordance Bridge di backend partner agar tebakan menghasilkan kata `papan`, `tangga`, `tali`, `duri`. |
| **P1** | **Visual Re-engineering** | Hapus `k.rect` di `creation-renderer.ts` dan `<rect fill>` di `sketch-renderer.ts`. Hitung bounding box dinamis dari koordinat stroke siswa. |
| **P2** | **Telemetry Ingestion** | Perbaiki bug `sendBeacon` di client dan buat endpoint `POST /api/events/batch` di backend partner. |
| **P3** | **Momo SSE Stream** | Implementasikan endpoint Server-Sent Events untuk streaming dialog cerdas Momo tanpa memblokir game loop. |

---
*Laporan ini diverifikasi dan disimpan di `/home/agentops/.hermes/cache/audit_astra_revision.md`.*
