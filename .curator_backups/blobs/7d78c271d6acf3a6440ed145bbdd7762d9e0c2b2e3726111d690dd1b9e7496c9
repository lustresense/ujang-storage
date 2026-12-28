# Bulk history rewrite & force-publish verification

Dipakai saat rewrite history massal (mis. ganti author semua commit lama) lalu push paksa ke GitHub.

## Workflow terbukti (session: author rewrite 6 repo, 2026-11-17)

1. **Backup mirror per repo sebelum apa pun:** `git clone --mirror <gh-url> ~/projects/backups/pre-rewrite-<date>/<repo>.git`.
2. **Work clone** dari mirror; set identitas lokal dulu (`git config user.name/user.email`) sebelum commit baru.
3. **Jebakan push:** work clone yang di-clone dari mirror lokal punya `origin` = path lokal → `git push` "sukses" tapi mendarat di mirror, GitHub tidak tersentuh. Re-push melapor "up-to-date" (karena mirror memang sudah update) → kelihatan sudah padahal belum. **Selalu push ke URL eksplisit:** `git push --force <github-url> <ref>:<ref>` atau `git remote set-url origin <github-url>` dulu.
4. **Verifikasi pakai raw `git ls-remote <github-url>`** — wajib nunjuk tip hasil rewrite. `gh` CLI / GitHub MCP bisa balikin SHA stale (MCP `list_commits` masih nunjuk commit lama menit setelah force-push sukses). API/MCP = cache; ls-remote = kebenaran.
5. **Resync checkout lokal:** `git fetch --prune && git reset --hard origin/<branch>` (file untracked ikut utuh).
6. **Clone lain** (host/pc/connector): lapor mereka harus `fetch + reset --hard` atau re-clone; **jangan pernah force-push dari clone lama** — bisa ngebalikin hasil rewrite. Semua SHA commit lama berubah → link commit lama mati.
7. Setelah rewrite terpasang, push polos yang non-FF `rejected` = normal, bukan error — paksa lagi atau abaikan.

## Pitfalls

- Verifikasi via MCP/gh API setelah force-push = bisa cache. Buktikan dengan `git ls-remote` raw.
- `origin` work clone bisa menunjuk backup lokal (hasil clone dari mirror) — "push sukses" ≠ GitHub berubah.
- Repo private aman di-rewrite; repo public: sebutkan konsekuensi (SHA berubah, re-clone) sebelum push.
