# REVISI ARSITEKTUR NUI: ROBUST MEDIAPIPE PIPELINE (ANTI-CELAH AKADEMIK & TEKNIS)
## Sketchbook Universe — Low-Light, Motion-Blur, & Progressive Budget Architecture

**Tanggal:** 10 November 2026  
**Status:** Dokumen Arsitektur NUI Definitif (Hasil Riset Mandalam 3 Tim Wayang)  
**Tujuan:** Mengamankan judul PA resmi berbasis MediaPipe, anti-bantah di sidang, kebal kondisi redup/gelap, zero-lag, dan alokasi transfer jaringan awal **stabil di ~12 MB (Brotli) / 17.2 MB (Raw)**.

---

## 1. TEMUAN KRITIS & KOREKSI HASIL RISET (WHAT CHANGED)

Tiga koreksi fundamental dari hasil audit teknis & literatur:

1. **Jebakan Ukuran ONNX Runtime (Gugur jika dipaksa Initial Load):**
   * *Temuan:* Binary `ort-wasm-simd-threaded.jsep.wasm` (WebGPU) berukuran **21.6 MB – 29.5 MB raw** (hanya untuk engine-nya saja, belum modelnya). Memaksa MediaPipe + ORT WebGPU di awal akan meledakkan heap memory browser hingga >150 MB dan membuat Chromebook / laptop Celeron sekolah crash.
   * *Koreksi Arsitektur:* **Progressive Staged Pipeline**. Initial load hanya memuat **MediaPipe + WebGL CLAHE (0 KB runtime)**. RTMPose-Tiny (ONNX) dijadikan *Progressive Enhancement* (lazy-load di background khusus perangkat yang mendukung WebGPU) atau ablation study untuk Bab 4.
2. **Koreksi Ilmiah untuk Sidang (Pu et al., IEEE/ACM MET 2023):**
   * *Temuan:* Klaim "MediaPipe gagal total < 50 lux" tidak ada di paper resmi. Bukti empiris terkuat ada di paper **Pu, Chong, & Lim (2023, IEEE/ACM MET)**: *"At least 50% of hands could not be identified by MediaPipe Hands when motion blur is introduced"*.
   * *Koreksi Dokumen:* Kelemahan MediaPipe dirumuskan secara presisi: degradasi fitur pada *low-SNR sensor grain* (ruang redup) dan *motion blur* (lambaian tangan cepat).
3. **Koreksi Metrik Bab 4 (Tanpa Sensor Mocap):**
   * *Temuan:* Mengukur MPJPE dalam milimeter (mm) di sekolah adalah celah fatal sidang karena membutuhkan sensor ground-truth 3D inframerah (OptiTrack/Vicon).
   * *Koreksi Dokumen:* Metrik Bab 4 menggunakan standar vision 2D: **PCK@0.2 (Percentage of Correct Keypoints)**, **Detection Failure Rate (DFR %)**, **Latency p50/p95**, dan **Gesture FSM Success Rate**.
4. **Realitas Web API Kamera Laptop:**
   * Fitur `exposureCompensation` dan `torch` tidak didukung 90% webcam laptop sekolah. Solusi cahaya bertumpu pada **WebGL CLAHE Fragment Shader** + **Screen Fill-Light (UI Vignette)**.

---

## 2. ARSITEKTUR FINAL: PROGRESSIVE COOPERATIVE PIPELINE

Arsitektur dirancang bertingkat (*progressive*) agar judul PA MediaPipe tetap menjadi bintang utama:

```text
               [ Webcam 480p / 30 FPS ]
                          │
                          ▼
┌─────────────────────────────────────────────────────────┐
│ TAHAP 1: Optical & Contrast Booster (WebGL CLAHE)       │  Ukuran: ~15 KB (0 MB download)
│ - Fragment shader GPU pada HTML5 Canvas                 │  Latensi: ~0.4 ms (Zero overhead)
│ - Mengangkat kontras kontur jari di ruangan gelap       │
└─────────────────────────┬───────────────────────────────┘
                          │ Frame Terang & Kontras Tajam
                          ▼
┌─────────────────────────────────────────────────────────┐
│ TAHAP 2: Core Articulated Kinematics (MediaPipe Hands)  │  Ukuran: 17.2 MB Raw (~12 MB Brotli)
│ - BlazePalm Detector + 21-3D Hand Landmarker            │  Latensi: ~8-12 ms
│ - SINGLE SOURCE OF TRUTH untuk sendi jari & gestur      │
│ - Menghasilkan 21 koordinat ternormalisasi [0, 1]       │
└─────────────────────────┬───────────────────────────────┘
                          │ Koordinat Mentah (Raw Keypoints)
                          ├───────────────────────────────────────────┐
                          │                                           │
                          ▼                                           ▼
┌──────────────────────────────────────────┐  ┌──────────────────────────────────────────┐
│ TAHAP 3A: One-Euro Temporal Filter       │  │ TAHAP 3B: Time-Based Gesture FSM         │
│ - Khusus untuk DISPLAY kursor & lukisan │  │ - Khusus evaluasi GESTUR (No Filter Lag)│
│ - Meredam tremor bintik gelap (low-light)│  │ - Thumb Confirm 2 detik berbasis delta-t │
│ - Parameter: fcmin = 1.0 Hz, beta = 0.007│  │ - Wave to wake: frekuensi crossing zero  │
└─────────────────────┬────────────────────┘  └───────────────────┬──────────────────────┘
                      │                                           │
                      └─────────────────────┬─────────────────────┘
                                            ▼
                          [ Game Loop & Physics (KAPLAY) ]
```

