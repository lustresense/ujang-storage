# Sketchbook Universe — storyboard dan rencana implementasi 1b880fa

> Dokumen handoff implementasi; bukan bukti fitur selesai. Instruksi pekerja harus lengkap, tidak dikompresi. Pelaksana integrasi bertanggung jawab review spesifikasi dan kualitas setiap stream.

**Tujuan:** memulihkan pengalaman visual sebelum menuntaskan onboarding, NUI, tiga level, integrasi Dias, dan penutup sesuai mandat Owner.

**Arsitektur:** FSM scene tunggal mengorkestrasi siklus dialog, praktik, eligibility, konfirmasi, dan animasi; router gestur kontekstual membagikan input tanpa menyamakan aksi pada state berbeda. Provider prediction dan outbox classroom tetap terpisah dari kamera dan physics; backend Dias tidak diubah sepihak.

**Teknologi:** React 18, Next 14 static export, TypeScript, GSAP, KAPLAY, MediaPipe Tasks Vision, Vitest dan Playwright; versi terpasang dan runtime belum diverifikasi.

## 1. Basis, bukti, dan batas

- Sumber: `/home/agentops/.hermes/mandates/2026-11-10-pa-sketchbook-mandat.md`, mencakup BIGPROMPT dan panduan NUI; audit `pa-governance-audit-1b880fa.md`, `pa-frontend-audit-1b880fa.md`, `pa-api-audit-1b880fa.md` dalam direktori rencana ini. Rujukan `M` adalah mandat tersebut; `G`, `F`, `A` adalah audit berturut-turut. Lampiran arsip M baris 369 secara literal terpotong; jangan merekonstruksi kata hilang.
- Target SSH read-only `/home/user_06/projects/sketchbook-ujang-claude-base`; branch `ujang-monorepo`, HEAD `1b880fa4db1442ac0424140306b1075898a0f97b`, status bersih diverifikasi saat perencanaan. `contexts/can/DECISIONS.md` pada SHA tersebut blob `e51d52434ea0cef683d5086de91e293e5729e59f`; bukan klaim terbaru upstream. Worktree lain `sketchbook-ujang-monorepo` adalah baseline salah, jangan dipakai/dihapus.
- `F/` = `frontend/implementation/` relatif root repo. Temuan source di bawah **STATIC_ONLY** dari audit; angka dalam source bukan hasil stopwatch runtime. Runtime, visual, kamera fisik, sensor, performa, model live, classroom dan solvability **NOT TESTED** dalam pekerjaan ini. Dokumen ini bukan otorisasi deploy/push, perubahan backend, secret, atau proses background.
- Hierarki: instruksi Owner terbaru > keputusan Can aktif > AGENTS scope > source/runtime > rencana lama. Resolusi perubahan `DECISIONS.md`: Audit Perubahan, Patch Keputusan Usulan, persetujuan eksplisit ID/setara, versi pengganti sesuai protokol. Mandat implementasi tidak membuktikan persetujuan dosen. Root router netral, Can tidak mengatur Dias, shared contract perlu review Can+Dias.
- Instruksi terbaru M baris 3 menggantikan roster lama Fable/Haiku: Dalang, worker maksimal `cx/gpt-6.1-sol` sesuai ketersediaan nyata; verifikasi model/tool, catat hasil, jangan mengaku model/plugin dipakai tanpa bukti. Gunakan workflow Superpowers hanya bila benar tersedia; Caveman hanya ringkasan Owner, bukan source, teks UI, storyboard, kontrak atau prompt worker.

## 2. Forensik restorasi — jangan membuat klaim timing palsu

1. F §Forensik membandingkan `8520cda`, `5c05cc3`, `8926992`, `777e181`, target: deal 0,7 s/stagger 0,09; flip 0,8/unfold 0,6; close 0,42/flip balik 0,5/rest 0,6 dan overlap normal yang diperiksa tetap sama. `timeScale(6)` khusus reduced-motion sudah ada sebelum target; bukan bukti semua animation dipercepat untuk test. Belum ada baseline natural yang disetujui Owner. Jangan mengganti angka sembarang atau menyatakan seluruh durasi dipersingkat.
2. `be7c8b2` menambahkan pembatalan tween kamera saat floating; helper morph 0,6 s ada tetapi tidak dipakai pada jalur tersebut. Ini bukti **motion hilang**, bukan bukti durasi dipendekkan. Periksa geometri, video continuity dan normal-motion runtime sebelum mengubah.
3. Diff `777e181..9ba76d2` mengganti thumbs tutorial dengan pinch, membuat camera-ready langsung eligible, auto-walk 1.400 ms dan auto-next. Ini bukti regresi **gating/aksi**, yang mungkin membuat flow terasa cepat, bukan sebab subjektif tunggal yang sudah dibuktikan.
4. Momo artwork, komponen mounted, sleep tween dan ticker periodik ada; apakah tampak tidur alami **NOT TESTED**. Jangan menyebut sprite sepenuhnya statis. `BookFlip` normal 0,9 s, reduced 0,2 s; tidak ada bukti pengurangan pada diff yang diperiksa. CSS `.01ms` hanya scope prototype reduced-motion; mode browser saat keluhan tidak diketahui.
5. Restorasi pertama: kembalikan jalur tween dan continuity kamera, koreografi Momo/buku, posisi bubble/z-index dan urutan kartu; pertahankan normal-motion historis sebagai titik awal, evaluasi visual nyata lalu catat delta/rasional. Reduced-motion tetap aksesibel dengan representasi alternatif terbaca; uji terpisah, bukan dijadikan baseline normal. Jangan mempercepat motion untuk otomatisasi.

