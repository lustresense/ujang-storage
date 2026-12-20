# Dalang Plugin Test Fix Patterns (v0.0.13 Release)

**Production-verified in Dalang v0.0.13** — Fixed 4 pre-existing test failures in `plugin/dalang/tests/test_dalang.py`.

## Root Cause: Test Fixture Isolation & Cache Invalidation

Dalang's engine caches `hold` and `mandate` metadata with 2-second TTL. Tests that read DB directly via `store.shared_conn()` bypass the cache, causing stale reads. Tests that spawn workers without proper `task_id` fail lease generation checks.

---

## Pattern 1: Lease Reissue Requires `task_id`

**Problem**: `test_reissue_fences_old_generation` called `lease_reissue` without `task_id`, so engine couldn't identify worker to block.

**Fix**: Pass `task_id` matching the old worker's `subagent_id` on all tool calls after reissue.

```python
# Before (fails)
self.call("terminal", {"command": "ls"}, session_id="s-old")

# After (passes)
self.call("terminal", {"command": "ls"}, task_id="old", session_id="s-old")
self.call("terminal", {"command": "ls"}, task_id="new", session_id="s-new")
```

**Why**: `_child_id()` in `engine.py:116` prioritizes `task_id` (which is `subagent_id`) over `session_id` for worker identity. Without `task_id`, the new lease's worker isn't distinguished from the old one.

---

## Pattern 2: Invalidate Engine Cache After State Mutations

**Problem**: Tests calling `mandate_done()` or `mandate_stuck` trigger `hold()` via `commands.hold()`, but `engine.hold()` returns cached `None` for 2 seconds.

**Fix**: Call `engine._invalidate()` before reading hold state.

```python
commands.mandate_done("semua selesai")
self.e._invalidate()  # Clear 2s TTL cache
h = self.e.hold()
self.assertIsNotNone(h)
self.assertEqual(h["by"], "mandate")
```

**Why**: `engine.hold()` at line 110 uses `_cached("hold", 2.0, ...)`. Direct DB reads via `store.shared_conn()` see the write immediately; engine cache doesn't.

---

## Pattern 3: Mandate Progress Requires Non-Trivial Evidence

**Problem**: `mandate_progress(note)` without `--evidence` is rejected because `last_evidence_ts <= last_progress_counted`. Trivial commands (`true`, `echo`) are rejected by `trivial_acceptance()`.

**Fix**: Provide real evidence command that produces verifiable output.

```python
# Before (fails - "echo ok" is trivial)
commands.mandate_progress("langkah 1 selesai", evidence="echo ok")

# After (passes - "pwd" produces real output)
commands.mandate_progress("langkah 1 selesai", evidence="pwd")
```

**Why**: `tasks.trivial_acceptance()` at line 28 rejects `echo`, `true`, `:`, `exit 0`, `printf`, `test 1 -eq 1`. Use `pwd`, `ls`, `git status`, or actual test commands.

---

## Pattern 4: Worker Spawn `task_id` Must Match Lease Generation Token

**Problem**: Test spawns worker with `goal="[dalang-lease:L1 gen:1]"` but calls tools with only `session_id`. Engine `_child_id()` falls back to session lookup, which may return stopped worker.

**Fix**: Always pass `task_id` matching `subagent_id` used in `spawn()`.

```python
self.spawn(sid="old", sess="s-old", goal="[dalang-lease:L1 gen:1]")
# ...
self.call("terminal", {"command": "ls"}, task_id="old", session_id="s-old")
```

---

## Summary: Test Fixture Checklist

| Issue | Symptom | Fix |
|-------|---------|-----|
| Lease reissue | Old worker not blocked | Pass `task_id=old_worker_sid` on tool calls |
| Hold cache | `engine.hold()` returns `None` after `mandate_done()` | Call `engine._invalidate()` before `engine.hold()` |
| Progress evidence | "progress butuh bukti" rejection | Use non-trivial evidence (`pwd`, `ls`, `pytest ...`) |
| Worker identity | Wrong worker blocked/allowed | Pass `task_id=subagent_id` on all tool calls |

---

## Verification

```bash
# All 92 tests pass after fixes
python3 -m unittest discover -s plugin/dalang/tests -p "test_*.py"
# Ran 92 tests in ~7s
# OK
```

---

## References

- Dalang session: `dalang-orch` (Telegram thread 1874)
- Fixed file: `plugin/dalang/tests/test_dalang.py`
- Engine cache: `dlcore/engine.py` lines 110, 264
- Evidence logic: `dlcore/tasks.py` lines 28, 210
- Worker identity: `dlcore/engine.py` line 116 (`_child_id`)