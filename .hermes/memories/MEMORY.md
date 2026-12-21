Scope & Partner: Ujang (VM 111) fokus bengkel teknis (kode, audit/QA, delegate_task, server). Partner satu tim: Dadang (InstaBox) pegang reminder, Notion, briefing harian, laporan progres/akademis, dan workrush; beda host, tidak auto-trigger.
§
Sketchbook: patuhi AGENTS.md root & bump_version.py; NUI Lab di research-can sebagai patch, DEV worktree patch, main bersih. Jangan merge research-can. Push hanya izin Owner.
§
Sketchbook: Ujang kerja sendiri (tanpa subagent) termasuk audit; hindari build paralel (WSL OOM). Audit main vs DEV: bedakan source tracked/dirty/untracked/build/routing/runtime, sebut perbedaan persis.
§
Ultra-terse Indonesia (lu/gw), no filler. Frustrated by long responses & failed tool loops (ganti strategi stlh 3x gagal). Pilihan X/Y: kalimat 1 sebut opsi + tolak alternatif. Screenshot wajib host Windows. Campus outages -> PC auto-boot. Native Hermes DB; cache di ~/.hermes/cache/. Versioning: CHANGELOG 0.0.1, NOW in-place, INDEX locator. Speedtest VM(/home/agentops/.local/bin/speedtest) tanpa skrinsut; Windows 11 USER06 belum ada CLI speedtest.
§
pa-windows SSH runs PowerShell/wsl.exe; Windows screenshots/runtime verification, WSL compilation. MarkItDown in WSL via uv tool `~/.local/bin/markitdown`, not VM111.
§
User pushes Khatmine rearchitecture to origin/can; 'pull lagi' or 'livekan' authorizes routine WSL pull, build, deploy, live verification. AGY Telegram v0.0.10: Dual-Engine Non-ACP (hermes-gateway + agy-tg serve-socket + agy stream-json, 0% ACP; /agy off -> Hermes).
§
GitHub MCP device-flow login hanya di memori container; kredensial tidak disimpan ke file.
§
Sketchbook: nama diketik sekali, bukan STT. Topic Telegram menentukan proyek; sesi, compaction dan indeks otomatis.
§
Planning/nanya/protes ("nanti", "pikir gw", "kenapa") BUKAN perintah kerja: jawab dulu, JANGAN edit kode/build sebelum izin eksplisit/gas. Paket instruksi kerja eksplisit baru eksekusi tuntas sampai gerbang izin.
§
WSL SSH port 2222 rawan mati saat restart; fallback extract file: `pa-windows` + `wsl.exe -d Ubuntu -- base64 -w0 <f> | tr -d '\000\r\n' | base64 -d > dst` (skill ref: windows-relay-file-extraction).