## 3. Storyboard lengkap: state, aksi, gate dan fallback

Aturan umum: satu FSM sumber kebenaran; setiap transisi beridentitas, pembatalan timer/animasi saat exit/unmount, latch release/cooldown, satu ack per gesture meskipun ditahan menyeberangi scene. Ring tidak tersedia sebelum teks stabil dan syarat aksi terpenuhi. Fallback pointer/touch/keyboard dapat ditemukan secara progresif terutama setelah kamera gagal; tidak menampilkan promosi keyboard di awal. Visual oranye/hijau, paper/dots, outline/shadow dan karakter tetap; Momo text-bubble, bukan pembuat gambar, NLP, suara atau chatbot.

| ID | Scene dan input | UI/Momo/kamera dan waktu | Gate keluar / fallback |
|---|---|---|---|
| S0 Cover tidur | User memilih mengaktifkan kamera; izin eksplisit; tanpa izin tampil recovery progresif | Buku cover; video besar tengah; Momo kanan benar-benar terlihat bernapas/tidur loop, bukan sekadar asumsi asset. Track tetap hidup saat pindah. | Izin saja tidak otomatis wake. Bantuan visual halus; fallback wake yang dapat ditemukan saat kamera gagal. |
| S1 Wave dan wake | Wave tangan terdeteksi melalui tracker; bukan timer. Cegah false wave/double event | Momo berkedip, bangun, melambai, melayang membesar ke tengah; kamera mengerucut lalu ke mini kiri atas, feed kontinu. Hapus headline kaku “Lambaikan Tanganmu”; bantuan progresif bila tidak berhasil. | Konflik dua timing: brief menyebut shrink setelah camera-on dan juga setelah wave. Rekomendasi prototype: permission mempertahankan preview besar yang operasional, wave memicu shrink/move setelah wake mulai; dokumentasikan delta dan dapatkan validasi Owner sebelum menetapkannya sebagai final. Jangan menghilangkan salah satu state. |
| S2 Intro cover | Momo menyapa melalui bubble yang tidak menutup wajah/kontrol | Makna: “Aku Momo, gambar satu-satunya yang hidup di dunia Sketchbook Universe.” “Aku barusan menemukan **Thinman**. Kayaknya dia butuh bantuanmu supaya bisa hidup juga sepertiku.” “Yuk, antar dia ke tempat yang tepat.” Repo/keputusan memakai Thinman sedangkan brief menulis Tinman: catat usulan mempertahankan Thinman, minta rekonsiliasi, jangan rename diam-diam. Gunakan rich text sungguhan untuk bold. | Semua teks selesai dan terbaca, lalu thumb acknowledgment eligible; tidak auto-open berdasarkan timer. Pointer/keyboard ack tersedia melalui recovery. |
| S3 Buku membuka | Ack intro | BookFlip terlihat membuka ke atas; tetap terlihat selama pergantian scene, tanpa mengganti route sehingga visual terpotong. Periksa istilah “red” terhadap asset/source; jangan mengarang efek atau scene. | Selesai animasi natural, kemudian ruler; reduced-motion punya alternatif eksplisit. |
| S4 Ruler/absen | User memilih angka melalui gestur yang dapat digunakan, pointer atau keyboard; dapat memperbaiki pilihan | Penggaris dan angka minimal; Momo mula-mula besar di tengah, latar agak gelap, mengajak memilih nomor; lalu mengecil di kanan dan tetap terlihat, bubble tidak menutupi angka. Tanyakan “Benar ini nomor absenmu?” | Pilihan valid, user bisa koreksi, pesan terbaca, thumbs ring lalu ack. Join hanya memakai konteks kelas nyata; tanpa join jelaskan solo, jangan membuat ID acak. |
| S5 Kartu 1 | Pinch men-drag Thinman dari kiri sampai bendera kanan; karakter mengikuti tangan selama pinch, berhenti di target; fallback drag pointer nyata | Stack → spread 1–2–3 → flip/bifold; Momo menjelaskan, karakter tidak auto-walk. | Target tercapai, mulai jendela baca minimal 10 detik setelah aktivitas eligible; ring thumbs baru tersedia setelahnya. Ack valid lalu animasi tutup normal, bukan auto-next. |
| S6 Kartu 2 | Baca aturan dunia; pertahankan praktik existing bila ditemukan nyata, jangan mengarang praktik | Jelaskan solid vs bahaya sesuai mekanika aktual; hilangkan ilustrasi pisau yang bertentangan D-24 setelah validasi keputusan; Momo dan bubble tidak menutup konten. | Setelah konten stabil dan task existing jika ada selesai, baca minimal 10 detik; thumb lalu tutup normal. Tidak auto-skip. |
| S7 Kartu 3 | Pinch brush, fist erase fixed-size, victory undo, open-palm redo, masing-masing benar-benar mengubah buffer | Perlihatkan progress per aksi berhasil; gunakan adapter/pipeline drawing sebenarnya, bukan menandai sekadar pilihan alat atau aksi tanpa efek. | Semua empat efek terverifikasi; setelah eligible baca minimal 10 detik; thumbs lalu tutup normal. Ambiguitas gesture tidak mengubah state. |
| S8 Pilih level | User memilih | Hanya Level 1, 2, 3; pengguna baru diarahkan/highlight Level 1; gating 2/3 berdasarkan progres nyata. | Pilihan valid, tidak auto-dismiss; jangan biarkan route, enum, metadata, analytics atau shortcut menghasilkan Level 4. |
| S9 Intro level | Momo mengajak interaksi dan menyarankan gambar yang diperlukan | Bubble selesai dan terbaca; thumb berarti paham, bukan skip; sesudah ack Momo melayang naik penuh lalu diam di posisi berikutnya. Jangan merusak rendering gambar Level 1 dengan kotak generik. | Ack lalu transisi motion selesai; auto-rise dan skip yang melanggar gate dihapus/diselaraskan. |
| S10 Menggambar | Brush pinch, fist erase, victory undo, open-palm redo; fallback aksesibel | Momo kiri atas, termasuk saat menebak; emphasis sedikit membesar tanpa menutup canvas. Sesudah 10 detik benar-benar idle, tanya apakah selesai dan sarankan thumb; idle bukan batas waktu atau prediksi. | Tinta nonkosong dan pesan/modal tidak aktif; thumb selesai memicu satu submit setelah release latch. Dwell/click dapat menjadi fallback yang jelas saat kamera tidak tersedia, bukan bypass default camera mode; catat delta keputusan. |
| S11 Prediksi/HITL | Siswa thumb selesai; `/predict` sekali; loading, retry atau redraw jujur | Top-3 dan confidence hanya setelah response; bedakan mock/demo secara terlihat, jangan tampilkan mock sebagai live. Momo tetap kiri atas. | Accept rank 1, Correct rank 2/3, Override label pilihan di luar Top-3; Redraw recovery bukan keputusan keempat. Tidak ada prediction sebelum thumb/aksesibilitas ekuivalen, tidak mengarang confidence. |
| S12 Masuk dunia/penempatan | Siswa mengonfirmasi label dan behavior; pinch + ring untuk grab, gerak untuk pindah, release untuk place; lima jari terbuka + perubahan orientasi temporal untuk rotate | Gambar stroke asli jadi objek; collider persegi bukan berarti gambar perlu dibungkus kotak visual. Gunakan indikator mode dan posisi; palm diam bukan rotate; dropout pendek tidak commit tanpa sengaja. | Ring selesai sebelum pindah; release valid commit tepat sekali; kehilangan tangan memakai grace/recovery eksplisit. `Gambar lagi` tersedia; gesture recovery dipilih setelah cek konflik dan fallback UI tetap ada. |
| S13 Gameplay L1–L3 | Kontrol Thinman dan object sesuai state/physics aktual; bila gagal retry/reposition/redraw | Jangan mengganti physics atau level yang sudah baik tanpa bukti; L3 boleh lebih menantang dan narasi Momo salah, tanpa merekayasa hasil/confidence model. Edukasi lewat koreksi, bukan penilaian kecerdasan. | Progres berurutan nyata; menang L3 adalah terminal menuju portal, bukan Level 4. Uji solvability ketiganya. |
| S14 Portal dan recap | User menyaksikan dan melanjutkan secara eksplisit | Thinman masuk portal, terlihat hidup; Momo reaksi dan literasi AI singkat. Tampilkan semua benda dipakai/digambar yang benar-benar tercatat, tebakan, keputusan, jumlah, metrik interaksi netral; data hilang `tidak tercatat`, bukan nilai pintar/tidak. | Ending terasa selesai; tidak auto-loop ke L1. Riwayat first-per-level existing tidak cukup, perlu model rekaman lengkap. |
| S15 Kuis/survei opsional | Setelah portal dan recap, Momo mengantar jika flag diaktifkan | Placement/arsitektur gate sekarang; isi dan gestur instrumen belum final. Usulan admin/superadmin toggle melalui kontrak Dias; flag aman default OFF. | OFF tetap ending lengkap; ON hanya menuju modul kuis yang benar-benar tersedia, bukan level keempat. Backend/admin tidak dimodifikasi tanpa persetujuan/handoff. |

