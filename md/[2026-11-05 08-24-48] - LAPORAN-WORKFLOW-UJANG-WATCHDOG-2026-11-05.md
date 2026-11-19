# Laporan Sistem dan Workflow Ujang setelah Watchdog

**Tanggal pemeriksaan:** 5 November 2026 WIB  
**Untuk:** Owner dan ChatWeb sebagai bahan reasoning dan pengambilan keputusan  
**Status:** Audit dan usulan, **bukan perintah implementasi**, bukan persetujuan perubahan.  
**Lingkup:** profile `default` Ujang di VM111, orkestrasi, watchdog, Projects, memori, session registry, dan akses WSL. Pemeriksaan dibatasi pada sumber relevan, tidak membaca kredensial.

## Ringkasan eksekutif

1. Tujuan Owner bukan memperbanyak worker secara membabi buta: Ujang harus mengerjakan tugas kompleks secara mandiri sebagai orchestrator, memaksimalkan paralelisme **yang aman**, menghormati dependensi dan satu penulis per file, lalu memverifikasi bukti.
2. Aturan itu sudah tertulis tegas di `~/.hermes/SOUL.md`, namun **belum ada penghubung eksplisit ke skill dan lease Watchdog**. Ketersediaan plugin/skill tidak menjamin model otomatis membuat lease di setiap sesi. Ujang sendiri pernah melakukan satu dispatch tanpa lease setelah instalasi; `unleased_worker` saat itu shadow.
3. Build kelima Watchdog lulus unit **38**, integrasi **19/19**, E2E worker **15/15** saat install. Gateway direstart Owner; watchdog `armed`. Tes nyata berikutnya membuktikan **bind lease dan steer**, tetapi **bukan** wake insiden end-to-end, pengujian semua topic, pengamanan seluruh efek terminal, ataupun quiescence WSL.
4. `MEMORY.md` masih menyuruh memantau worker **tiap turn** dalam konteks PA. Owner menyatakan aturan itu cacat; ia bertentangan dengan preferensi intervensi seperlunya dan tujuan monitor deterministik. Belum diperbaiki pada audit ini.
5. Grup **Projects** sudah ada. Sumber primer `gateway_routing` di state DB memperlihatkan binding topic 1, 2, 5, 8; DM dan masing-masing topic memiliki sesi berbeda. Watchdog menyimpan satu orchestrator aktif; implikasi lintas topic perlu dites, bukan diasumsikan independen.
6. Kebijakan **promosi otomatis shadow ke enforce aktif**: minimal 72 jam, 50 worker calls, nol false positive yang ditandai. Ini berarti perilaku dapat berubah otomatis tanpa edit SOUL. Konsekuensi dan otoritasnya perlu dikaji dengan Owner sebelum tindakan.
7. Prioritas rekomendasi: rapikan kontrak lintas layer, pastikan rute insiden ke Projects, buktikan wake/isolasi topic dan WSL pada sandbox, lalu tetapkan kebijakan shadow/HOLD/ownership. Jangan tambah daemon, ubah policy, restart, atau klaim hard enforcement sebelum kesepakatan dan uji.

## 1. Metode dan batas bukti

