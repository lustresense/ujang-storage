---
name: workrush-hunt
description: >-
  Job discovery, specific-link scraping, and deep eligibility auditing for Farchan Deano (run by Dadang on Linux InstaBox VM) across Indonesian and international remote/WFH/part-time and Surabaya/Sidoarjo roles (AI, Web Dev FE/BE/Full-Stack, UI/UX & Product, Graphic/Brand Design, Project Manager in creative & tech). Enforces specific job URLs (never vague overviews), deduplicates against application-history.md, and builds detailed apply guides.
---

# Workrush Hunt — Job Discovery & Deep Apply Auditing (Dadang / Linux)

Use this skill when Farchan asks **Dadang** to find open jobs, expand a job list into a detailed apply guide, or triage a mixed feed of links/posts before applying.

## 1. Target Search Scope

- **Primary Tracks:**
  1. **AI & Automation:** AI Trainer / Eval / Benchmark (Indonesian/EN), Applied AI Builder, AI Automation, HCI/AI Prototyper.
  2. **Web Development:** Frontend, Full-Stack, Interactive Web / Creative Developer, Web Design/Dev.
  3. **UI/UX & Product Design:** Product Designer, UI/UX Designer, Design Engineer, System Designer.
  4. **Graphic & Brand Design:** Graphic Designer, Brand Designer, Visual Designer, Social Media Designer, Content Creator.
  5. **Project Management & Creative Leadership:** Project Manager, Project Coordinator, Creative Team Lead (tech & creative agencies).
- **Work Mode Priority:** Remote / WFH / Work From Anywhere (Indonesia & International) — Part-Time, Freelance, Contract, Paid Internship, or flexible Full-Time — plus Surabaya / Sidoarjo hybrid/onsite.
- **Exclude Early:** Strictly onsite outside East Java (e.g., Jakarta/Tangerang/Jambi WFO, India/US/Manila/Bangkok onsite), expired deadlines, or unrelated fields (barista, warehouse, GA).

## 2. Hard Quality Rules (Zero Overview Junk)

1. **Specific Job URLs Only:** NEVER deliver generic job-board homepages, search-result listing URLs, or high-level summaries. Every single item MUST have a **direct, specific job posting URL** (or exact verified Instagram post URL + target email/form).
2. **Pre-Dedup Against History:** Read `workrush/references/application-history.md` before finalizing candidates so previously submitted roles/emails are flagged as already applied instead of wasted slots.
3. **Two-Stage Deliverable Format:**
   - **Stage 1 (Verified Catalog):** Grouped cleanly by region (**Indonesia** vs **International**) and track (`AI/Web`, `UI/UX`, `Graphic/Brand`, `PM`), listing Role, Company, Work Mode/Type, Specific URL, Apply Channel, and Eligibility Check.
   - **Stage 2 (Deep Apply Guide):** Fetch every specific URL via clean HTTP fetch/search and extract:
     - Full role scope & key requirements
     - Work mode, location, compensation/rate (if published), deadline
     - Exact submission channel (Direct Email + required Subject format, ATS platform name, Google/Larksuite/Zoho Form fields, or IG comment/DM trigger)
     - Blockers detected up front (Cloudflare Turnstile, reCAPTCHA, email verification, daily rate limits, missing DOB/TTL)
     - Tailored copy/template mapped from `workrush-persona` and filtered through [`../workrush-copy/SKILL.md`](../workrush-copy/SKILL.md) (matching Farchan's natural `#sent` prose, zero AI slop)

## 3. Linux Output & Handoff (Dadang)

- Save Markdown apply guides in the Linux workspace (e.g. `~/workrush/history/` or current project folder) and send a concise summary to Farchan on Telegram.
- If Farchan wants automated browser submission (`"sekalian apply-in"`), remind him that Layer 2 browser/Helium execution runs on his Windows PC (`E:\AI Skills & Tools\workrush`), and hand over the ready-to-use verified URLs + copy templates.