**Gate kartu presisi:** `ENTER → speaking/animating → konten stabil → required action selesai → reading window >=10s → thumb eligible → dwell/ack → closing animation → NEXT`. Timer dimulai setelah aksi wajib selesai dan konten terbaca, bukan saat enter; user yang membaca lebih lama tidak dipaksa lanjut. Pada S6 tanpa praktik existing, syarat aksi kosong setelah konten stabil. Thumb nominal 2 detik adalah parameter prototipe NUI, bukan pengukuran sensor atau kewajiban mempercepat semua scene.

## 4. Matriks cakupan seluruh requirement

Setiap ID menunjuk scene atau paket implementasi dan observasi lulus; status saat ini bukan klaim runtime. M §15 dan panduan NUI menjadi daftar silang utama, ditambah governance/API/operasional.

| ID | Requirement | Scene / paket | Acceptance yang dapat diamati; status awal |
|---|---|---|---|
| R01 | Tepat tiga level, tidak ada Bab 4 pembuktian baru | S8/S13/S14, P1 | Hapus jalur L4 dari list, route, progression, metadata, enum/analytics dan tes; L3 final. L4 ada secara statis; jangan hapus dokumen akademik historis. |
| R02 | Restorasi motion tanpa percepat test | S0–S9, P0/P2 | Normal-motion dibandingkan visual dengan histori; semua delta dibuktikan. Pemendekan durasi flip normal belum terbukti. |
| R03 | Momo tidur hidup, bangun, kedip, lambaian, fly/emphasis | S0–S2, P2 | Rekaman kamera fisik + visual normal menunjukkan tiap state; kode sleep/ticker ada, kualitas NOT TESTED. |
| R04 | Kamera besar tengah, wave, shrink lalu kiri atas | S0–S1, P2/P3 | Satu stream kontinu dan rect/z-index teramati; timing camera-on vs wave dicatat sebagai konflik, validasi Owner. Tween floating sekarang dibypass. |
| R05 | Hapus instruksi wave kaku; subtle dan bantuan progresif | S0–S1, P2 | Headline lama hilang, siswa dapat menemukan recovery tanpa tebakan tanpa akhir. |
| R06 | Intro semantik Momo, nama tebal, bubble layak, tidak mencipta gambar | S2, P2 | Narasi lengkap, rich text bold, tidak tutup wajah; Thinman/Tinman dicatat sebagai delta. |
| R07 | Buku buka ke atas terlihat | S3, P2 | Semua fase terlihat dengan route handoff aman; `red` diperiksa tanpa efek rekaan. |
| R08 | Ruler minimal, emphasis tengah/dim lalu kanan; absensi dapat koreksi dan thumb | S4, P2/P4 | Pilih, koreksi, baca, ack; nomor tanpa ID acak; koneksi classroom valid bila join. |
| R09 | Kartu 1 drag nyata sampai bendera, bukan auto-walk | S5, P4 | Karakter berhenti saat pinch berhenti, target wajib sebelum ring; pointer ekuivalen. |
| R10 | Kartu 2 tetap ada, mekanika benar, praktik existing dipertahankan | S6, P4 | Konten sesuai solid/bahaya, tanpa menambah task yang tak ada; artwork pisau diselaraskan D-24. |
| R11 | Kartu 3 brush, fixed fist erase, undo dan redo benar-benar dicoba | S7, P3/P4 | Empat perubahan buffer sukses dibuktikan, bukan sekadar memilih tool; no false success. |
| R12 | Baca kartu minimal 10 detik setelah task, thumb eligible, tidak auto-next | S5–S7, P4 | Uji sebelum/sesudah 10 detik dan task belum selesai; hold lintas scene tak bypass; closing natural. |
| R13 | User baru mulai L1; progress L2/L3 benar | S8, P1 | Fresh profile dan progres existing diuji, tanpa auto-close. |
| R14 | Gambar L1 tidak dikotakkan; physics baik dipertahankan | S9–S13, P5/P6 | Stroke asli tampil; tidak mengubah physics tanpa bukti cacat; tes solvability. |
| R15 | Dialog acknowledgment bukan skip; fly naik lengkap | S2/S9, P2/P5 | Teks stabil dan ack wajib, transisi selesai; no auto-rise. |
| R16 | Momo kiri atas selama gambar/menebak | S10–S11, P5 | Tidak berpindah mendadak ke tengah/kanan; bubble tidak menutupi gambar. |
| R17 | Idle gambar 10 detik hanya prompt | S10, P5 | Fake-clock unit + normal browser: prompt muncul sekali, tanpa request/advance; reset pada aktivitas. |
| R18 | Submit thumb, Top-3 hanya sesudah selesai | S10–S11, P5 | Satu request per gesture; nonempty drawing; tidak ada Top-3/predict sebelumnya, fallback ekuivalen terungkap saat diperlukan. |
| R19 | Prediksi REST Dias asli, provenance jujur, HITL lengkap | S11, P5 | Response kandidat valid dari backend partner; mock terlihat jelas; Accept/Correct/Override terpisah dari Redraw; status live NOT TESTED. |
| R20 | Objek pindah pinch+ring, place release, rotate lima jari bergerak | S12, P3/P6 | Dwell grab, posisi/sudut sesuai input, dropout grace, release commit satu kali; palm statis bukan rotate. |
| R21 | Recovery Gambar lagi; full NUI + fallback progresif | S12–S13, P3/P6 | Recovery dapat ditemukan dan dioperasikan tanpa gesture bentrok; pointer/touch/keyboard saat gagal kamera. |
| R22 | Gesture kontekstual, 21 hand landmarks; stabilitas dan lifecycle | S0–S13, P3 | Wave/ack/pinch/fist/victory/palm/rotation benar per state; no duplicate listeners/inference overlap, track cleanup; real camera NOT TESTED. |
| R23 | One Euro/CLAHE/fill-light/ONNX evaluasi, bukan kewajiban runtime paralel | P3/P8 | Filter visual diukur; CLAHE nyata bukan brightness; ONNX model hand 21-compatible, license dan A/B jika dipertimbangkan; body 17 tidak menggantikan jari. |
| R24 | L3 kompleks, kesalahan Momo jujur, literasi AI tanpa skor siswa | S13–S14, P6/P7 | Tidak ada confidence palsu; interaksi koreksi, bukan skor kecerdasan. |
| R25 | Portal, hidup, recap semua benda/tebakan/keputusan/jumlah/performa netral | S14, P7 | Data seluruh aksi tersedia atau `tidak tercatat`; ending tidak auto-loop. |
| R26 | Placement kuis setelah recap, Momo, admin toggle usulan, default OFF | S15, P7 | OFF ending selesai, ON aman jika modul nyata tersedia; tanpa dashboard/server palsu, bukan level tambahan. |
| R27 | Session kelas dan logging durable nonblocking | S4/S11–S13, P5 | Join sah, POST decision sesudah HITL, receipt divalidasi, stable key retry, outcome aktual jika tersedia; gagal persist/status terlihat tanpa membekukan game. |
| R28 | Timeout, retry, offline, CORS, error, provenance, privacy | S10–S13, P5 | Cakupan matriks API §7; kamera/landmark tidak dikirim untuk klasifikasi; tidak membaca/mencatat secret atau data siswa di bukti. |
| R29 | Governance, ejaan, konflik keputusan dan scope ownership | P0/P8 | Catat existing/requested/conflict/resolution; patch usulan sesuai protokol, tidak memalsukan approval, tidak mengedit Dias sepihak. |
| R30 | Paralel aman dan instruksi lengkap | P0–P8 | Satu writer per file, dependensi/handoff eksplisit, roster/model nyata; tidak merusak karya Claude. |
| R31 | Build, unit, browser normal, hardware/model terpisah | P8 | Catat PASS/FAIL/NOT TESTED dengan command, lingkungan, waktu dan bukti; synthetic tidak membuktikan kamera fisik. |
| R32 | Dokumentasi relevan dan pelaporan | P8 | NOW Can, storyboard/NUI, changelog root oleh integrator; DECISIONS melalui protokol; contracts hanya usulan review bersama; tidak membuat root CLAUDE.md. |
| R33 | Responsif, modal readable, anti-double, resource safety | Semua scene, P2–P8 | Laptop sekolah, bubble tidak menghalangi, timers canceled, held gesture dan izin ditolak/unmount tidak race. |

