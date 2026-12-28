# GitHub Container Registry (GHCR) Authentication & PAT Scopes

## Overview
When containerizing applications and pushing images to GitHub Container Registry (`ghcr.io`), authentication via `docker login` and subsequent push operations can fail silently or with ambiguous permission errors if the Personal Access Token (PAT) does not have the exact expected scopes.

---

## 1. The "Login Succeeded but Push Denied" Trap

### Symptoms
- `docker login ghcr.io -u <username> --password-stdin` succeeds:
  ```text
  Login Succeeded
  ```
- Subsequent `docker push ghcr.io/<owner>/<repo>:<tag>` immediately fails on layer upload:
  ```text
  error from registry: permission_denied: The token provided does not match expected scopes.
  ```

### Root Cause
GitHub Container Registry (`ghcr.io`) belongs to **GitHub Packages**, which is decoupled from Git repository permissions.
- A **Fine-Grained PAT** generated for repository operations (e.g. `Contents: Read and Write`) does **NOT** grant package publishing rights by default.
- `docker login` accepts any syntactically valid GitHub credential that authenticates against GitHub's user identity. The authorization check for package creation and layer upload only happens when `docker push` starts transmitting layers.

---

## 2. Required Scopes by Token Type

### Classic Personal Access Token (Recommended for Registry Access)
Go to **GitHub Settings → Developer Settings → Personal access tokens → Tokens (classic)**:
- `write:packages`: Required to upload and publish container images to `ghcr.io`.
- `read:packages`: Automatically included with `write:packages`.
- `delete:packages`: Optional, required only if pruning old tags via API/CLI.
- `repo`: Required if publishing container images tied to private repositories.

### Fine-Grained Personal Access Token
Go to **Developer Settings → Personal access tokens → Fine-grained tokens**:
- Under **Account / Organization permissions**, enable **Packages** with **Read and Write** access.
- Note: Fine-grained tokens scoped strictly to "Selected repositories" without organization package grants will fail with `permission_denied`.

---

## 3. Safe Archiving Before Local Cleanup

When decommissioning or migrating container services from a host to reclaim disk space:
1. **Never delete local containers or images before registry push is verified**:
   Do not run `docker rm`, `docker rmi`, or `docker volume rm` until `docker push` exits `0` and the package is visible at `https://github.com/<owner>/<repo>/pkgs/container/<repo>`.
2. **Offline Fallback (Tarball Backup)**:
   If registry credentials lack push permissions or the network is restricted, archive the image locally first:
   ```bash
   docker save <image>:<tag> | gzip > /path/to/backup/image-backup-$(date +%Y%m%d).tar.gz
   ```
   Verify tarball integrity (`tar -tzf /path/to/backup/image-backup-*.tar.gz | head`) before any destructive cleanup.
