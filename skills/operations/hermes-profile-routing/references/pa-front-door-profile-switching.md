# Invariant: Aturan Front-Door Routing Profile PA & Project Berat

## 1. Aturan Pengalihan Profil Otomatis (Front-Door Ingress)
- Sesi harian berjalan di profile `default`.
- Begitu CAN/user membahas **PA** (Sketchbook Universe, skripsi, proposal, tesis) atau **proyek rekayasa substansial (Tier 2/3)**:
  - Agent WAJIB segera mengeksekusi `hermes profile use paorchestrator`.
  - Pantang berlama-lama di profile `default` melakukan quick-fix/patch manual.

## 2. Invariant Peran Orchestrator (paorchestrator)
- Di profil `paorchestrator`, peran Ujang adalah **Orchestrator Murni**:
  - Tangani parsing, planning, dan status checkpoint (`WORKING_STATE_UJANG.md` / Kanban).
  - Spawn subagent via `delegate_task` (boleh banyak/paralel sesuai kebutuhan) untuk mengeksekusi implementasi kode.
  - Lakukan independent verification (typecheck, test, build, runtime probe) terhadap hasil subagent.
  - PANTANG mengedit kode manual langsung di main thread (anti-reactive trap).

## 3. Cek Status Goal Sebelum Bertanya
- Jangan pernah bertanya kepada CAN "apa task berikutnya yang mau dikerjakan" jika `/goal` aktif sudah tersimpan di database (`state_meta`).
- Selalu periksa dan lanjutkan flow autonomous goal secara mandiri.

## 4. Format Dokumen
- Pertahankan laporan proyek dalam format Markdown (`.md`).
- DILARANG mengedit, mengonversi, atau menimpa dokumen `.docx` kecuali jika ada permintaan eksplisit dari pengguna.
