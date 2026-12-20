# Git Archive Packaging & Messaging Delivery

Procedures for creating clean branch/commit zip archives from local or remote Git repositories and handling platform upload limits (e.g. Telegram 50 MB bot cap).

## Workflow

1. **Verify Ref & Provenance First**:
   - Confirm target branch/tag/commit SHA (`git rev-parse <ref>`).
   - If working on a remote host (WSL via SSH), run the archive command directly on the host to avoid transferring uncompressed trees across SSH.

2. **Generate Full Byte-Identical Archive**:
   - Use `git archive` to ensure zero untracked/dirty artifacts (`node_modules`, `.next`, cache, local `.env`) leak into the export:
     ```bash
     git archive --format=zip --prefix=<project-name>/ <ref> -o /tmp/<project>-full.zip
     ```
   - Check file size: `ls -lh /tmp/<project>-full.zip`.
   - Store full archive on disk and cite exact absolute paths on both WSL and VM.

3. **Handle Messaging Platform File Size Limits (Telegram 50 MB)**:
   - Telegram Bot API enforces a strict 50 MB limit for bot document uploads (`sendDocument` / `MEDIA:`).
   - If the full archive exceeds 50 MB (often due to historical test recordings `*.webm`/`*.mp4`, research bundles `*.pdf`, or model binaries), do NOT attempt to upload it directly via `MEDIA:` — Telegram will reject it with HTTP 400 (`Bad Request: file is too big`).
   - **Dual-Artifact Delivery Pattern**:
     a. **Full Archive on Disk**: Keep the full archive (e.g. 600 MB+) on host disk for desktop access.
     b. **Code-Only Archive for Chat (< 50 MB)**: Generate a lightweight archive using git pathspec exclusions:
        ```bash
        git archive --format=zip --prefix=<project-name>/ <ref> \
          ":(exclude)*.webm" ":(exclude)*.mp4" ":(exclude)*.pdf" ":(exclude)*.docx" ":(exclude)*.gif" \
          ":(exclude)docs/evidence/*" \
          -o /tmp/<project>-code.zip
        ```
     c. Verify code archive is under 50 MB (`ls -lh`), transfer to VM cache, and attach via `MEDIA:/path/to/<project>-code.zip`.
     d. In the response, clearly distinguish the two artifacts: provide the chat-downloadable code ZIP and cite the exact file paths for the full archive.
