# Research Controller Runtime & SQLite Pitfalls

## 1. Relational Binding of Unstructured Worker Output
LLM worker responses parse into nested JSON structures where fields like `authors`, `tags`, or `keywords` may be lists, while `summary` or `limitations` may be dictionaries.
In Python SQLite (`sqlite3` module):
- Passing a `list` to a `?` parameter bound to a `TEXT` column raises `sqlite3.ProgrammingError: Error binding parameter X: type 'list' is not supported`.
- Passing a `dict` raises `sqlite3.ProgrammingError: Error binding parameter X: type 'dict' is not supported`.

### Mitigation:
Normalize all parsed fields before SQL execution:
- Lists of strings -> `", ".join(map(str, items))` or `json.dumps(items, ensure_ascii=False)`.
- Nested objects -> `json.dumps(obj, ensure_ascii=False)`.
- Nullable text fields -> ensure `None` or `str` is passed.

## 2. In-Place Targeted Gap Auto-Resume
When a deep research job is rejected by the semantic quality gate:
- If `current_round < max_rounds`, do not leave the job in an unresumable state.
- Transition `stage='GAP_FILLING'` and `status='NEEDS_RESEARCH'`.
- Enqueue concrete gap tasks based on the specific gate failure reasons (e.g. missing sections, unverified claims).
- The daemon loop must recognize `GAP_FILLING` / `NEEDS_RESEARCH` with pending tasks and continue execution into the next round.
- Terminal rejection occurs only when `current_round >= max_rounds`.

## 3. Daemon In-Memory Code Staleness & Permissions
Background daemons running under systemd keep loaded Python bytecode in memory.
- Editing files on disk does not update running workers or maintenance threads until reloaded.
- Automated tools or unattended agents may have `systemctl --user restart` blocked by security rules when the user is offline.
- Always provide programmatic or CLI invocation paths (`python -m app.cli` or direct `run_job`) so tests and jobs can be exercised reliably without privileged daemon interruptions.
