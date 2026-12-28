# SSH Remote Execution, Watchdog Safety, and Multi-Model QA

## Watchdog Secret Hard-Limits in Remote Work
- Subagents executing remote commands over SSH must NEVER attempt to read, inspect, or manipulate private key files (`id_ed25519*`) directly with file/read tools or Python scripts.
- The Hermes watchdog `hard_limits` hook triggers instantly and terminates the subagent when it encounters `id_ed25519` file access.
- Execute remote SSH commands strictly via the established network path (`ssh -i ~/.ssh/id_ed25519_ujang_wsl -p 2222 ...`) without scripts trying to read the key itself.

## Script Delivery Over SSH
- Avoid nesting multi-level quotes in SSH bash heredocs (`bash -c 'python3 - << "PY" ... PY'`). Strings containing unescaped single quotes (e.g., `Al-Qur'an`) break Python/JavaScript syntax.
- Reliable pattern:
  1. Write the payload script locally to `~/.hermes/cache/script.py` on the VM.
  2. Stream via stdin: `ssh -i ~/.ssh/id_ed25519_ujang_wsl -p 2222 user_06@10.252.173.211 'python3' < ~/.hermes/cache/script.py`.

## Local QA Bundle for Multi-Model Cross-Audit
- When the user requests cross-validation across distinct frontier models (e.g., `cx/gpt-6.1-sol` vs `ag/gemini-3.8-flash-high`):
  1. Bundle the refactored/affected files locally to `~/.hermes/cache/qa_bundle/` via a quick fetch.
  2. Dispatch one-shot audits in parallel using `hermes -z "PROMPT" -m <model> --provider custom:9Router`.
  3. This completely eliminates remote SSH network latency and prevents watchdog key collision in reviewer subagents.
