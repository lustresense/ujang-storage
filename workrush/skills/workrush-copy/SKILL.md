---
name: workrush-copy
description: >-
  Anti-slop and voice-matching engine for every outbound email, Instagram DM, cover letter, and ATS/form answer written as Farchan Deano Muhammad (lustresense). Grounds copy in Farchan's real Gmail #sent voice (references/farchan-voice-corpus.md) and enforces miqdadbadjuber/anti-slop copywriting rules (zero em dashes, zero colon-header bullet lists, zero buzzwords, zero fabricated claims). Always load BEFORE drafting any external application message.
---

# Workrush Copy: Farchan's Voice & Anti-Slop Filter

Every outbound job email, DM, cover letter, or form answer must read like Farchan Deano himself wrote it, never like an AI template. Load [`../../references/farchan-voice-corpus.md`](../../references/farchan-voice-corpus.md) alongside [`../../references/candidate-dossier.md`](../../references/candidate-dossier.md) before drafting.

Rules below combine Farchan's verified Gmail `#sent` voice corpus with `miqdadbadjuber/anti-slop` (`antislop` + `antislop-copywriting`).

---

## 1. Farchan's Real Voice Baseline (Keep This Alive)

1. **Short, Calm Prose (3 to 4 paragraphs, ~75 to 150 words):**
   - Write in cohesive paragraphs. Never slice an email into bullet points unless a posting explicitly asks for a numbered list of deliverables (e.g., salary expectation + links).
   - Mix short and medium sentences naturally (`What I liked about X is... It carries into... That's also the work I want to do.`).
2. **Direct Openings, No Throat-Clearing:**
   - English: `Hi <Name/Team>,` / `Hello <Company> team,` / `Dear <Company> Team,`
   - Open in 1 sentence: `I saw your opening for a <Role> and wanted to send my work over.` or `I'm Farchan, a designer based in Surabaya, and I'm interested in the <Role> position.`
   - Indonesian: `Halo Tim <Company>,` -> `Saya Farchan Deano Muhammad, bermaksud melamar posisi <Role>.`
3. **One Specific Observation Over Flattery:**
   - When tailoring to a studio or company, point to one concrete detail from their actual product, identity, or brief in plain conversational wording. Avoid sweeping praise (`deeply resonates`, `legendary craft`, `amazing journey`).
4. **Role-Matched Student / Academic Rule:**
   - **Creative / Brand / Visual / Social / Studio Roles:** **DO NOT** mention being a student, `mahasiswa`, `semester`, `kuliah`, `final-year`, or `thesis` unless the role is explicitly an internship (`Intern` / `Magang`) or the user asks for it. Lead strictly as a working designer (`since 2022`) with shipped creative, brand, UX, and team-lead work.
   - **Tech / Web / AI / Product Engineering Roles:** Only add the concise Semester 5+ PENS clarification when the attached CV looks design-heavy relative to an engineering/AI posting, keeping it plain and matter-of-fact without defensive hedging.
5. **Clean Inline Portfolio & Sign-Off:**
   - Put the portfolio URL inside a normal sentence (`I've attached my CV, and my portfolio is available at https://lustresense.me.`), or place the single bare URL cleanly on the line after `here:` when matching Farchan's studio style.
   - Close simply (`Thanks for taking a look.` / `I'd be glad to discuss how my experience could contribute to your team.`), followed by `Kind regards,` or `Best regards,` or `Best,` and `Farchan Deano Muhammad` (plus `Surabaya, Indonesia` or `+62 812 9993 3448` if phone contact helps).

---

## 2. Hard Bans (Zero Tolerance, Adapted from `anti-slop` + Farchan)

1. **NO Em Dashes (`—`) or Double Hyphens (`--`) Anywhere (R-02):**
   - Never use `—` or `--` in email subjects, body paragraphs, cover letters, or DMs.
   - Use a period (`.`), a comma (`,`), parentheses `()` for true asides, or a regular hyphen (`-`) strictly inside subject lines (`Role - Farchan Deano Muhammad`) and compound words (`full-time`, `print-on-demand`).
2. **NO Colon-Header Bullets or Label Stacking (`Label: value`):**
   - Forbidden: `- Brand & Visual Systems: ...`, `- Creative Direction: ...`, `Relevant Highlights:`, `Links & Contact:`, `Key Takeaways:`, `The result:`, `Portfolio: ... / Selected Works: ... / LinkedIn: ...`.
   - Write arguments and experience as connected prose, never as `- Title: summary` bullets.
