# Lessons & Pitfalls: Modular Refactoring on WSL via SSH

## Turn-1 Direct Execution Mandate
- Workers delegated complex multi-file refactoring easily burn through their 35-iteration budget if allowed to inspect files iteratively.
- Always provide a turnkey Python script executed directly over SSH in turn 1.
- Instruct explicitly: "DO NOT RUN PRELIMINARY INSPECTIONS. EXECUTE IN TURN 1 via turnkey Python script over SSH."

## Autonomous Continuation Contract
- Never pause between waves or ask confirmation ("Gas Wave N sekarang?") when operating under an autonomous contract.
- Stop conditions are strictly:
  1. All scoped waves completed and validated.
  2. A verified external blocker is reached (e.g., interactive GUI session required, missing credentials).

## Milestone Reporting Format
- Each milestone (new commit) triggers:
  1. Concise technical status (commit SHA, Gates status, diff stat, build/test exit codes).
  2. Anonymized verbatim conversation transcript (User & Assistant) covering that milestone only, exported to Markdown via MEDIA.

## useMemo Context AST & String Transform Pitfall
- When converting `const A = { ... };` into `const A = useMemo(() => ({ ... }), [ ... ]);`:
  - Must ensure opening object brace `({` is present.
  - Must remove trailing semicolon inside the callback before `}), [`.
  - Otherwise esbuild throws `Expected ")" but found "}"` at parse time.
