# ADDENDUM AUDIT FORENSIK: REKONSILIASI SOURCE, STATUS E2E 3-LEVEL, KONTRAK DRAFT PARTNER, DAN RESTORE CLOUD
**Dokumen Resmi Koreksi & Rekonsiliasi Orchestrator Ujang (VM111)**  
**Tanggal & Waktu:** 31 Oktober 2026, 21:00 WIB (UTC+07:00)  
**Lingkungan:** Read-Only Audit WSL PC 10.252.173.211:2222 + Windows Host 10.252.173.211:22 (Parent ZERO SSH/Terminal)  
**Tipe Dokumen:** Addendum Resmi terhadap `AUDIT_LENGKAP_UJANG_GAMEPLAY_RELEASE_2026-10-31.md`  

---

## 1. KOREKSI EKSEKUTIF & SCORECARD STATUS JUJUR

Menanggapi review Owner, laporan audit sebelumnya telah dikoreksi secara ketat. Tidak ada lagi klaim "100% COMPLETE" yang berlebihan. Seluruh milestone diklasifikasikan ulang berdasar bukti nyata:

| Komponen / Milestone | Status Audit | Bukti Faktual | Batasan & Gap yang Masih Terbuka |
|---|---|---|---|
| **Live Runtime (Port 5555)** | **HYBRID PROVENANCE (STABIL SECARA VISUAL)** | PID `87811` di `/projects/sketchbook-universe/implementation` (commit `37063b3`). Screenshot Owner terbukti menampilkan UI Momo Top-3 & CTA Wujudkan Objek. | Kode aplikasi runtime identik dengan `a7a16b6`, tetapi git history-nya adalah auto-snapshot pada branch `level1-playable`. **Sesuai instruksi Owner: DILARANG restart/deploy lagi, live saat ini dipertahankan.** |
| **Handoff Source Candidate** | **VERIFIED GITHUB REMOTE** | Commit `a7a16b600fb0fee9727ea6365f8a98d911f78fca` pada branch `feat/gameplay-first-parallel` di `origin` (`lustresense/hitl-momo`). | Merge base membuktikan direct parent-nya adalah `be7c8b2` (Momo baseline 30 Okt). |
| **Unit Test Suite** | **PASS (252/252 tests)** | `npm test` lulus 100% pada 36 file uji di WSL (`vitest run`). | Menguji unit logic, renderer coretan, validasi kontrak, dan isolasi engine. **Bukan bukti E2E browser utuh.** |
| **Individual Stage Progression** | **PASS (4/4 stage suites)** | `three-level-progression.test.ts` membuktikan solvabilitas fisik Level 1, Level 2, dan Level 3 secara terisolasi. | Tiap level terbukti memiliki rute kemenangan sah tanpa cheat fisika. |
| **Sequential Full Journey E2E** | **PARTIAL / BLOCKED ON HARNESS STEP 0** | 17/18 checkpoints sempat lulus di iterasi sebelumnya, namun full automated runner terhenti di transisi onboarding (step nomor absen) dan selektor CTA wujudkan objek. | Belum ada 1 video tunggal yang merekam perjalanan utuh L1→L2→L3→Summary dalam satu eksekusi tanpa henti. Sedang disempurnakan di port terisolasi 3344. |
| **Kontrak Model Partner** | **DRAFT / PENDING PARTNER ALIGNMENT** | 5 dokumen di `docs/partner-handoff/` dan `model-contract.ts` telah diperbarui dengan pelabelan eksplisit `[DRAFT / PENDING PARTNER CONFIRMATION]`. | 10 item asumsi prototype (vocabulary 7 label, bounding box [0..1], SLA <1500ms, timeout 8s, auth header) **BELUM dikonfirmasi partner** dan menjadi agenda sinkronisasi 1 November. |
| **Offsite Cloud Backup** | **VERIFIED CLOUD RESTORED (PASS)** | Bundle `gameplay-first-a7a16b6.bundle` (417 MB) disalin ke `/projects/backups/`, Duplicacy mengunggah **Revision 33** ke Google Drive `gcd://PA BACKUP/WSL`. | Uji restore dari snapshot cloud Revision 33 ke scratch `/tmp/cloud_restore_test` membuktikan SHA256 `79cfb726...` cocok bit-for-bit, dan `git clone` mengekstrak commit `a7a16b6` 100% clean. |

---

## 2. REKONSILIASI SOURCE: LIVE `37063b3` VS CANDIDATE `a7a16b6`

### A. Tabel Komparasi File Eksak