## 5. Konflik dan keputusan terbuka

| Existing | Requested | Konflik dan penanganan |
|---|---|---|
| `DECISIONS.md`/PRD lama mengizinkan tebakan streaming; changelog lebih baru menyatakan R11 diganti | Top-3 hanya setelah selesai | Ikuti Owner; buat usulan revisi D-20261105-24/R11, jangan mengubah master sepihak. |
| L4 wired, D-15 ending masih RISET pada beberapa entri, D-24 menyetujui arah | Tiga level, portal setelah L3 | Instruksi baru berlaku untuk implementasi; patch usulan konsolidasi, bukan klaim approval akademik. |
| Beberapa dokumen menolak fallback; PRD lain mengizinkan | Fallback progresif | Ikuti Owner; perbaiki dokumentasi melalui governance. |
| `Thinman` keputusan/source; M menulis `Tinman` | Nama tebal, konsistensi | Pertahankan ejaan repo sebagai rekomendasi yang terlihat, minta keputusan jika perlu mengubah copy. |
| Kapan camera mengecil: permission vs wave | Keduanya disebut | Dua state eksplisit, prototype rekomendasi pada S1; bukan keputusan final tanpa validasi. |
| Split-palm redo, ukuran eraser variabel | Open palm redo, default fixed | Router state+temporal, default fixed; opsi tambahan tidak jadi syarat; uji konflik rotasi. |
| Route dokumen child menunjuk path pramonorepo yang rusak | Navigasi repo aktual | Gunakan path nyata; perubahan router hanya integrator setelah izin governance. |
| `sendContext` menambah `X-Contract-Version`, CORS backend belum mengizinkan | Integrasi lintas origin | Default OFF; usulan perubahan backend ke Dias jika perlu, tes browser OPTIONS setelah disepakati. |

