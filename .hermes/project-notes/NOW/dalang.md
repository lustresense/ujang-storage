# Dalang — status saat ini

- **Tujuan:** menyiapkan Dalang sebagai proyek plugin Hermes untuk dipublikasikan agar dipakai orang lain.
- **Source teridentifikasi:** instalasi plugin di VM111 `/home/agentops/.hermes/plugins/dalang`; direktori ini bukan repo Git. Manifest menyebut versi `0.0.13`.
- **Kompatibilitas:** Owner melaporkan gagal di Hermes terbaru. Penyebab dan versi yang kompatibel belum diverifikasi. Instalasi lokal melaporkan Hermes v0.20.5, upstream `5691c9fa`, local `87b645f5`; jangan samakan dengan dukungan seluruh instalasi v0.20.5.
- **Koreksi penting:** klaim sebelumnya bahwa perpindahan `model_tools` / `run_agent` adalah penyebab pasti belum dibuktikan. Perlu uji terisolasi dengan versi dan error asli sebelum menyimpulkan.
- **Publikasi:** belum dilakukan. Perlu audit data pribadi/secret, hak lisensi dan dependensi, pengujian kompatibilitas, dokumentasi, dan keputusan Owner sebelum publish.
- **Pembuka proyek:** sesi Projects Topic 1 `20261110_075852_31e89adf` membahas rencana publikasi Dalang dan kompatibilitas. Gunakan session native sebagai konteks historis, bukan bukti runtime.
- **Telegram:** Owner menetapkan sesi ini untuk `dalang-orch`, Projects thread `1874` (`telegram:-1004325835124:1874`).
- **Langkah berikutnya:** lanjutkan audit kompatibilitas dan kesiapan publikasi sesuai instruksi Owner.
