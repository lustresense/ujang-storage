# Spec Delivery & Multi-Screenshot Mandates

Guidelines for identifying, locating, and delivering comprehensive visual specification documents and multi-screenshot audit files.

## 1. True Specification vs. Execution Mandate Stubs
In projects involving intensive visual/optical feedback from the Owner (e.g. 20+ screenshots across multiple testing sessions):
- **Execution Mandate Stubs (`~/.hermes/mandates/<name>.md`):** High-level task checklists (typically 15-30 lines) defining goals, dependencies, base commit, and done criteria for Dalang or worker dispatch.
- **Compiled Optical Specifications (`~/.hermes/plans/REVISI-*.md` or repo `docs/plan/`):** Full, multi-page documents (400+ lines) capturing transcribed screenshot inventories, UX defects per screen, continuous spatial transitions, timing calibrations, and strict intent-gating rules.
- **Master Prompts / BigPrompts (`BIGPROMPT-*.md` or `pa-*-mandat.md`):** Comprehensive system-level briefs (50KB-80KB) containing product invariants, storyboard scene-by-scene definitions, and non-negotiable acceptance matrices.

## 2. Platform-Native Delivery via MEDIA Syntax
When the user explicitly asks to receive or send the specification files ("kirim file MD-nya ke gw", "kirim sini dua MD yang ada skrinsut buanyak kemarin"):
- **NEVER** truncate the response or provide a high-level 5-bullet summary in chat prose.
- **NEVER** dump hundreds of lines of Markdown into the chat window.
- **ALWAYS** deliver the files directly as native attachments using the messaging platform syntax:
  ```text
  MEDIA:/absolute/path/to/compiled-spec.md
  MEDIA:/absolute/path/to/bigprompt-mandate.md
  ```
- This triggers native document upload on Telegram/Discord/Slack without hitting chat character limits or provoking user frustration.

## 3. Disambiguating Past Screenshot Sessions
When the Owner references "session kemarin yang gw kirim banyak skrinsut dan caption":
1. Check `~/.hermes/plans/` and repo `docs/plan/` for large (30KB+) Markdown files created around that timestamp.
2. Check `~/.hermes/mandates/` for any directory bundles (`pa-*-<date>/`) containing `BIGPROMPT-*.md` and `PANDUAN-*.md`.
3. Verify file sizes and line counts before presenting: a 14-line stub file is never what the user meant when referring to dozens of reviewed screenshots.