## 6. Dependensi, urutan eksekusi, dan ownership eksklusif

Semua path di tabel relatif `F/` kecuali disebut lain. **Restoration P2 adalah gate sebelum fitur P3–P7**; P1 hanya inventaris/proposal tiga-level dapat disiapkan paralel read-only, wiring produk dilakukan setelah gate visual P2. P0 menetapkan kontrak dan baseline. Implementer boleh mengerjakan tes/spec di cabang terisolasi hanya setelah izin scope, bukan pada pekerjaan perencanaan ini.

| Paket / writer tunggal | File eksklusif direncanakan | Dependency dan handoff | Keluaran / gate |
|---|---|---|---|
| P0 integrator | `src/app/SketchbookApp.tsx`, `src/app/state-machine.ts`, `src/app/route-guard.ts`, `src/app/level-progress.ts`, `app/globals.css`; root `CHANGELOG.md`; `contexts/can/NOW.md`, usulan governance terpisah | Preflight SHA/status, audit, definisikan event types tertulis; jangan mengedit file milik stream lain. Shared files hanya integrator, pekerjaan diurutkan. | Kontrak scene, event dan merge plan; cek setiap integrasi. Jangan mempromosikan proposal DECISIONS tanpa approval. |
| P2 restorasi visual | `src/components/camera/GlobalCamera.tsx`, `src/components/ui/BookFlip.tsx`, `app/styles/60-global-camera.css`, `app/styles/100-guide.css`, `src/components/momo/MomoAvatar.tsx`, `src/components/momo/momo-engine.ts`, `src/components/momo/MomoChat.tsx`, `src/components/momo/MomoGuide.tsx`, `src/domain/guide-script.ts` | P0 scene contract; komponen lain mengusulkan perubahan shell ke integrator. Freeze file sebelum P4. | Sleep/wake/cover/camera/book/bubble terbukti visual normal, tanpa ubah durasi arbitrer. Jika hardware tidak tersedia gate bukti real NOT TESTED dan jangan klaim selesai. |
| P1 tiga level, integrator sesudah P2 | `src/domain/levels.ts`, `src/components/stage-preview/scene-metadata.ts`, `src/app/screens/LevelEntryScreen.tsx` serta shared files P0 | Inventory semua referensi `STAGE_4`, final-stage dan regression tests; tentukan migrasi progress lama tanpa membuat L4 baru. | Hanya tiga level routable, L3 final. Tes lama L4 diperbarui ke spesifikasi, bukan sekadar dihapus tanpa pengganti. |
| P3 kamera/gestur | `src/camera/hand-landmarker.ts`, `src/camera/wave-tracker.ts`, `src/camera/thumb-tracker.ts`, `src/hooks/useHandGesture.ts`, `src/input/hand-gesture.ts`, `src/input/hand-stroke-pipeline.ts`, `src/input/mediapipe-input.ts`, `src/input/smoothing.ts`, `src/input/input-mode.ts`, `src/input/arbiter.ts`, `src/input/index.ts`; kontrak baru dalam `src/input/` milik P3 | P2 selesai; kontrak P0 definisikan wave/ack/practice/draw/place/gameplay, handoff API dokumentasi ke P4–P6. Jangan bersamaan mengubah `GlobalCamera.tsx`. | Satu gesture source per konteks, release/cooldown, loss grace, event bertimestamp; model lifecycle dan frame budget diuji. |
| P4 ruler/tutorial | `src/components/onboarding/StudentRulerSelector.tsx`, `src/components/onboarding/TutorialBrochure.tsx`, `src/components/onboarding/tutorial-motion.ts`, stylesheet tutorial yang benar-benar diimport | P2 selesai, P3 contract + adapter siap; shell event request ke P0. | S4–S7, semua aksi benar-benar memengaruhi buffer, gate 10 detik, thumb, motion. |
| P5 drawing/REST | `src/components/level/LevelIntro.tsx`, `src/components/drawing/` seluruh subtree, `src/components/prediction/`, `src/components/decision/`, `src/prediction/`, `src/api/`, `src/config/`; `src/app/hooks/useLevelSession.ts`, `src/app/hooks/useClassroomSession.ts` | P3 contract, P0 state event; jangan mengedit shell/FSM. Handoff receipt/schema, status dan model data untuk P7. | S9–S11, API §7; inbox/outbox nonblocking, tests spesifik. |
| P6 gameplay | `src/components/game/`, `src/game/` termasuk runtime object/render/controller; `src/game/stage-geometry.ts` | P1 L3 final, P3 rotation/grab events, P5 final creation schema; tidak mengubah `levels.ts` atau shell. | S12–S13: ring/grab/release/rotation/recovery; jangan ubah physics yang baik tanpa bukti. |
| P7 ending | `src/components/ending/` seluruh subtree | P1 terminal L3, P5/P6 menyediakan daftar creations/decisions + metrik valid; perubahan penyimpanan shared diusulkan ke pemiliknya. | S14–S15, portal, recap semua event, flag OFF dan usulan kontrak admin. |
| P8 QA/reviewer | Test dan evidence baru per area ditugaskan ke owner masing-masing; reviewer read-only lintas stream | Setiap stream selesai lalu integrator menjalankan review spec, code, integrasi; tidak menjalankan script kill-port pada host bersama. | Matrix PASS/FAIL/NOT TESTED, bukti normal-input, issue dan handoff. |

