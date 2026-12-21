---
name: workrush-hunt
description: >-
  Job discovery, specific-link scraping, and deep eligibility auditing for Farchan Deano across Indonesian and international remote/WFH/part-time and Surabaya/Sidoarjo roles (AI, Web Dev FE/BE/Full-Stack, UI/UX & Product, Graphic/Brand Design, Project Manager in creative & tech). Enforces specific job URLs (never vague overviews), deduplicates against ~/workrush/references/application-history.md, and builds detailed apply guides before execution.
---

# Workrush Hunt — Job Discovery & Deep Apply Auditing (Linux InstaBox)

Use this skill when Farchan asks to find open jobs, expand a job list into a detailed apply guide, or triage a mixed feed of links/posts before applying.

## 1. Target Search Scope

- **Primary Tracks:**
  1. **AI & Automation:** AI Trainer / Eval / Benchmark (ID/EN), Applied AI Builder, AI Automation, HCI/AI Prototyper.
  2. **Web Development:** Frontend, Full-Stack, Interactive Web / Creative Developer.
  3. **UI/UX & Product Design:** Product Designer, UI/UX Designer, Design Engineer, System Designer.
  4. **Graphic & Brand Design:** Graphic Designer, Brand Designer, Visual Designer, Social Media Designer, Content Creator.
  5. **Project Management & Creative Leadership:** Project Manager, Project Coordinator, Creative Team Lead.
- **Work Mode Priority:** Remote / WFH / WFA (Indonesia & International) — Part-Time, Freelance, Contract, Paid Internship, or flexible Full-Time — plus Surabaya / Sidoarjo hybrid/onsite.
- **Exclude Early:** Strictly onsite outside East Java, expired deadlines, or unrelated fields.

## 2. Hard Quality Rules

1. **Specific Job URLs Only:** NEVER deliver generic job-board homepages or search-result listing URLs. Every item MUST have a direct, specific job posting URL (or exact IG post URL + email/form).
2. **Pre-Dedup Against History:** Read `~/workrush/references/application-history.md` before finalizing candidates so previously submitted roles/emails are flagged as duplicates.
3. **Two-Stage Deliverable Format:**
   - **Stage 1 (Verified Catalog):** Grouped by region (**Indonesia** vs **International**) and track, listing Role, Company, Work Mode/Type, Specific URL, Apply Channel, and Eligibility Check.
   - **Stage 2 (Deep Apply Guide):** Extract full scope, compensation/deadline (if published), exact submission channel/subject format, blockers (Turnstile/reCAPTCHA/DOB/TTL), and tailored copy filtered through `workrush-copy`.

## 3. Output Locations (Linux InstaBox)

- Save Markdown reports to `~/workrush/history/` (e.g., `~/workrush/history/Laporan-Loker-YYYY-MM-DD.md`) and optionally mirror follow-up tasks into Notion via Deden's Notion skills.
- Until Layer 2 browser/Gmail execution is ported to Linux, output ready-to-send subject lines, bodies, and direct apply links so Farchan can send immediately.