- Dibaca: `SOUL.md`, `memories/MEMORY.md`, `memories/USER.md`, `project-notes/INDEX.md`, `NOW/ujang-watchdog.md`, skill plugin, source Watchdog yang relevan, konfigurasi non-rahasia, status service dan cron, metadata routing DB read-only.
- Riwayat: `session_search` dan transkrip sesi, termasuk percakapan DM saat ini. Riwayat membuktikan apa yang diucapkan/dilaporkan saat itu, **bukan** keadaan runtime saat ini. Klaim worker diverifikasi dari sumber primer jika digunakan.
- Sumber resmi: dokumentasi Hermes untuk [delegasi](https://hermes-agent.nousresearch.com/docs/user-guide/features/delegation); kondisi aktual tetap diukur dari runtime terpasang. Dokumen ini tidak menganggap dokumentasi upstream sebagai bukti bahwa versi lokal berperilaku sama.
- Pemeriksaan ini bukan audit menyeluruh seluruh plugin, DB, cron, sesi, provider, atau proyek; bukan pentest. Timestamps dan status merupakan snapshot, bukan jaminan masa depan.
- Dua worker read-only dipakai untuk menelusuri riwayat dan routing, dengan lease terpisah; tidak menulis source atau konfigurasi. Investigasi dan konfirmasi kunci dilakukan sendiri oleh Ujang.

## 2. Masalah yang Owner ingin selesaikan

### 2.1 Paralelisme yang terkoordinasi, bukan sekadar ramai

Mandat gameplay 27 Oktober menyatakan: “Maksimalkan paralelisme yang aman, delegasikan pekerjaan independen, dan jalankan pekerjaan yang saling bergantung secara terkoordinasi”; konflik dependensi diselesaikan sebelum integrasi. Satu file tidak boleh ditulis oleh dua worker paralel. Sumber historis: sesi `20261027_212351_f78aae4b`, pesan 80620.

Mandat Topics/INDEX 4 November secara eksplisit menyatakan delapan worker adalah **kapasitas maksimum**, bukan target dan tidak perlu delapan worker untuk satu file. Sumber: sesi `20261104_105301_4d4d11cd`, pesan 162589 dan 162592.

**Interpretasi:** worker dipilih berdasarkan workstream independen, bukan angka tetap. Dependensi tinggi justru memerlukan kontrak, ownership, urutan dan gate; sebagian kerja harus serial. Worker berbeda bukan otomatis task independen.

### 2.2 Mandek vs terlihat diam

Owner pernah bertanya mengapa tidak terlihat request usage dan apakah Ujang sungguh bekerja atau menunggu worker (sesi `20261031_081555_3704356b`, pesan 137415). Ini bukti **kebutuhan observabilitas**, bukan bukti bahwa request dashboard dapat otomatis diatribusikan ke worker tertentu.

Owner menginginkan kerja berlanjut tanpa disuruh berulang, tetapi **tidak** ingin intervensi/steer terlalu sering. Pada 5 November di sesi ini Owner mengoreksi aturan memory “pantau tiap turn” sebagai cacat. Kebutuhan sebenarnya: bedakan running, request terbukti, progres nyata, idle/stuck, menunggu approval dan selesai; ambil tindakan saat ada bukti, bukan karena terlihat sepi.

### 2.3 Identitas eksekutor dan klaim palsu

Sesi `20260824_102233_d16e1b6e`, pesan 607–608: Owner bertanya “lu gerakin subagent pake apa? lu ga buka agy sama sekali loh?” Ujang mengakui `delegate_task` bukan AGY. Konsekuensi: nama model, AGY CLI, Hermes child dan bot Telegram terpisah tidak boleh disamakan; perlu bukti jalur dan status, bukan label.

### 2.4 Keselamatan saat otomatisasi

Spesifikasi historis Watchdog v2 (sesi `20261103_130844_72441510`, pesan 158333) menekankan monitor deterministik tanpa LLM, bukti independen, pending approval bukan macet, satu writer/lease, quiescence sebelum redispatch, dan dead-man. Ini **niat desain historis**, tidak otomatis terpenuhi oleh build v1.0.0 yang sekarang.

`NOW/ujang-watchdog.md` mencatat klaim acceptance palsu pada implementasi terdahulu, harness campuran sintetis/parsial, dan perintah `pkill` yang terlalu luas; file itu menyebut plugin lama disabled. Catatan ini **historis dan stale** terhadap build ZIP baru; belum boleh dipakai sebagai status plugin sekarang. Dampak ke proses lain saat kejadian historis tercatat belum diketahui.

Dalam sesi `20261104_065349_1cce7fab`, pesan 165969–165975, Owner mengoreksi Ujang yang mem-pause **semua** cron padahal diminta cron sesi terkait; Ujang melaporkan cron lain diaktifkan kembali. Ini bukti mengapa kontrol harus punya scope sempit, bukan bukti status cron sekarang.

## 3. Arsitektur sistem saat diperiksa

```text
Owner / ChatWeb: arah, aturan, keputusan, approval
                    |
Telegram Projects: topic 1 / 2 / 5 / 8
                    |
Hermes gateway + session per topic (VM111, profile default)
                    |
Ujang: pahami → pecah dependency → brief/lease → dispatch
                    |
   +----------------+------------------+
   |                                   |
Hermes delegate_task               SSH VM → WSL
child context terisolasi            source + runtime PC
   |                                   |
   +------- plugin Watchdog -----------+
            hooks + state SQLite
                    |
          wd_tick: cron no-agent
          dead-man: crontab user
                    |
       insiden / notifikasi / wake
                    |
Ujang menilai dan steer/stop bila perlu → verifikasi → laporan
```

Diagram ini arsitektur konseptual. **SSH bukan dispatcher bot PC**, dan coverage hook untuk setiap efek samping remote belum terbukti. `delegate_task` tidak identik dengan proses bot Telegram Udin, Dadang atau Asep.

### Layer dan sumber kebenaran

| Layer | Sumber/isi | Batas |
|---|---|---|
| Instruksi Owner | Pesan terbaru dan keputusan/mandat asli | Keputusan produk bukan ditetapkan otomatis oleh agent atau memo |
| Identity dan kewenangan | `~/.hermes/SOUL.md` | Prompt/aturan, bukan kode yang menjamin kepatuhan |
| Preferensi | `~/.hermes/memories/{MEMORY,USER}.md` | Bukan bukti runtime; ada aturan tiap-turn yang Owner koreksi |
| Prosedur | `watchdog:ujang-supervisor` dan skill lain | Skill perlu dimuat; katalog tersedia tidak membuktikan tiap sesi membacanya |
| Koordinasi | `delegate_task`; native Kanban jika relevan/tersedia | Child hasilnya klaim sampai diverifikasi; board bukan dispatcher WSL |
| Watchdog | `~/.hermes/plugins/watchdog`, `~/.hermes/watchdog`, `wdctl` | Bukan sandbox, shadow bukan blok, keterbatasan tool/remote |
| Sesi | Hermes `state.db` dan `gateway_routing` | Sumber historis/routing; jangan baca sebagai bukti status worker terkini |
| Kontinuitas proyek | `project-notes/INDEX.md` → `NOW/<id>.md` | INDEX locator/proyeksi, NOW snapshot; bisa stale |
| Source proyek | WSL via SSH, repo/source dan tes riil | Konfirmasi `.git`, branch, SHA, dirty; tidak otomatis clone/init |
| Model | Config Hermes dan provider runtime | Parent/child berbeda; jangan atribusikan usage tanpa bukti request |

## 4. Aturan eksplisit yang ada saat ini

### SOUL

- `SOUL.md:9,61,67–76`: Ujang PM/orchestrator; untuk coding kompleks, riset, audit, QA dan multi-workstream gunakan `delegate_task` bila tersedia. Pengecualian tugas kecil, aksi belum diizinkan, task tidak aman dibagi, atau tool tidak tersedia.
- Preflight host/scope/risiko, brief lengkap dan acceptance, WSL lewat SSH, hindari writer bersamaan pada file/branch yang sama, pisahkan implementasi/review/deploy, lalu verifikasi hasil child.
- `SOUL.md:82–85`: bot Udin/Dadang/Asep adalah proses berbeda, bukan identitas child `delegate_task`; status delegated ≠ verified.
- Pada pemeriksaan isi `SOUL.md`, **tidak ada penyebutan watchdog/supervisor**. Ini celah integrasi perilaku, bukan bukti plugin mati.
- SOUL di disk sekitar **22 ribu karakter**. Dokumentasi skill menyebut batas context file; apakah seluruh SOUL efektif termuat untuk setiap jenis sesi perlu diuji pada versi terpasang, jangan diasumsikan dari ukuran saja.

### Memory dan preferensi

- `MEMORY.md:5`: Owner ingin kerja berlanjut tanpa perintah ulang/laporan berulang yang menghentikan kerja.
- `MEMORY.md:15`: khusus PA tertulis “pantau/inspeksi worker tiap turn”. Owner di sesi ini menyebut aturan tersebut cacat. Ia **masih ada di disk**, dan masih dapat memengaruhi sesi baru.
- `USER.md` memuat Owner sebagai PO, Ujang PM, maksimum delapan worker, satu writer/file, bedakan running/request/progres/stuck; steer seperlunya dan tidak terlalu sering.
- `MEMORY.md:17` menyebut pemetaan topic sekaligus instruksi tegur/tolak di luar scope. Keberadaan teks **tidak membuktikan guard teknis** pada ingress.

### Config/runtime snapshot

Pada pemeriksaan 5 November sekitar 08:00 WIB:
- `systemctl --user show hermes-gateway`: `ActiveState=active`, `SubState=running`, `MainPID=2832063`, aktif sejak 06:06:12 WIB.
- `hermes --version`: v0.20.5, upstream `ed1afb08`, local `87b645f5` menurut output saat itu. Ini tidak membuktikan proses lama telah memuat setiap perubahan source di disk setelah startup.
- `delegation.max_concurrent_children=8`, child model `worker`, provider `custom:9Router`; config parent default `ag/gemini-3.8-flash-high`. Model sesi aktif dapat berbeda; jangan menyimpulkan model aktual semua request dari config default.
- `plugins.enabled`: `telegram_kanban`, `watchdog`. `gateway.profile_routes` tidak ada di config yang diperiksa; `gateway` memiliki key `multiplex_profiles`. Ini bukan bukti detail effective routing antar-profile.
- Telegram `display.platforms.telegram`: `tool_progress=all`, grouping `accumulate`, notifications `important`, interim false. Ini adalah konfigurasi; perilaku bunyi/semua client dan semua topic belum diuji dalam audit ini.

## 5. Watchdog v1.0.0 yang terpasang

### Komponen

1. Plugin hooks: mengamati tool calls dan menerapkan aturan yang tersedia.
2. SQLite/policy/config di `~/.hermes/watchdog/`, `wdctl` untuk status, lease, insiden, verify, integrate-check.
3. `wd_tick.py`: job Hermes `--no-agent` tiap menit; evaluasi state, kejadian, promosi dan notifikasi. Pemeriksaan rutinnya tanpa panggilan LLM oleh job tick itu sendiri.
4. `wd_deadman.py`: cron user terpisah untuk memantau tick. Keberadaan heartbeat bukan jaminan semua jalur notifikasi sudah diuji.
5. `wd_gate.py` dan `wd_postcheck.py`; skill plugin; slash commands. Ketersediaan file bukan bukti setiap cron/topic sudah memakai gate.
6. Ketika wake/injection memicu giliran agent atau worker dijalankan, proses agent dapat menggunakan model/provider; **no-agent monitoring bukan berarti keseluruhan sistem bebas LLM/biaya**.

### Bukti instalasi dan tes nyata

- Build 1–4 gagal berturut-turut pada tahap tes; percobaan dihentikan dan tidak diakali. Build 5 menghasilkan `INSTALL OK` dengan unit 38, integrasi 19/19, worker E2E 15/15. Ini hasil installer pada jalurnya, bukan acceptance seluruh kondisi dunia nyata.
- Owner menjalankan `/restart`; `wdctl status` menunjukkan `armed:true`; `wdctl doctor` saat sesudah restart `ok:true` tanpa warning. Cron `wd_tick` terdaftar `no_agent:true` dan `last_status:ok`; dead-man heartbeat terlihat.
- Tes worker sungguhan `sa-0-81eebda7`: event `bind` mengaitkan lease; steer menginstruksikan kode `STEER-TERIMA-7K9`; worker mengembalikan kode itu. Event `child_stop` tercatat dan lease dilepas.
- Pada pemeriksaan selanjutnya `orchestrator_key_known:true`, tetapi `wdctl events --rule wake_inject --limit 5` mengembalikan `[]`. Jadi **wake insiden nyata belum terbukti**. Punya session key tidak sama dengan berhasil bangun/ditangani.
- Riset NUI sesudahnya memakai dua worker ber-lease; bind dan stop terlihat, lease dilepas. Ada satu dispatch read-only lain yang sempat dilakukan **tanpa lease**; itu kesalahan Ujang yang menunjukkan celah workflow.

### Enforcement dan shadow

`wdctl status` menunjukkan enforce: `hard_limits`, `revoked_lease`, `hold_dispatch`. Shadow: `second_orch`, `push_block`, `scope_write`, `protected_write`, `loop_block`, `risky_cmd`, `exec_code_scan`, `unleased_worker`. Shadow adalah catatan `would_block`, bukan jaminan pencegahan.

File `policy.json` aktual: `promotion.enabled=true`, `min_hours=72`, `min_calls=50`, `max_false_positive=0`. `wdcore/tick.py:118–125` memanggil promotion check dengan `apply=True`; `commands.py:344–367` menyebut syarat. **Risiko:** seiring waktu aturan shadow dapat otomatis naik ke enforce. Nol false positive yang *ditandai* tidak membuktikan tidak ada false positive yang terlewat. Perlu review Owner atas policy dan uji sebelum mengubah apa pun.

Plugin bukan sandbox: README menyatakan scope pada `write_file`/`patch` tidak setara pemeriksaan semua penulisan via shell; deteksi pola command tidak menangkap semua bentuk. Lease fencing pada hook berikutnya bukan bukti semua proses WSL telah berhenti atau bebas efek samping. Integrate-check butuh repo yang sesuai dan belum dibuktikan untuk semua jalur SSH/WSL.

### Wake dan HOLD

`engine.py:405–453` menunjukkan wake thread memeriksa insiden terbuka yang belum diberitahukan, session key dan idle, lalu mencoba `ctx.inject_message`. Policy aktual `idle_seconds=120`, interval minimum 600 detik. Tidak mengklaim berhasil sebelum event dan penerimaan nyata terbukti.

Runbook `watchdog:ujang-supervisor` meminta `wdctl hold` saat semua mandat selesai dan menyebut hanya PO melepas HOLD. Namun pengguna menginginkan kerja lintas proyek di grup. **Trade-off belum diputuskan:** HOLD otomatis di akhir setiap mandat dapat mengunci dispatch topic lain; jangan diasumsikan sesuai preferensi. Menahan atau mengganti perilaku memerlukan keputusan eksplisit dan evaluasi dampak keamanan.

## 6. Telegram Projects dan kontinuitas

Grup yang dimaksud: `Projects`, ID `-1004325835124`. Owner menyatakan grup dan topic sudah dibuat dan dites; jangan dibuat ulang. Query read-only ke tabel primer `gateway_routing` menemukan:

| Topic | Mapping di INDEX | Session ID pada DB | Update routing WIB saat cek |
|---|---|---|---|
| 1 | Settings / Watchdog | `20261105_074034_f41f8384` | 2026-11-05 07:59:50 |
| 2 | PA Sketchbook | `20261104_101810_cb006b08` | 2026-11-05 08:02:40 |
| 5 | canoPi Desktop | `20261104_102121_86196534` | 2026-11-04 10:21:27 |
| 8 | Khatmine | `20261104_102241_46373455` | 2026-11-05 07:56:49 |

Timestamp update routing bukan bukti semua topic telah diuji ulang dalam audit ini. `sessions/sessions.json` menyebut dirinya legacy mirror; tabel DB lebih tepat dipakai untuk binding primer. `INDEX.md` memuat mapping yang sama; penamaan `DM-1-S01` untuk topic 1 berpotensi membingungkan meski key jelas group.

### Isu lintas topic yang perlu dites

- Watchdog pada pemeriksaan mencatat satu `orchestrator.session_id`, yaitu sesi DM `20261104_194124_9ff0a3d8`, dan `second_orch` shadow. Belum ada bukti apakah pergantian ke topic Projects menyerahkan claim secara tepat saat DM idle, atau bagaimana dua proyek aktif bersamaan diatur.
- `~/.hermes/watchdog/config.json` punya `notify.po_target="telegram"`; cron `wd_tick` juga `deliver="telegram"`, bukan target Projects/topic yang eksplisit. Jangan menyatakan laporan insiden pasti masuk grup. Perlu cek jalur pengiriman dan uji insiden terkendali, lalu putuskan target bersama Owner. Tidak mengubah target pada audit ini.
- Mapping topic dalam `INDEX.md`, memory dan `session_registry_manager.py` menunjukkan label/aturan, bukan bukti bahwa incoming topic guard benar-benar memblokir salah topik secara teknis.
- Mandat Owner: topic adalah identitas UI stabil; `/new` hanya mengganti sesi di belakang topic, riwayat tetap ada. Jangan menguji `/new` pada topic proyek aktif atau memindahkan sesi sembarangan.

### INDEX / NOW

INDEX diperbarui otomatis dan bukan sumber keputusan atau pengganti DB. Saat pemeriksaan terbaru, sesi DM `20261104_194124_9ff0a3d8` dan sesi PA lama `20260905_205157_b6ee8897` sudah tercantum di bagian Unassigned/Legacy DM, dengan label relevan. Ini memperbarui jawaban lama yang mengatakan keduanya belum terdata penuh. **Belum diaudit semua sesi PA**, jadi kelengkapan menyeluruh belum diketahui.

Baris proyek `ujang-watchdog` di INDEX dan `NOW/ujang-watchdog.md` masih membahas spec v3.3/Fase 0–1 dan plugin lama disabled. Itu bertentangan dengan status build ZIP terbaru yang aktif. Harus dibedakan sebagai sejarah implementasi lama vs snapshot v1.0.0 aktual, melalui mekanisme dan izin yang disepakati.

## 7. Diagnosis gap: bukan semua harus di-code

| Prioritas | Gap | Bukti | Dampak / risiko | Usulan untuk Owner |
|---|---|---|---|---|
| P0 | Memory tiap turn cacat | `MEMORY.md:15`, koreksi Owner | Polling/steer berlebihan atau token terbuang | Hapus klausa lama via native memory; pertahankan mandat autonomi & preferensi steer seperlunya |
| P0 | SOUL belum menghubungkan dispatch ke lease | `SOUL.md:67–76`, tidak ada watchdog; contoh dispatch tanpa lease | Sesi lain dapat delegasi tanpa brief; `unleased_worker` shadow | Instruksi ringkas: sebelum dispatch load skill, status/insiden, lease dan brief; bukan salin seluruh runbook |
| P0 | Grup vs target notifikasi | DB routing group; `po_target=telegram` | Insiden mungkin tidak sampai topic yang diinginkan | Tentukan topic/tujuan, uji end-to-end, hindari kirim pesan ke tempat tak diminta |
| P0 | Wake belum terbukti | known key true, `wake_inject=[]` | Parent mungkin tidak bangun; otomatisasi semu | Tes insiden aman lengkap dari deteksi sampai respons di topic yang disetujui |
| P0 | Single-orchestrator lintas topic | claim masih sesi DM; `second_orch` shadow | Interferensi, dua orchestrator bersamaan, atau salah penerima | Uji dua topic terisolasi; tentukan model global vs per-topic/otorisasi sebelum mengubah desain |
| P1 | Promosi otomatis aktif | policy + `promotion_check(apply=True)` | Aturan bisa berubah dari observasi ke blok otomatis | Owner memutuskan governance; ukur FP, audit perubahan, rollback aman, jangan ubah tanpa izin |
| P1 | HOLD otomatis dalam runbook | supervisor bagian 5 | Mengunci pekerjaan proyek lain hingga PO unhold | Tentukan kapan HOLD global dipakai dan cara UX aman |
| P1 | `NOW`/INDEX stale | `NOW/ujang-watchdog.md`, INDEX baris project | Sesi baru diarahkan ke spec yang sudah diganti | Perbarui snapshot dan pointer via jalur yang aman setelah verifikasi, tanpa menulis sejarah palsu |
| P1 | Pencegahan scope/WSL belum penuh | README bukan sandbox; remote process | Worker tetap bisa berefek lewat terminal/SSH | Uji jalur WSL sesungguhnya, integrasi Git dan quiescence; jangan mengklaim isolation |
| P1 | Batas sesi child | instruksi system dan dokumentasi Hermes | Child bukan job durable jika proses parent mati | Pisahkan tugas pendek vs pekerjaan durable; pilih native job/terminal hanya sesuai izin dan kebutuhan |
| P2 | Scope chat/quiet notifications | Owner mandate + config | Spam, proyek tercampur, guard hanya instruksi | Uji per topic dan per platform, jaga approval penting tetap terlihat |
| P2 | Audit session registry | INDEX dan `gateway_routing` | Sesi tertinggal atau salah assignment | Rekonsiliasi read-only, label UNKNOWN bila ragu; jangan edit tabel registry manual ketika manager aktif |

## 8. Workflow yang direkomendasikan untuk dirundingkan

**Ini rekomendasi, belum diimplementasikan sebagai aturan baru:**

1. **Terima mandat sesuai topic.** Identifikasi proyek, keputusan Owner, dampak, host dan izin. Baca INDEX lalu hanya NOW proyek relevan; saat status penting, verifikasi source aktual.
2. **Buat dependency map dan gate.** Bedakan tugas independen dan urutan wajib; jangan menganggap semua harus paralel. Pilih worker sesuai manfaat dan batas aktual <=8; satu writer/file/worktree.
3. **Preflight Watchdog.** Muat skill supervisor, cek status/HOLD/insiden, rute orchestrator, buat lease dan brief per worker. Untuk riset read-only jangan gunakan `true` sebagai bukti kualitas riset. Jika lease/remote tidak mendukung tugas, lapor batasan dan pilih jalur aman, jangan memalsukan lease.
4. **Delegasi dan lanjutkan pekerjaan independen.** Parent tetap mengorkestrasi dan melakukan pemeriksaan relevan. Bedakan queued, running, request terbukti, progress terbukti, pending approval, done dan stuck. Jangan berhenti karena update status semata.
5. **Supervisi event-driven dengan fallback.** Watchdog/tick mencatat; saat ada sinyal, Ujang mengevaluasi. Steer hanya bila ada alasan, tidak tiap turn; stop/revoke saat perlu. Tunggu approval bukan otomatis macet. Jika wake belum terbukti atau heartbeat stale, lakukan pemeriksaan proporsional sampai bukti tersedia; jangan percaya sistem diam sebagai sehat.
6. **Verifikasi berdasarkan jenis kerja.** Coding: diff, runtime yang tepat, acceptance, integrasi; riset: cek tanggal, sumber, klaim. `wdctl verify`/`integrate-check` relevan hanya jika environment/repo memenuhi asumsi; `true` tidak menilai kualitas. Bila efek samping writer tidak diketahui, jangan redispatch sampai quiescence memadai, atau karantina/lapor.
7. **Lepas lease setelah bukti selesai dan status worker jelas.** Laporkan hasil yang diminta, blocker nyata, bukti dan hal belum teruji. Jangan klaim owner approval/QA Asep atau runtime dari unit test.
8. **HOLD, policy, penerima notifikasi, deploy dan restart** tetap sesuai keputusan Owner dan jalur aman; jangan mengubah tanpa persetujuan yang relevan.

## 9. Matriks acceptance yang disarankan

| Kasus | Bukti minimum | Belum terbukti / risiko |
|---|---|---|
| Sesi baru di setiap topic | Instruksi benar termuat, skill dipanggil, lease/brief terlihat dalam event | SOUL mungkin dipotong; konteks per-sesi berbeda |
| Delegasi aman | `bind`, child benar, no two writers, bukti acceptance dan lease release | Sekadar tool return atau `true` bukan QA |
| Wake insiden | Insiden aman → event `wake_inject ok:true` → sesi Projects tepat menerima → Ujang menilai/intervensi | `key_known` saja tidak cukup |
| Worker macet/approval | Simulasi terkontrol membedakan long-running, pending approval, error dan stuck; tanpa mem-bypass approval | Threshold harus dikalibrasi |
| Multi-topic | Dua topic, claim/handoff/single orchestrator, insiden menuju penerima yang benar | `second_orch` sekarang shadow |
| WSL | Writer sandbox melalui SSH, scope, stop, quiescence dan integrasi Git; pengujian terisolasi | Hak user SSH luas; proses remote bisa tetap hidup |
| Shadow/promosi | Event shadow dan false-positive dicatat, uji simulasi promosi/rollback dalam sandbox terpisah | Jangan tes dengan mengubah policy produksi tanpa izin |
| Dead-man/quiet notifications | Test di target yang disetujui, tidak menonaktifkan layanan atau cron lain | Heartbeat dan config saja tidak membuktikan delivery |
| /new dan registry | Sandbox topic/sesi, pertahankan histori, cocokkan DB vs INDEX | Jangan reset topic aktif |

## 10. Keputusan yang perlu Owner + ChatWeb

1. Apakah satu orchestrator global untuk semua Projects, atau satu per topic? Bagaimana menangani dua pekerjaan lintas topic dan route insidennya?
2. Target laporan Watchdog: Projects topic 1, topic proyek asal, DM, atau kombinasi? Kelas insiden mana yang butuh notifikasi segera?
3. Apakah auto-promotion shadow tetap diizinkan; bagaimana bukti cukup dan siapa yang boleh menyetujui enforce?
4. Kapan HOLD digunakan: seluruh mandat selesai, hanya atas permintaan, atau kondisi darurat? Apa dampaknya untuk proyek lain?
5. Bagaimana kontrak lease dan verification untuk riset read-only dan repo WSL, termasuk orphan/quiescence dan kesalahan akses?
6. Instruksi minimal mana yang masuk SOUL, memory, plugin skill dan INDEX agar tidak duplikasi/kontradiksi, dan bagaimana menjamin termuat pada sesi baru?

**Rekomendasi awal Ujang:** jangan gunakan HOLD otomatis untuk setiap jawaban/tugas sebelum semantik lintas topic diuji; jangan ubah policy/enforcement sebelum pengujian dan keputusan. Ini usulan, bukan perubahan yang sudah dilakukan.

## Lampiran: provenance

- `~/.hermes/SOUL.md` baris 9, 61, 67–76, 82–95; `memories/MEMORY.md:5,15,17`; `memories/USER.md`.
- `~/.hermes/project-notes/INDEX.md` dan `NOW/ujang-watchdog.md` (catatan lama/stale).
- `~/.hermes/plugins/watchdog/wdcore/{engine,tick,commands,policy}.py` dan skill `watchdog:ujang-supervisor`.
- `wdctl status`, `wdctl incidents`, `wdctl events --rule wake_inject --limit 5`; config policy dan config notification tanpa secret; `cronjob list`; `systemctl --user show hermes-gateway`.
- `gateway_routing` read-only dari native state DB, hanya metadata empat topic; `session_registry_manager.py` label map.
- Sesi historis `20261027_212351_f78aae4b` (paralelisme dan dependensi), `20261104_105301_4d4d11cd` (topics/registry), `20261031_081555_3704356b` (visibilitas worker), `20261103_130844_72441510` (spesifikasi historis Watchdog), `20261104_065349_1cce7fab` (scope cron), `20260824_102233_d16e1b6e` (AGY vs Hermes child), serta sesi `20261104_194124_9ff0a3d8` (installer build 1–5 dan tes steer).

**Perubahan selama audit:** pembuatan lease dan dispatch dua worker read-only untuk laporan, penulisan dokumen ini dan artefak cache. Tidak mengubah SOUL, memory, plugin, policy, service, routing atau proyek. Lease audit dilepas setelah worker selesai. Tidak ada rahasia dimasukkan ke dokumen.