Test file existing dimiliki writer area masing-masing; test lintas area dan konfigurasi `package.json`, `vitest.config.ts`, `vitest.config.mts`, e2e harness hanya integrator setelah stream freeze. Jangan dua writer mengedit stylesheet bersama, dependency manifest, domain event, router atau root changelog. Untuk file yang belum ada, owner membuat dalam subtree miliknya; jika path aktual berbeda, berhenti dan revisi tabel sebelum menulis. Integrator serialisasi merge dan typecheck setelah setiap handoff.

## 7. Rencana implementasi terperinci

### P0 — preflight, kontrak, baseline
1. Verifikasi branch, HEAD, `git status --short --branch`, aturan root dan Can; hentikan bila worktree mengandung perubahan lain. Jangan fetch, checkout, reset atau menyentuh worktree salah. Tinjau ulang audit saat SHA berubah.
2. Inventaris komponen dan test yang benar-benar mounted; catat historical vs current vs runtime. Tentukan desain event `CONTENT_READY`, `PRACTICE_COMPLETE`, `READ_ELIGIBLE`, `ACK`, `ANIMATION_COMPLETE`, `GESTURE_RELEASE`, `SUBMIT`, `PLACEMENT_COMMIT` dengan scene ID/generation sehingga hasil stale dibuang. Satu owner state; interface harus disepakati sebelum parallel coding.
3. Susun patch usulan konflik §5, bukan menyunting master tanpa protokol. Tentukan kebijakan keyboard/pointer setara sebagai recovery, dan ejaan/dua timing kamera sebagai delta Owner.

### P2 — restorasi terlebih dahulu
1. Test komponen transisi dan cleanup: feed node/stream yang sama, state camera active vs wave; hasil normal/reduced-motion terpisah. Test gagal harus membuktikan morph yang tidak dipanggil dan auto-open tanpa ack, bukan memaksakan angka timer baru.
2. Hapus bypass tween floating secara terarah; ukur rect sumber/tujuan, shrink dan gerak kiri atas, pertahankan stream, layering dan input. Atur izin ditolak/track ended/unmount tanpa kebocoran atau flash.
3. Tampilkan sleep loop alami menggunakan engine yang sudah ada, wake/blink/wave/fly; evaluasi yang terlihat, bukan hanya mounted. Susun bubble rich text, buat ack setelah teks terbaca dan cegah timer finish otomatis.
4. Pastikan buka buku ke atas selesai/terlihat saat scene berganti; koordinasikan ruler emphasis melalui interface dengan P4. Catat semua perubahan timing terhadap histori dan alasan visual. Gate: review manusia normal-motion, screenshot/video sah bila tersedia; bila belum ada hardware tampilkan NOT TESTED secara terpisah.

