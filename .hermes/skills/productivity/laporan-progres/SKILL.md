---
name: laporan-progres
description: Generate and update LaTeX progress reports.
version: 1.0.0
author: Ujang (Farchan Deano)
license: MIT
metadata:
  hermes:
    tags: [latex, report, academic]
    related_skills: [docx, pdf]
---

# Laporan Progres Skill

## When to Use
- User asks to generate or update a progress report for their Sarjana Terapan project.
- Context involves creating a structured academic document in LaTeX format.

## Project Context
- **Structure:** Based on "Panduan Progres PA Sarjana Terapan A4".
- **Format:** Markdown (.md).
- **Goal:** Create a structured academic progress report ready for review or conversion.

## Standard Workflow

### 1. Initial Generation (First Time)
If no report files exist in the workspace:
1.  **Inspect Project State:** Read current codebase, documentation, and recent commits.
2.  **Create Structure:** Generate a `Laporan-Progres.md` file with chapters: BAB 1-5, Daftar Pustaka, Lampiran.
3.  **Fill Content:** Populate sections with technical details from the project using formal Indonesian.

### 2. Incremental Update (Subsequent Times)
If report files already exist:
1.  **Identify Changes:** Check new features/fixes since last report.
2.  **Update Specific Sections:** Modify only relevant chapters. Do not rewrite unchanged sections.

## AGY Instructions
-   Check for existing report files first.
-   If creating, ensure all mandatory sections are present in Markdown format.
-   If updating, be precise about changes based on recent activity.
-   Save final file as `Laporan-Progres.md`.