| File / Direktori | Live `37063b3` (`projects/...`) | Candidate `a7a16b6` (`sandboxes/...`) | Status Komparasi | Dampak Perilaku (Behavioral Impact) |
|---|---|---|---|---|
| `src/game/sketch-renderer.ts` | 5,473 bytes | 5,473 bytes | **IDENTIK (0 Diff)** | Pipeline coretan siswa aktif di kedua direktori. |
| `src/game/kaplay-runtime.ts` | 17,389 bytes | 17,389 bytes | **IDENTIK (0 Diff)** | Fisika unpause & boolean sanitize aktif di kedua direktori. |
| `src/game/creation-store.ts` | 3,412 bytes | 3,412 bytes | **IDENTIK (0 Diff)** | Penyimpanan multi-creation identik. |
| `src/components/prediction/Top3PredictionPopup.tsx` | 3,081 bytes | 3,081 bytes | **IDENTIK (0 Diff)** | Visual popup Top-3 floating identik (terbukti di Screenshot 2 Owner). |
| `src/components/decision/DecisionPanel.tsx` | 4,709 bytes | 4,709 bytes | **IDENTIK (0 Diff)** | Tombol `btn-wujudkan-objek` identik. |
| `src/components/game/GameStage.tsx` | 17,155 bytes | 17,155 bytes | **IDENTIK (0 Diff)** | Test hooks & layout stage identik. |
| `app/globals.css` | 8,920 bytes | 8,920 bytes | **IDENTIK (0 Diff)** | Styling popup, badge, dan papercraft identik. |
| `docs/partner-handoff/*` (5 files) | **TIDAK ADA** | **LENGKAP (5 files)** | Hanya di Candidate | Dokumentasi handoff partner ada di branch handoff resmi. |
| `docs/P1_BASELINE_AUDIT.md` | **TIDAK ADA** | **LENGKAP (7.5 KB)** | Hanya di Candidate | Dokumen bukti audit E2E tersimpan di branch handoff. |
| `docs/evidence/videos/*.webm` | **TIDAK ADA** | **80 files (~205 MB)** | Hanya di Candidate | Video rekaman Playwright tersimpan di sandbox. |
| `tests/game/*` (unit tests baru) | Sebagian | **36 test suites** | Lengkap di Candidate | Unit test lengkap ada di candidate worktree. |
| `e2e/run.mjs` | Versi lama | Versi adaptif | Berbeda | Runner E2E live belum memiliki retry/navigation helpers. |

### B. Kesimpulan Kausalitas Rekonsiliasi:
1. **Mengapa tampilan di screenshot Owner sudah benar?**  
   Karena proses `next dev` pada port 5555 membaca filesystem `/home/user_06/projects/sketchbook-universe/implementation`. Direktori tersebut telah menerima sinkronisasi source code dari `a7a16b6` pada pukul 19:26 WIB, dan di-commit sebagai snapshot `37063b3` pada pukul 20:00 WIB. Akibatnya, browser Owner yang mengakses `dev.momominum.tech` langsung menerima kompilasi Fast Refresh komponen visual terbaru.
2. **Apa yang belum ada di live?**  
   Artefak pengujian (dokumen audit, video Playwright, dan dokumen kontrak handoff) sengaja tidak di-sync ke direktori live serving untuk menjaga kebersihan runtime web.

---

## 3. AUDIT E2E TIGA LEVEL & PERJALANAN PENUH (JOURNEY AUDIT)

### A. Perbedaan Tiga Tingkat Validasi:
- **Tingkat 1: Unit Test PASS (252/252 tests)**  
  Menguji fungsi modular secara matematis (clamping koordinat stroke, resolusi behavior label, schema validation).
- **Tingkat 2: Individual Stage Solvability PASS (4/4 tests)**  
  Menguji bahwa geometri Level 1 (celah 333px), Level 2 (menara 150px), dan Level 3 (lantai duri) dapat diselesaikan oleh Stickman menggunakan objek solid/step yang sah.
- **Tingkat 3: Sequential Full Journey E2E L1→L2→L3→Summary (PARTIAL)**  
  Menjalankan browser Chromium headless otomatis dari awal hingga akhir tanpa intervensi manusia.

### B. Akar Masalah Kegagalan Runner Otomatis (`e2e/run.mjs`):
1. **Gap Onboarding Step 0:**  
   Setelah mengklik `.camera-skip`, UI aplikasi berpindah ke layar *Student Number Selector* (`StudentRulerSelector.tsx`). Di layar tersebut ada tombol `button.student-number-confirm` ("Lanjut ke Tutorial →"). Test script lama langsung menunggu `.tutorial-skip` tanpa mengklik tombol konfirmasi nomor absen, sehingga timeout 15000ms.