### P1 — batasi level secara konsisten setelah P2
1. Tulis tes domain, route, unlock, final dan metadata untuk hanya L1–L3, termasuk URL langsung L4 dan shortcut unlock. Tentukan migrasi progress lama dengan data contoh anonim; jangan menghapus data pengguna nyata.
2. Integrator ubah array/final stage, route guard, metadata, transisi L3 → ending dan pengujian; pertahankan geometri/physics tiga level yang ada. Pastikan tidak mencampur survei sebagai level baru.

### P3 — router NUI
1. Unit test classifier dan lifecycle dengan timestamp/fixture: wave bukan timer; pinch untuk tiga mode; fist, victory, palm redo, lima-jari bergerak rotate; modal precedence, gesture ditahan melintasi scene, no-hand, dua tangan, handedness, mirror, re-entry, debounce/hysteresis/cooldown.
2. Implement router per state: modal dialog > tutorial aktif > aksi submit/commit > drawing > placing > ambient; lifecycle `candidate → active → confirmed → released/cooldown`. Pisahkan palm redo drawing dari orientasi temporal rotate placing; pinch flicker memakai grace dan tidak menaruh objek otomatis.
3. MediaPipe baseline 21 landmarks; shared stream bukan klaim satu global model. Scheduler latest-frame-wins, maksimal satu inference relevan in-flight, timestamp monotonic, hasil stale dibuang, hidden tab dan cleanup stream/model/WebGL. `detectForVideo` sinkron: worker hanya jika kompatibel; jika tidak, ukur frame skipping/budget. Gesture path tidak otomatis memakai display smoothing.
4. Uji One Euro terpisah untuk jitter/lag; parameter dokumen hanya starting point. CLAHE, fill-light dan ONNX hand-specific opsional setelah kompatibilitas, license, model, browser, budget dan A/B; tidak menyatakan brightness sebagai CLAHE, body-pose 17 sebagai tangan, luma sebagai lux, atau zero lag.

### P4 — ruler dan kartu
1. Tulis tes gagal untuk pemilihan/koreksi nomor, tanpa kelas tidak mengirim identitas; emphasis/dim lalu dock kanan dan thumb hanya setelah confirmation readable.
2. Tulis tes gate tiap kartu: task belum selesai setelah 10 detik tetap tidak eligible; task selesai kemudian 9.999 ms tidak eligible, 10 detik eligible; tanpa thumb tidak advance; transisi/cancel/held-thumb tidak lompat dua kartu. Fake clock hanya menguji gate, tidak mengubah durasi produksi.
3. Card1 gerak hanya selama pinch/drag, target fisik bendera; Card2 konten mekanika existing; Card3 memanggil shared pipeline dan membuktikan perubahan stroke/erase/undo/redo. Jangan menandai undo pada buffer kosong atau erase saat tool dipilih. Momo/bubble dan animasi tetap utuh.

### P5 — drawing, prediction dan logging
1. Uji dialog intro harus selesai+ack sebelum rise; drawing tidak menambah kotak visual. Uji idle berdasar waktu aktivitas monotonic: 10 detik memunculkan prompt, tidak memanggil provider, ulang setelah aktivitas sesuai kebijakan.
2. Test satu thumb per submit, nonempty stroke, loading/abort/retry/redraw, Top-3 hanya setelah response, mock banner terlihat; pointer fallback hanya ketika diperlukan. Pertahankan hasil stroke dan pilihan final.
3. Kontrak source: POST `/predict` body default `{drawing: input}`, tepat tiga kandidat unik urut confidence `[0,1]`; default mode mock, partner hanya eksplisit; timeout existing 8.000 ms adalah konfigurasi source, bukan target latensi. Jangan fabrikasi `prediction_id`/`model_version`: server yang diaudit hanya mengembalikan candidates.
4. Buat test 2xx JSON `{}`, ID null/string/tidak valid, status tidak dikenal sebelum mengubah `submission-client/outbox`; hanya ack receipt valid sesuai kontrak. Test error enqueue/storage rejection: pertahankan state gagal disimpan atau pending yang jujur, tampilkan nonblocking; jangan samakan gagal persist dengan retry jaringan yang sudah durable.
5. Test POST `/api/submissions` hanya pada kelas joined, token/session valid, stable submission key sepanjang retry, duplikat aman, blocked unauthorized/rejoin; outcome PATCH `/api/submissions/{id}/outcome` setelah receipt jika endpoint tersedia. Solo skip dengan penjelasan. Pisahkan pesan Indonesia pengguna dari diagnostik teknis tanpa membocorkan secret.
6. Jangan aktifkan context header cross-origin sebelum Dias menyetujui CORS `X-Contract-Version`; uji OPTIONS sebenarnya pada environment uji. Probe `tests/integration/probe_client_contract.py` legacy bukan bukti happy path. Shared contract breaking memerlukan Can+Dias; backend/admin di luar ownership.

### P6 — penempatan dan game
1. Test state grabbing: ring belum selesai tidak memindahkan; setelah selesai posisi mengikuti pinch; loss singkat tidak commit; release valid commit sekali; dua tangan/jitter tidak menyebabkan aksi lain. Tambahkan state sudut dan transform objek secara konsisten termasuk collider bila dibutuhkan, tanpa mengubah physics lain tanpa bukti.
2. Test orientasi temporal lima jari: palm diam tidak rotate; gerak berputar mengubah sudut; pada drawing palm melakukan redo saja. Test recovery `Gambar lagi`, retry, reposition dan aksesibilitas.
3. Jalankan regresi L1–L3, menyelesaikan level dengan gameplay normal tanpa injeksi physics. Perbedaan rendering/collider dipastikan; catat masalah solvability sebagai FAIL, bukan menyesuaikan kondisi menang demi tes.

