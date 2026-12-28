---
name: academic-report-writing
description: "Use for source-grounded student reports and revisions."
version: 1.0.0
author: "lustresense, ujangsense"
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [academic-writing, reports, markdown, student-work, source-grounding, editing]
    category: productivity
---

# Academic report writing from supplied materials

Use this skill when a user asks to turn lecture notes, a prior chat export, PDFs, links, or a rough assignment draft into a student-style report, summary, analysis, or Markdown document.

The goal is not to produce the most polished generic essay. The goal is a usable academic deliverable that follows the assignment, remains traceable to the supplied material, sounds like a student, and can survive a lecturer asking where a claim came from.

## Operating rules

1. Read every supplied source before drafting. For files, use `read_file`. For URLs, use `web_extract` or another appropriate web tool. Do not infer that an attachment failed merely because its name appeared without visible text.
2. Treat supplied lecture material, transcript, rubric, and assignment template as the primary authority. Use internet research only to fill gaps or validate a claim when the user asks for it.
3. Preserve the user's requested structure literally when they provide a previous document or a template. Do not replace it with a new professional report layout. Match section names, numbering style, heading depth, labels such as `Sumber`, and the order of sections unless a contradiction must be fixed.
4. Separate source fact from interpretation. If a classification is an inference, write it as an analysis rather than presenting it as an explicit fact from the source.
5. Keep the requested scope exact. If the user asks for two examples but wants six candidates to choose from, label all six as candidates and do not silently present all six as final selected answers.
6. Match the user's requested register. For this user, Indonesian should be natural, moderately academic, active, and readable. Avoid generic AI transitions, inflated claims, repetitive formulaic prose, and corporate language. When requested, do not use em dashes or colons in prose.
7. Respect physical constraints. For a one-page Word target, reduce prose before shrinking readability. Use compact tables only when they replace repetition. Report the approximate word count and state that actual pagination depends on font, margins, spacing, and table rendering.
8. Do not fabricate sources, dates, view counts, campaign results, or access to private drives. If a source is inaccessible, say so and either use a verifiable alternative or mark the claim as unverified.

## Recommended workflow

### 1. Extract the contract

Identify the deliverable, required sections, learning outcomes, number of examples, date or market constraints, source limits, style constraints, and whether the user wants a preview file.

### 2. Build a source ledger

Before writing, map each planned claim to one of:

- supplied material
- supplied link
- verified external source
- interpretation
- unresolved or excluded

Do not cite an external source merely because it appeared in a search result. Open or extract the source and check that it supports the exact claim.

### 3. Mirror the template

If the user's prior document looks like:

```md
I. Materi
II. Alat dan Bahan
III. Tugas
IV. Jawaban
V. Kesimpulan
Referensi
```

retain that order and use the same plain-label style. A prior chat's formatting is part of the specification, not background decoration.

### 4. Draft the material section

Explain only the concepts needed for the stated learning outcomes. A useful pattern is a short narrative definition followed by a compact table and one paragraph connecting the concepts. Do not turn lecture material into a detached textbook chapter.

### 5. Draft examples in two paragraphs

For each example, use:

- paragraph one: what the content or campaign does, using only verifiable details;
- paragraph two: why it fits the requested business model and how it maps to approach, destination, and strategy.

Avoid forcing every example into the same classification. If the available evidence only supports acquisition and organic, say that explicitly and explain where other categories would normally appear.

### 6. Research candidates carefully

For time-sensitive examples such as current Indonesian campaigns, prioritize direct campaign coverage, official brand/platform pages, and reputable industry publications. Confirm date, market, mechanism, and any stated result. Avoid using low-quality viral-video aggregators as evidence.

### 7. Conclusion and references

Write a general conclusion that synthesizes the requested comparison rather than repeating each example title. If the user says to leave references blank, leave a clearly marked empty reference section and do not sneak in an automatically generated bibliography.

### 8. Verify before reporting completion

Check mechanically:

- all required sections exist in the requested order;
- the requested number of examples or candidates is present;
- each example has a source label/link where required;
- learning outcomes are addressed;
- no forbidden punctuation or formatting remains;
- no unsupported claim is presented as fact;
- word count and approximate length are reported honestly;
- the file exists and contains the final structure.

For long documents, use a script to count headings, examples, forbidden characters, and words instead of relying on visual inspection.

## Failure patterns to avoid

- Replacing a user's template with nested Markdown headings because it looks cleaner.
- Saying an attachment or Drive folder was read without actually reading it.
- Calling a file final while it is still a draft, missing sections, or unverified.
- Treating platform names as proof of targeting method. The platform is not automatically the channel classification.
- Presenting an inferred demographic or behavioral classification as if the campaign source stated it.
- Claiming that all content is based on a small reference set when competitor names, dates, or metrics came from elsewhere.
- Overwriting a full file when a targeted patch is safer, unless a full rewrite is clearly requested.

## PENS LaTeX template workflow

When the user requests the PENS PA template, use the specified upstream repository `https://github.com/jhiven/buku-pa-pens-latex` as a template, verify its actual README and revision, and work in a separate WSL checkout via SSH. Preserve its `chapters/`, `config/`, `assets/`, `pages/`, `refs/` and document runners. Populate verified identity and source-grounded chapters, leave unwritten chapters explicitly blank, and remove or flag template example content. Put proposal figures in `assets/`, map them to PDF pages and citations, preserve original references, and reconcile tables and equations against the PDF. MarkItDown output is a draft, not proof of fidelity; check page coverage and figure placement. Build with the template's commands or equivalent LaTeX tools and report missing packages and failures honestly. Do not invent findings or BibTeX entries.

## PENS proposal visual quality checks

Compare against the owner's original PDF, not just the converted text. For a printed two-sided book, each new chapter begins on the next odd-numbered right-hand page; if the next page is even, insert exactly one blank page reading “Halaman ini sengaja dikosongkan”. If the next page is already odd, do not add a blank page. Verify displayed folios and rendered pages; do not confuse physical page side with page number. Center table header text vertically; tables must remain whole on a single page. Keep figures with prose when possible without making labels unreadable. LaTeX longtable permits page breaks; use an unbreakable table/tabular when content fits, and inspect any scaled table for legibility. Use centered minipage headers, adjust column widths and check for overlap. Render representative original and output pages, visually inspect each table and figure legibility, check caption/figure correspondence and page overflow, then recompile after revisions. A successful build or text-token comparison alone is not visual proof. If source tables cannot fit legibly, report the trade-off rather than claiming compliance. The current tested migration method uses tabular inside adjustbox with centered minipage headers; inspect the result before accepting it.

## Related guidance

For sentence-level anti-AI editing, load the `humanizer` skill as well. This skill governs assignment structure, source discipline, and deliverable verification; `humanizer` governs prose-level pattern removal. Session-specific digital-marketing lessons are in `references/digital-marketing-template-migration.md`.