2. **Gap HITL Decision Step:**  
   Setelah memilih kandidat di Top-3 popup, UI mewajibkan klik tombol CTA `[data-testid=btn-wujudkan-objek]` sebelum objek masuk ke canvas fisika. Test runner yang belum menyertakan klik CTA ini akan tertahan di layar evaluasi.
3. **Gap Navigasi Antar-Bab:**  
   Di akhir Level 1, overlay kemenangan menampilkan tombol `btn-next` yang membawa ke layar "Level Selesai" (`#screen-complete`). Untuk menuju Bab 2, test harus mengklik tombol `[data-testid=btn-next-level]` atau kembali ke menu level. Script sebelumnya menunggu heading "Bab 2" langsung di layar summary sehingga mengalami timeout.

*Tindakan:* Perbaikan rantai selektor ini dieksekusi secara terisolasi pada worktree sandbox di port `3344` tanpa menyentuh port `5555`.

---

## 4. KONTRAK MODEL PARTNER: STATUS DRAFT & PENDING PARTNER ALIGNMENT

Sesuai instruksi eksplisit Owner, seluruh asumsi prototype author-side **TIDAK DIKUNCI** sebagai kebenaran mutlak partner. Seluruh dokumen handoff telah diperbarui dengan label transparan:

### 10 Item Berstatus [DRAFT / PENDING PARTNER CONFIRMATION]:
1. **Vocabulary 7 Label Prototype:** (`balok`, `batu`, `duri`, `ember`, `papan`, `tali`, `tangga`) murni daftar uji coba internal author-side. Model classifier partner bebas menggunakan vocabulary yang lebih luas. Label yang tidak dikenal akan ditangani secara forgiving oleh sistem fallback (`kind: fallback`).
2. **Preprocessing Bounding Box & Normalisasi:** Format koordinat `[0..1]` dengan aspek rasio asli adalah usulan author-side untuk mempermudah inferensi model.
3. **Target Latency SLA (<1500ms p95) & Timeout (8000ms):** Angka acuan UX anak SMP, menunggu konfirmasi kapasitas server inferensi partner.
4. **Distribusi Confidence Score:** Asumsi nilai `[0..1]` per kandidat; sistem author-side tidak memaksakan aturan softmax `sum = 1.0` (menerima confidence mentah / logits jika disepakati).
5. **Skema Autentikasi API:** Usulan `Authorization: Bearer <token>` diberi label DRAFT.
6. **Kardinalitas Response:** Prototype mengasumsikan Top-3 kandidat. Jika partner mengembalikan Top-K (misal Top-5), client akan mengambil 3 kandidat teratas.
7. **Header Metadata Versi Model:** `X-Model-Version` untuk audit tracking.
8. **Error Code Mapping:** 6 format error (`malformed-response`, `provider-unavailable`, `timeout`, dll.) adalah standar penanganan client.
9. **Kebijakan CORS Production:** Domain origin yang diizinkan untuk endpoint partner.
10. **Rate Limiting & Concurrency:** Batas request paralel per sesi siswa.

Kode runtime `src/prediction/model-contract.ts` telah disetel **forgiving**: validator menerima string label apa pun yang tidak kosong dan tidak melempar error hanya karena label berada di luar 7 kata prototype.


### B. Interactive Test Fixtures untuk Partner Handoff (Baru Ditambahkan):
Untuk mempermudah tim partner menguji endpoint inferensi model pada 1 November, telah dibuat direktori `docs/partner-handoff/fixtures/`:
1. `sample_request.json`: Payload valid sesuai format `DrawingInput` ternormalisasi `[0..1]` dengan 2 goresan pena (`hasInk: true`, `aspectRatio: 1.333`).
2. `sample_response.json`: Payload response valid berformat Top-3 candidate (`papan 0.62`, `balok 0.28`, `tangga 0.07`, `provenance: "REAL"`).
3. `test_partner_api.sh`: Script template `curl -X POST` executable (`chmod +x`) yang siap digunakan partner untuk menembak endpoint lokal/staging mereka.

---

## 5. BUKTI FORENSIK BACKUP CLOUD DUPLICACY & RESTORE REHEARSAL

### A. Tindakan Pengamanan yang Telah Dilakukan:
1. **Penyalinan Bundle ke Root Duplicacy:**  
   File `/home/user_06/sandboxes/sketchbook-gameplay-first/backup-p1-p2-green.bundle` (416 MB) telah disalin ke direktori resmi di dalam root backup projects:  
   `/home/user_06/projects/backups/sketchbook-react-visual-first/gameplay-first-a7a16b6.bundle`  
   SHA256 Lokal: `79cfb726760c1cfd57eff5fc3149c959ccea08217c850e84b2ee53cc59b789bb`.
