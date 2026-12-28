---
name: laporan-generator-deploy
description: Deploy and maintain laporan-generator project from GitHub.
version: 1.0.0
author: Ujang (Farchan Deano)
license: MIT
metadata:
  hermes:
    tags: [github, deploy, maintenance, laporan]
    related_skills: []
---

# Laporan Generator Deployment & Maintenance Skill

## When to Use
- User asks to deploy, update, or troubleshoot `laporan-generator` project.
- Context involves `https://github.com/muadzhdz/laporan-generator.git`.
- User needs automated inspection of repo state, build process, or deployment for semester progress.

## Project Context
- **Repo:** `https://github.com/muadzhdz/laporan-generator.git`
- **Stack:** Pandoc 3.x, Typst 0.15+, ImageMagick 7.0+, Bash.
- **Build Tools:** Docker Compose, Makefile, Nix Flake.
- **Goal:** Automate semester progress report generation (Markdown → PDF/DOCX).

## Standard Workflow
1. **Clone/Inspect Repo:**
   ```bash
   git clone https://github.com/muadzhdz/laporan-generator.git ~/codes/laporan-generator
   cd ~/codes/laporan-generator
   ```
2. **Setup Environment (Choose One):**
   - **Docker (Recommended):** `docker compose run --rm laporan-generator`
   - **Nix:** `nix develop` then `./laporan build`
   - **Manual:** Install Pandoc, Typst, ImageMagick; then `./build.sh`
3. **AI Content Generation:** Use `prompt.md` with AGY/AI Agent to generate `chapters/bab*.md`, `metadata.yml`, and `references.bib`.
4. **Build PDF:** `./laporan build` or `make build`.
5. **Verify:** Check `Laporan.pdf` output.

## Maintenance Tasks
- **Update Code:** `git pull origin main`
- **Update Dependencies:** Re-install deps after pull.
- **Troubleshooting:** Check logs, ports, and permissions.

## AGY Instructions
- Always inspect current state (`git status`, `ls -la`) before acting.
- Do not destroy data unless explicitly instructed.
- Report final status (UP/DOWN, errors) clearly.
- If stack is unclear, inspect key files first.