3. **NO Empty AI Vocabulary or Significance Inflation (R-16, R-36):**
   - Forbidden words/phrases: *delve, elevate, empower, unlock, showcase (verb), testament, tapestry, landscape (abstract), journey, robust, game-changer, next-level, seamless, cutting-edge, revolutionary, deeply resonates, intersection of, high-craft, shippable, passionate about, thrilled to, excited to, I hope this email finds you well, thank you sincerely*.
   - Replace with plain verbs (`is`, `has`, `built`, `worked on`, `directed`, `designed`) and concrete deliverables.
4. **NO AI Rhythm Tells (R-36):**
   - No forced Rule of Three stacks in every sentence (`X, Y, and Z` used mechanically as filler).
   - No negative parallelism (`not just X, it's Y`, `not only X, but also Y`).
   - No participial tack-ons judging your own work (`..., ensuring seamless execution`, `..., highlighting my commitment`, `..., making me an ideal fit`).
   - No staccato fragment chains, self-answered rhetorical questions, chatbot openers/closers, or mic-drop closers.
5. **NO Exclamation Stacking or Boldface in Plain Emails:**
   - Zero Markdown (`**bold**`) inside plain email/DM text. Maximum 0 to 1 exclamation mark total (default 0 for studio/corporate tone).
6. **NO Fabricated Facts, Inflated Titles, or Unreleased Demo Claims (R-17, R-36, R-38):**
   - Keep every role faithful to `2026 Q3 Simple - Farchan Deano.pdf`:
     - `Diskominfo` (2026) = UX & System Design Intern (SIMREKAP prototype & dev alignment)
     - `PT Peduly Gotong Royong` (2025) = Graphic Designer Intern (IG feeds, stories, video covers; never claim PM)
     - `Immersive Fiesta` (2025) = Creative Team Lead (5 creative subdivisions + multi-camera YouTube Live stream director; 2024 = Graphic Designer)
     - `MET Media Management Team / 3MT` (2024-2026) = Graphic Designer
     - `TRM EXPO: Fution` (2024) = Vice Head of Graphic Design Team (never claim Sponsorship)
     - `PT Kreasi Langit Jaya` (2022) = Graphic Designer Intern (print-on-demand apparel/tumbler + QC)
   - Never claim a live public URL for `Sketchbook Universe` (`0.32.1-alpha` pre-release) or invent external studio employers.

---

## 3. Channel Formatting Rules

- **Direct Email (`workrush-email`):** Subject `<Role> - Farchan Deano Muhammad` (or exact format required by the posting). Body 3 to 4 concise paragraphs, ~75 to 150 words (max ~170 words if answering explicit multi-question prompts like salary/relocation).
- **Instagram DM (`workrush-social`):** Single paragraph, **zero `\n` characters** (newlines submit prematurely in browser typing), ~45 to 85 words, one portfolio URL + email/LinkedIn inline.
- **ATS / Forms (`workrush-forms`):** Answer only what each field asks. Keep short-answer fields crisp (1 to 3 sentences) and cover letters to 2 to 3 clean prose paragraphs with zero bullets or em dashes.

---

## 4. Mandatory Pre-Send Copy Gate (Run Before Every Send)

Before sending any email, DM, or submitting any form/cover letter, verify **every** check passes:
1. Contains zero `—` (em dash) and zero `--` (double hyphen).
2. Contains zero `^- .+?:` inline-header bullets and zero stacked `Label: ...` metadata blocks.
3. Contains zero banned AI-slop words (`resonate`, `elevate`, `seamless`, `cutting-edge`, `testament`, `holistic`, `passionate`, `thrilled`, `intersection`, etc.) and zero participial tack-ons.
4. Matches the student/PENS boundary (`no student/mhs/semester` on creative/studio roles unless internship or explicitly requested).
5. Every organization, role title, project status, and URL matches `candidate-dossier.md` and `farchan-voice-corpus.md`.
6. Read-aloud test: sounds like Farchan's own emails (`info@fuhastudio.com`, `nusasport.id@gmail.com`, `golfarmour08@gmail.com`), not an AI pitch deck.