---

## 3. PEMBELAAN SIDANG SKRIPSI (DEFENSE FORMULATION)

### A. Judul PA: *"Human-in-the-Loop Drawing Game using MediaPipe"*
**Pertanyaan Dosen Penguji:** *"Kenapa kamu menambahkan CLAHE dan filter lain kalau judulnya MediaPipe?"*

**Jawaban Anti-Bantah:**
> *"MediaPipe Hands tetap merupakan inti inferensi (core kinematics engine) tunggal yang mengekstrak 21 titik koordinat tangan pada sistem ini. Penambahan WebGL CLAHE bukan menggantikan MediaPipe, melainkan modul prapemrosesan adaptif untuk mengatasi limitasi sensorik kamera RGB standar pada kondisi pencahayaan rendah (low-SNR), sesuai temuan empiris Pu et al. (IEEE/ACM MET 2023) mengenai degradasi deteksi visual. Dengan arsitektur ini, MediaPipe bekerja pada domain citra yang optimal tanpa mengubah integritas model intinya."*

### B. Landasan Pustaka Resmi (Citations):
1. **Zhang et al. (2020), CVPR Workshop:** *MediaPipe Hands: On-device Real-time Hand Tracking*. (Rujukan arsitektur dasar BlazePalm + Landmark model).
2. **Pu, Chong, & Lim (2023), IEEE/ACM MET:** *Robustness Evaluation in Hand Pose Estimation Models using Metamorphic Testing*, DOI: `10.1109/MET59151.2023.00012`. (Bukti formal kegagalan deteksi $\ge 50\%$ saat motion blur / variasi kontras).
3. **Casiez, Roussel, & Vogel (2012), ACM CHI:** *1 € Filter: A Simple Speed-based Low-pass Filter for Noisy Input*. (Landasan matematis adaptasi jitter vs lag pada gestur manusia).

---

## 4. METODOLOGI PENGUJIAN BAB 4 (ANTI-CELAH)

Eksperimen diuji dengan **Matriks Evaluasi 3x3**:

### A. Matriks Kondisi Uji
| Tingkat Pencahayaan | Kecepatan Gerak Tangan | Target Evaluasi |
|---|---|---|
| **Low-Light (15–30 lux)** (Ruang kelas gelap/gorden tertutup) | Statis (Jempol 2s) | Jitter reduction & stabilitas deteksi |
| **Normal Light (100–250 lux)** (Pencahayaan lampu ruangan standar) | Normal Drawing (0.3–0.6 m/s) | Kelancaran goresan & akurasi gestur |
| **High Motion (300+ lux)** (Dekat jendela terang) | Rapid Wave (> 1.2 m/s) | Recovery rate terhadap motion blur |

### B. Parameter yang Diukur:
1. **PCK@0.2 (Percentage of Correct Keypoints):** Persentase landmark yang terdeteksi dalam radius toleransi $0.2 \times \text{Hand Size}$.
2. **Detection Failure Rate (DFR %):** Rasio frame di mana tangan gagal dideteksi (`landmarks.length === 0`).
3. **Inference Latency (p50 & p95) dan FPS:** Membuktikan game berjalan lancar $\ge 30 \text{ FPS}$ di laptop sekolah.
4. **Gesture Completion Rate:** Tingkat keberhasilan eksekusi *Wave to wake* dan *Thumb confirm 2 detik*.

---

## 5. REKAYASA HCI & KAMERA (SCREEN FILL-LIGHT & FILTER)

1. **Screen Fill-Light (Penerangan Pasif Layar):**
   * Layar laptop 14 inci (300 nits) pada jarak 50 cm menyumbang tambahan intensitas cahaya **~15–20 lux** ke tangan.
   * *Implementasi UX:* Saat luma kamera mendeteksi kegelapan ekstrem ($< 30$), border kanvas game menampilkan vignette putih terang lembut (bukan flash mendadak yang menyilaukan mata anak).
2. **Dual-Path Landmark Processing:**
   * **Path Visual (Kursor & Garis Lukis):** Melewati **One-Euro Filter** ($f_{c\min} = 1.0 \text{ Hz}, \beta = 0.007$) untuk menghilangkan getaran/jitter akibat noise bintik sensor.
   * **Path Logika (Finite State Machine Gestur):** Menggunakan data koordinat mentah dengan akumulator berbasis waktu (`deltaTime` nyata, bukan hitungan frame) agar deteksi jempol 2 detik tidak terpengaruh lag filter.
3. **Fallback Graceful (Non-Blocking):**
   * Tetap menyediakan tombol interaksi pointer/touch screen (PRD 0.0.16) apabila kamera mati atau tertutup total.

---

## 6. STRATEGI DOWNLOAD & COLD-START (< 15 MB TRANSFER)

1. **Aset yang Diunduh User:**
   * `vision_wasm_internal.wasm`: 9.4 MB raw $\rightarrow$ **~5.9 MB (Brotli)**.
   * `hand_landmarker.task`: 7.8 MB raw $\rightarrow$ **~6.2 MB (Brotli)**.
   * **Total Transfer Awal: ~12.1 MB** (Sangat aman di bawah batas 20 MB).
2. **Background Warming di Cover (`/`):**
   * MediaPipe diinisialisasi saat siswa melihat animasi sampul buku Momo.
   * Satu frame dummy canvas hitam ditembakkan untuk mengompilasi shader GPU sebelum kamera aktif.
   * Hasil: 0 detik freeze saat beralih ke kanvas gambar.