2. **Eksekusi Backup Cloud:**  
   Duplicacy backup ke Google Drive `gcd://PA BACKUP/WSL` telah dijalankan dan selesai sukses (exit code 0).
3. **Pencatatan Snapshot Cloud Baru:**  
   `duplicacy list` mengonfirmasi pembuatan **Snapshot Revision 33** pada tanggal **31 Oktober 2026, pukul 20:38 WIB**.  
   File `backups/sketchbook-react-visual-first/gameplay-first-a7a16b6.bundle` (436,214,965 bytes) tercatat resmi di dalam snapshot Revision 33.

### B. Bukti Uji Coba Cloud Restore Rehearsal:
- **Target Scratch:** Direktori terisolasi `/tmp/cloud_restore_test/`.
- **Perintah Eksekusi:** `duplicacy restore -r 33 -overwrite "backups/sketchbook-react-visual-first/gameplay-first-a7a16b6.bundle"`.
- **Hasil Hash Bundle Ter-Restore:**  
  `79cfb726760c1cfd57eff5fc3149c959ccea08217c850e84b2ee53cc59b789bb`  
  **100% IDENTIK DENGAN BUNDLE ASLI (BIT-FOR-BIT MATCH).**
- **Hasil Git Clone dari Bundle Cloud:**  
  `git clone /tmp/cloud_restore_test/.../gameplay-first-a7a16b6.bundle /tmp/cloud_restore_test/repo`  
  Commit HEAD terekstrak: **`a7a16b600fb0fee9727ea6365f8a98d911f78fca`**.  
  Pesan Commit: *"feat(gameplay): P1 browser E2E verified baseline, P2 partner handoff frozen, and sketch pipeline hardened"*.
- **Pembersihan:** Scratch `/tmp/cloud_restore_test/` telah dihapus bersih. Tidak ada backup lama yang dihapus.

---

## 6. RELEASE PROVENANCE & MEKANISME DEPLOY BERIKUTNYA

Agar rilis berikutnya tidak lagi mengandalkan auto-snapshot checkout lama atau rsync ad-hoc, berikut arsitektur release guardrail yang dirancang:

1. **Prinsip Immutable Promotion:**
   - Tidak lagi menjalankan `next dev` langsung di working tree aktif.
   - Branch `feat/gameplay-first-parallel` di-tag rilis resmi (misal `release/v0.0.12`).
   - Build produksi (`npm run build`) menghasilkan artefak static export immutable di direktori rilis bertanda versi: `/home/user_06/releases/v0.0.12/out`.
2. **Atomic Symlink Switching:**
   - Web server / systemd service menunjuk ke symlink `/home/user_06/releases/current`.
   - Promosi versi baru dilakukan dengan memindahkan symlink secara atomic (`ln -sfn /home/user_06/releases/v0.0.12 /home/user_06/releases/current`).
   - Rollback instan ke LKG cukup dengan mengembalikan symlink ke versi sebelumnya (`/home/user_06/releases/v0.0.11-be7c8b2`).
3. **Pemberlakuan Guardrail:**
   - **Mekanisme ini TIDAK diaktifkan sekarang** demi menjaga live dev port 5555 yang sedang stabil dan disukai Owner.
   - Mekanisme ini disiapkan untuk deployment berikutnya setelah ada izin resmi Owner.

---

## 7. RENCANA AKSI AUTONOMOUS INDEPENDEN (LANJUTAN)

Sesuai instruksi Owner ("lanjut autonomous pada pekerjaan independen yang masih masuk mandat gameplay-first"):

1. **Penyempurnaan E2E Harness di Sandbox Port 3344:**  
   Memperbaiki selektor onboarding di `e2e/run.mjs` agar menghasilkan 1 video rekaman tunggal yang memperlihatkan perjalanan utuh Level 1 -> Level 2 -> Level 3 -> Summary secara mulus.
2. **Penyusunan Interactive Fixtures untuk Partner Handoff:**  
   Membuat contoh file request/response curl interaktif di `docs/partner-handoff/fixtures/` agar partner AI dapat langsung menguji endpoint mereka terhadap kontrak author-side pada 1 November.
3. **Menjaga Integritas Live Dev:**  
   Port 5555 dan `sketchbook-dev.service` dibiarkan berjalan tenang tanpa ada restart atau deploy baru.
