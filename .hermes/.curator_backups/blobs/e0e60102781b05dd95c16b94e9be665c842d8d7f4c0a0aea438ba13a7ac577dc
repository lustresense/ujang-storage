# Lessons Learned: Multi-Wave Modular Refactoring on WSL via SSH

## 1. Subagent Iteration Cap & Turnkey Execution
- Workers have a default limit of 35 API calls. When given multi-step tasks across SSH, workers often burn 20-30 turns doing exploratory inspections (`ls`, `grep`, `cat`), hitting the iteration limit before modifying any files.
- **Solution**: The parent operator must provide complete, turnkey Python scripts in the prompt to be executed directly in Turn 1 via SSH. Forbid exploratory inspection steps in subagent prompts when code changes are already mapped.

## 2. Programmatic Code Generation & Quote Escaping
- When emitting JS/JSX files via Python heredoc scripts over SSH, unescaped quotes or nested string literals can strip quotes from import statements:
  `import React from react;` instead of `import React from 'react';`
- Always verify quotes on package imports (`from 'react'`, `from 'lucide-react'`, `from '../runtime/native.js'`).
- Always run `npm run build` immediately after extraction to catch esbuild parsing errors before running test suites.

## 3. React Context useMemo Syntax
- Wrapping an existing context object literal `const A = { ... };` with `useMemo` requires:
  1. Parentheses around object return: `const A = useMemo(() => ({ ... }), [...]);`
  2. Removal of the inner semicolon before the closing paren: `};), [` causes an esbuild syntax error.
  3. Key-value shorthand preservation: `newSession: goHome` must not be accidentally rewritten to `newSession, goHome` if `newSession` is an alias rather than a variable in scope.

## 4. Autonomous Operator Discipline
- When operating under an approved autonomous contract (`CANOPI_E897E80_NATIVE_PROOF_MODULAR_REFACTOR.md`), never halt after committing a wave to ask "Gas Wave N sekarang?".
- The operator must automatically sequence and execute all waves until acceptance criteria are satisfied or a hard external blocker (credentials, interactive desktop access) is encountered.

## 5. Milestone Reporting Protocol
- For each completed milestone (commit), report:
  1. Short technical status and commit SHA.
  2. Verbatim conversation excerpt scoped strictly to that milestone turn range (not the entire session).
  3. All user identifiers sanitized to `User`.
  4. Media deliverables referenced via `MEDIA:` paths.