### P7 — portal, recap, flag
1. Desain sumber data append-only per creation/decision/outcome yang benar-benar dicatat, bukan first-per-level; koordinasikan pemilik state dan privasi. Tentukan definisi hitungan, data hilang dan metrik netral, tanpa mengarang nilai.
2. Test L3 selesai → portal → Momo/recap → pilihan akhir eksplisit; tidak auto-loop dan tidak ada level keempat. Test beberapa objek dalam satu level, redraw/retry, data tidak tercatat.
3. Implement boundary flag aman default OFF; ON tanpa modul/kontrak tersedia tetap memberikan akhir aman dan status belum tersedia, tidak mengklaim admin toggle sudah bekerja. Ajukan skema admin/superadmin ke Dias sebagai handoff terpisah; instrumen belum final.

### P8 — verifikasi, dokumentasi, review
1. Tulis test gagal terlebih dahulu per paket, jalankan dan simpan exit code, implementasi minimal, jalankan ulang hingga lulus; test terpisah pada setiap handoff. Spec review lalu code quality/security review oleh reviewer yang berbeda dari writer bila kapasitas tersedia.
2. Di `F/`, setelah izin implementasi dan pemeriksaan dependensi: `npm test -- --config vitest.config.ts` dan `npm run build`; periksa scripts aktual sebelum `npm run lint` atau typecheck. Config `.mts` memiliki potensi dependency tidak tercantum; jangan mengklaim gagal sebelum dijalankan. Jika `tsc` tersedia gunakan `npx --no-install tsc --noEmit`; catat bila tidak tersedia. Hindari instalasi otomatis yang tak disetujui.
3. Jangan jalankan `npm run e2e` existing tanpa inspeksi/isolasi: runner membunuh pemakai port dengan `fuser`, spawn server, dan memaksa mock. Gunakan environment terisolasi, port yang dipastikan kosong, runner aman yang tidak membunuh proses milik orang lain. Fake camera/`__skbWave`/synthetic landmark hanya bukti UI/simulasi, bukan kamera fisik. Normal visual tanpa force-click, disabled override, timer speed-up atau physics injection.
4. Uji browser dengan camera permission nyata, physical webcam, gesture normal, low light, blur, occlusion, kedua tangan, dua tangan, track drop, denied/busy, no GPU/WebGPU, background tab, resize, lifecycle/unmount, fallback; catat perangkat/browser/izin, hasil dan risiko tanpa data siswa. Ukur first paint/permission/first landmark/wave/brush, fps, p50/p95/p99, long task, memory, jaringan cold/warm jika tersedia. Jangan klaim angka tanpa pengukuran.
5. Live Dias hanya dengan izin dan environment disposable: partner mode eksplisit, origin/endpoint benar, backend dan DB uji; periksa request/response nyata dan Top-3 UI, join/session, submission retry/dedupe dan outcome. Jangan kirim secret/siswa nyata dalam log; jangan menganggap test mock atau laporan lama bukti live. E2E classroom yang ada memutasi backend/DB; memerlukan izin terpisah.
6. Integrator perbarui NOW Can dan root engineering changelog berdasarkan hasil aktual; proposal DECISIONS/kontrak sesuai approval. Catat branch/SHA, file/commit jika benar ada, roster model aktual, perubahan visual, konflik Owner, PASS/FAIL/NOT TESTED, next action. Tidak push/deploy tanpa izin.

## 8. Matriks penerimaan akhir dan bukti yang diwajibkan

| Gate | Bukti yang diperlukan | Status saat plan |
|---|---|---|
| Repo, governance, histori | SHA/branch/status, blob keputusan, diff historis + delta yang disetujui | STATIC_ONLY; SHA/status dibaca, approval delta belum ada |
| Visual restorasi | Browser normal-motion, rekaman cover sampai kartu, reduced-motion terpisah, continuity video | NOT TESTED |
| Gate tutorial | Test unit gate + walkthrough praktik aktual, empat aksi & 10 detik, no held-gesture race | NOT TESTED |
| Tiga level dan physics | Route/domain tests dan walkthrough L1–L3, L3 ke portal, no L4 | NOT TESTED; source saat ini masih L4 |
| Real NUI/hardware | Webcam fisik nyata dan tangan manusia, permission/fallback, kondisi buruk, device/browser | **NOT TESTED — REAL HARDWARE** |
| Kinerja | Pengukuran aktual timestamp, distribusi, frame/memory/network dan perangkat | NOT TESTED |
| Prediksi live | Partner `/predict` nyata dengan response dan UI cocok, izin & environment uji | NOT TESTED |
| Classroom/outcome | Join sah, persistence, response valid, retry/dedupe/outcome pada DB uji disposable | NOT TESTED |
| Ending dan quiz | Portal, recap semua data tercatat, flag OFF/ON aman, tiada L4 | NOT TESTED |
| Regression | Unit, build/typecheck, browser normal input; exit codes dan log | NOT TESTED |

Setiap hasil masa depan menyatakan `PASS`, `FAIL`, atau `NOT TESTED` dengan bukti yang sesuai; hasil simulasi dan klaim historis tidak dipromosikan menjadi hardware/model live. Rencana ini hanya artefak perencanaan; tidak ada source, secret, deploy, server atau proses background yang diubah/dijalankan.

**Acceptance artefak:** `test -s /home/agentops/.hermes/plans/pa-implementation-plan-1b880fa.md`.
