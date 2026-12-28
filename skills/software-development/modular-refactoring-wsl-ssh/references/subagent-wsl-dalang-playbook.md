# Subagent WSL Delegation & Dalang Guard Playbook

Pola penting yang dipelajari saat mendelegasikan tugas implementasi kode di WSL PC ke Hermes subagent di bawah supervisi plugin Dalang:

## 1. Remote File Mutation Barrier (VM vs WSL)
- **Local Tools Trap:** Hermes local file tools (`patch`, `write_file`, `read_file`, `search_files`) HANYA dieksekusi di filesystem lokal VM111 (`/home/agentops/`).
- Subagent `delegate_task` sering mencoba memanggil `patch(path='/home/user_06/...')`. Tool akan gagal dengan `Failed to read file` atau mencoba membuat path lokal di VM yang memicu pelanggaran Dalang `scope_write`.
- **Aturan Tegas untuk Subagent:**
  Semua manipulasi file di WSL PC WAJIB dilakukan via perintah terminal SSH:
  - Baca: `ssh ... 'cat path'` atau `python3 -c "with open(...): ..."`
  - Edit: Tulis via skrip Python inline atau heredoc bash (`cat << 'EOF' > path ... EOF`).
  - Jangan biarkan subagent memanggil `patch` atau `write_file` lokal untuk path `/home/user_06/...`.

## 2. Rahasia SSH & Guard Dalang (hard_limits)
- Dalang memiliki aturan ketat `hard_limits` yang memantau akses ke file rahasia/kunci privat (`id_ed25519`, `.env`).
- Perintah yang mencoba membaca atau mencetak kunci privat (seperti `cat ~/.ssh/id_ed25519_ujang_wsl` atau mengutip isi kunci) akan otomatis diblokir Dalang (`[dalang:hard_limits] Diblokir dalang: membaca/menyalin berkas secret (id_ed25519)`).
- Path kunci hanya boleh digunakan sebagai parameter `-i ~/.ssh/id_ed25519_ujang_wsl` pada command SSH, tanpa pernah dibuka atau dibaca isinya.

## 3. Isolasi Worktree untuk Live Demo
- Jika branch `claude-monorepo` sedang aktif disajikan oleh systemd service (misal `sketchbook-dev.service` di port 5555 untuk tunnel `dev.momominum.tech`), JANGAN mengedit folder yang sedang disajikan langsung.
- Gunakan `git worktree add -b <nama-branch-ujang> <path-worktree-baru> <base-sha>` untuk membuat direktori kerja terpisah.
- Hasil modifikasi di worktree baru terisolasi 100% sehingga live demo publik tidak mengalami crash atau perubahan tak terduga selama bimbingan/presentasi.
