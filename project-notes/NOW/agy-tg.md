# NOW — agy-tg

## Status Operasional (2026-12-14)
- **Status:** Bundel Windows native & cross-platform `v0.0.16` selesai dan terverifikasi penuh (`0% ACP`, `0% SQLite`, `state.json` atomik, Auto-ON boot/logon, Thread = Folder Project, UI inline buttons + shortcut `/new`/`/cd`/`/menu`, live reasoning + tombol Stop). Layanan live VM111 (`agy-tg.service` `v0.0.12` + `hermes-gateway.service`) tetap `active` tanpa disentuh.
- **Versi:** `0.0.16` (`CHANGELOG.md` mulai `0.0.1`).
- **Artefak:**
  - Bundel zip laptop mandiri: `~/.hermes/cache/agy-tg-laptop-v0.0.16.zip` (`9.4M` / `9,849,571 bytes`, `7` file: `.env.example`, `README_FOR_AGY.md`, `install-linux.sh`, `install-windows.ps1`, dan `bin/`).
  - Binaries repo: `~/.hermes/agy-tg/bin/{agy-tg-linux-amd64 (7.6M), agy-tg-windows-amd64.exe (7.8M), agy-tg-darwin-arm64 (7.2M)}`.

## Bukti Verifikasi Terbaru (`v0.0.16`)
- **VM111:** `go vet` (`linux`, `windows/amd64`, `darwin/arm64`, `-tags smoke`) PASS; `go test -count=1 -race -cover ./...` **11/11 package PASS**.
- **WSL2 (`Ubuntu` via `pa-windows`):** 10/10 `internal/*.test` (`config`, `cron`, `fallback`, `hook`, `redact`, `router`, `socket`, `state`, `streamcli`, `telegram`) PASS; `install-linux.sh --no-service` + `serve.lock` contention PASS (`agy-tg.test` tidak dijalankan karena `go` tidak ada di WSL2).
- **Windows Native (`pa-windows`, user `USER 06`):** `config`, `state`, `redact`, `fallback`, `hook`, `telegram` PASS; `streamcli` (`TestArgs`, `TestParseLine`, `TestWindowsCmdStreamJSONAndKillTree` `0.09s`) PASS; `router` (`TestClassifyModelsAndCommands`) PASS; `install-windows.ps1 -NoAutostart` + `.env` non-BOM (`54 45 4C`) + `LockFileEx` duplicate `serve` exit `1` PASS (`cron.test.exe` masih khusus fixture `/bin/bash` Linux; stream-json diuji pakai mock karena `agy` belum terpasang di `pa-windows`). Semua temp uji WSL2 & Windows bersih dihapus.

## Next Step
- Owner tinggal kasih `~/.hermes/cache/agy-tg-laptop-v0.0.16.zip` + token bot Telegram baru ke AGY di laptop Windows untuk di-install mandiri.
