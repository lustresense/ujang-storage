---
name: dataset-provenance-equivalence-research
description: "Use when proving dataset provenance or exact equivalence."
version: 1.0.0
author: Hermes Curator
license: MIT
metadata:
  hermes:
    tags: [dataset, provenance, exact-match, licensing, research, reproducibility]
    related_skills: [research-quality-gates, grounded-citations, wsl-ssh-project-inspection]
---

# Dataset provenance and equivalence research

Use this workflow for source discovery, digital-asset provenance, and exact-match/reacquisition research. The output must distinguish technical identity, semantic equivalence, functional similarity, and legal permission.

## Operating principles

- Treat prior assistant reports, subagent summaries, filenames, and user-provided candidate lists as leads, not proof.
- Identify the exact target path, host, owner, filesystem, and current accessibility before analysis. Do not confuse a VM research copy, WSL checkout, build artifact, and original dataset. If the requested canonical path is unavailable, clearly scope findings to the accessible copy; never silently substitute it.
- Keep target and existing repository read-only. Put all scripts, caches, manifests, logs, samples, and reports in a new output directory outside the target and repository. For SQLite, use `mode=ro` and `PRAGMA query_only=ON`. Parse SVG/XML without rendering or fetching external resources unless an isolated safe renderer is deliberately configured.
- Avoid spawning repeated status-check agents. Delegate genuinely independent reasoning/workstreams; keep mechanical inventory in one reproducible script, and verify its output directly.
- If a tool blocks an operation for approval, stop that exact action, report the blocker, and wait for approval. Do not retry the same outcome through altered wording, a different tool, or a subagent.

## Staged blind research

When the user requests blind discovery before revealing candidates:

1. Discover and verify the target location using the narrowest permitted path search. Record a before snapshot: file count, exact bytes, hashes, symlinks, repo status/HEAD if applicable, and timestamp.
2. Build a deterministic inventory/fingerprint manifest from local evidence first. Record schema, formats, dimensions, identifiers, licenses/provenance clues, and distinctive naming/geometry signatures.
3. Derive web queries from those intrinsic fingerprints. Log exact query, timestamp, platform, language, reason, results, and source class.
4. Before examining any later-seeded candidate list, write a discovery freeze containing the search log reference, shortlist, ranking rationale, and timestamp. Compute and record SHA-256 of the freeze. Preserve it unchanged.
5. Only after the freeze hash is verified may a second-stage seeded challenge begin. Keep `BLIND_DISCOVERED` and `EXTERNALLY_SEEDED` candidates separate and report overlap explicitly.
6. If seeded candidates or their distinctive names were disclosed before the freeze, mark blind discovery contaminated. Do not fabricate a pre-disclosure baseline or retroactively call a candidate independently discovered. Continue useful comparison as `POST_DISCLOSURE`, with that limitation prominent. If the requested gate requires a truly blind freeze, stop that gated stage rather than pretending it passed.

## Reproducible baseline

For every regular file, record relative path, extension, byte size, mtime UTC, magic/MIME, SHA-256, parse/decode status, and safe metadata. Record zero-byte files, duplicate hashes, malformed names, sequence gaps, symlinks, and read errors. Avoid printing full copyrighted texts or private values.

- PNG: distinguish signature/IHDR from full decode, decoded-pixel hash, and visual similarity. Never claim all images valid when only headers were checked.
- SVG: count viewBoxes/path/image elements; inspect DTD/entities, script, event handlers, `foreignObject`, JS URLs, external references, and CSS imports statically. A safe parse is not a safe browser rendering result.
- JSON/CSV: strict parse, duplicate-key detection, schemas, key coverage, duplicates, encoding, and cross-reference relationships.
- SQLite: schema/DDL, integrity check, declared and manual foreign-key joins, uniqueness/ranges, NULL/empty distribution, translation/edition labels, asset refs. `integrity_check=ok` is structural only, not semantic correctness.
- Capture before/after hashes and counts. If any change appears, report it and stop operations that could affect target; do not silently undo it.

## Equivalence classes

Label each component independently:

- `E0 BYTE_IDENTICAL`: same SHA-256 for every unit in the declared comparison scope.
- `E1 CONTENT_IDENTICAL_AFTER_DOCUMENTED_NORMALIZATION`: same logical content under an explicit canonicalization; never normalize away editorial, textual, edition, or geometry differences.
- `E2 VISUAL_OR_GEOMETRY_EQUIVALENT`: defined renderer/transform/tolerance and measured metrics; explicitly not byte-identical.
- `E3 PARTIAL_OR_ALTERNATIVE`: subset, different encoding/model, or useful replacement.
- `UNKNOWN`, `NOT_TESTED`, `NO_MATCH`, `NOT_LEGAL_TO_REUSE`: valid outcomes.

For every comparison state `compared / matching / mismatching / untested`, total units, normalization, sample selection, tool/version, and evidence. A sample can establish only sample results. Exhaustive corpus equivalence requires every relevant unit or a verifiable immutable manifest that covers every unit.

For images, compare byte hashes first; for different encodings, use decoded pixels only when dimensions, color profile, orientation, and renderer settings are controlled. For SVG geometry, transform coordinates only from justified shared anchors and report residuals; don't fit arbitrary transforms. BBoxes are not equivalent to polygons or word-level hotspots.

## Rights and provenance

Trace each asset chain separately: rights holder → official source/release/version → derived package or transformation → target file. Check artwork, metadata/polygons, text, translation, tafsir, font, and audio separately. A repository wrapper license cannot grant rights to third-party artwork. Public access or successful download is not a redistribution grant. Record exact URLs and access timestamps, rights scope, commercial use, app bundling, offline cache, modifications, standalone redistribution, attribution, and unresolved conditions.

When official terms only cover a named publisher edition, do not apply them to rehosted or transformed assets until identity and provenance are demonstrated. If chain of title is incomplete, mark `UNCLEAR_NOT_VERIFIED` and hold production distribution pending permission or replacement.

## Deliverables and final review

Write actual files outside source: target discovery, inventory, fingerprints, search log, freeze/hash, source matrix, match ledger, rights analysis, blockers, read-only attestation, and evidence index. Keep candidate-origin class explicit. Verify output files exist and hashes correspond to the index. The final answer must state target path actually inspected, output path, freeze/hash and any contamination, exact comparison denominators, license status, before/after read-only evidence, and blockers. Never say “no exact source exists” without describing search scope; prefer “not proven among candidates searched.”

## Failure modes

- Spawning many status-check agents while the inventory remains undone.
- Treating an inaccessible canonical path as if an earlier local copy were the same target.
- Claiming blind discovery after candidate disclosure.
- Creating a placeholder freeze to satisfy a gate.
- Calling equal page/verse counts or similar viewBox “identical.”
- Treating parse/integrity checks as content truth or rights clearance.
- Reporting task/subagent completion without verifying actual output artifacts.