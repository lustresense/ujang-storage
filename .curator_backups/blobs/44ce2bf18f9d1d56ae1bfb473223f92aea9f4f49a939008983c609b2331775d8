#!/usr/bin/env python3
"""Durable cross-session pending evening check-in state for personal assistant."""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import sys
import tempfile
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Optional

WIB = timezone(timedelta(hours=7))
VERSION = 1
STATE_FILENAME = "pending-checkin.json"
LOCK_FILENAME = "pending-checkin.lock"
LOCK_TIMEOUT = 10  # seconds


def _get_state_dir() -> Path:
    """Get state directory from env or default."""
    env_dir = os.environ.get("DA_STATE_DIR")
    if env_dir:
        return Path(env_dir)
    return Path.home() / ".hermes" / "state" / "daily-assistant"


def _get_state_path() -> Path:
    return _get_state_dir() / STATE_FILENAME


def _get_lock_path() -> Path:
    return _get_state_dir() / LOCK_FILENAME


def _ensure_state_dir() -> None:
    """Ensure state directory exists with mode 700."""
    state_dir = _get_state_dir()
    state_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(state_dir, 0o700)


def _now_wib() -> str:
    """Return current time in WIB as ISO8601 string."""
    return datetime.now(WIB).isoformat()


def _parse_iso_wib(s: str) -> datetime:
    """Parse ISO8601 string, assume WIB if no timezone."""
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=WIB)
    return dt.astimezone(WIB)


def _generate_id(date_str: str, kind: str, thread_id: str) -> str:
    """Generate stable ID: date-kind-thread_id."""
    return f"{date_str}-{kind}-{thread_id}"


def _load_raw() -> dict[str, Any]:
    """Load raw JSON from state file, handle corruption."""
    state_path = _get_state_path()
    if not state_path.exists():
        return {"version": VERSION, "items": []}

    try:
        with open(state_path, "r") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("Root is not an object")
        return data
    except (json.JSONDecodeError, ValueError, OSError) as e:
        # Corrupt file - rename and start empty
        timestamp = int(time.time())
        corrupt_path = state_path.with_name(f"{STATE_FILENAME}.corrupt-{timestamp}")
        try:
            state_path.rename(corrupt_path)
            print(f"WARNING: Corrupt state file renamed to {corrupt_path.name}: {e}", file=sys.stderr)
        except OSError:
            pass
        return {"version": VERSION, "items": []}


def _write_atomic(data: dict[str, Any]) -> None:
    """Write JSON atomically: temp file -> flush+fsync -> replace -> fsync dir."""
    state_dir = _get_state_dir()
    state_path = _get_state_path()

    with tempfile.NamedTemporaryFile(
        mode="w", dir=state_dir, prefix=".tmp-", suffix=".json", delete=False
    ) as tf:
        json.dump(data, tf, separators=(",", ":"), ensure_ascii=False)
        tf.flush()
        os.fsync(tf.fileno())
        temp_name = tf.name

    try:
        os.replace(temp_name, state_path)
    finally:
        try:
            os.unlink(temp_name)
        except OSError:
            pass

    # fsync directory
    dir_fd = os.open(state_dir, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)

    os.chmod(state_path, 0o600)


def _acquire_lock() -> tuple[Any, Any]:
    """Acquire exclusive lock on lock file, return (lock_file, lock_fd)."""
    _ensure_state_dir()
    lock_path = _get_lock_path()
    lock_fd = open(lock_path, "a+")
    start = time.monotonic()
    while True:
        try:
            fcntl.flock(lock_fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return lock_fd, lock_fd.fileno()
        except BlockingIOError:
            if time.monotonic() - start > LOCK_TIMEOUT:
                lock_fd.close()
                raise TimeoutError(f"Could not acquire lock within {LOCK_TIMEOUT}s")
            time.sleep(0.1)


def _release_lock(lock_fd: Any) -> None:
    """Release lock and close file."""
    try:
        fcntl.flock(lock_fd.fileno(), fcntl.LOCK_UN)
    finally:
        lock_fd.close()


def _with_lock(func):
    """Decorator to run function with lock held."""

    def wrapper(*args, **kwargs):
        lock_fd = None
        try:
            lock_fd, _ = _acquire_lock()
            return func(*args, **kwargs)
        finally:
            if lock_fd:
                _release_lock(lock_fd)

    return wrapper


def _read_state() -> dict[str, Any]:
    return _load_raw()


def _write_state(data: dict[str, Any]) -> None:
    _write_atomic(data)


def _validate_item_keys(item: dict[str, Any]) -> None:
    """Ensure item has exactly the allowed keys."""
    allowed = {
        "id", "date", "chat_id", "thread_id", "owner_user_id", "status",
        "created_at", "updated_at", "task_ids", "question", "message_ids",
        "resolution", "status_reason", "kind"
    }
    extra = set(item.keys()) - allowed
    if extra:
        raise ValueError(f"Item contains disallowed keys: {extra}")


@_with_lock
def create_pending(
    date: str,
    chat_id: str,
    thread_id: str,
    owner_user_id: str,
    task_ids: Optional[list[str]] = None,
    question: str = "",
    message_ids: Optional[list[int]] = None,
    kind: str = "evening",
) -> dict[str, Any]:
    """
    Create a pending check-in item. Idempotent.
    Returns: {"action": "created"|"exists"|"exists_closed", "item": item}
    """
    # Validate date format (YYYY-MM-DD)
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise ValueError("date must be YYYY-MM-DD")

    if len(question) > 500:
        raise ValueError("question max 500 chars")

    if task_ids is None:
        task_ids = []
    if message_ids is None:
        message_ids = []

    item_id = _generate_id(date, kind, thread_id)
    now = _now_wib()

    state = _read_state()

    # Check if item exists
    existing = next((item for item in state["items"] if item["id"] == item_id), None)

    if existing:
        if existing["status"] == "open":
            return {"action": "exists", "item": existing}
        else:
            return {"action": "exists_closed", "item": existing}

    # Supersede other open items for same chat_id with older date
    for item in state["items"]:
        if (
            item["chat_id"] == chat_id
            and item["status"] == "open"
            and item["date"] < date
        ):
            item["status"] = "superseded"
            item["status_reason"] = "newer check-in created"
            item["updated_at"] = now

    # Create new item
    new_item = {
        "id": item_id,
        "date": date,
        "chat_id": chat_id,
        "thread_id": thread_id,
        "owner_user_id": owner_user_id,
        "status": "open",
        "created_at": now,
        "updated_at": now,
        "task_ids": task_ids,
        "question": question,
        "message_ids": message_ids,
        "resolution": None,
        "status_reason": None,
        "kind": kind,
    }

    _validate_item_keys(new_item)
    state["items"].append(new_item)
    _write_state(state)

    return {"action": "created", "item": new_item}


@_with_lock
def list_pending(status: Optional[str] = "open") -> list[dict[str, Any]]:
    """List pending items, optionally filtered by status."""
    state = _read_state()
    items = state["items"]
    if status:
        items = [item for item in items if item["status"] == status]
    return items


def _apply_expiry(state: dict[str, Any], now: datetime) -> list[str]:
    """Apply expiry to open items older than 48h. Returns list of changed IDs."""
    changed = []
    for item in state["items"]:
        if item["status"] == "open":
            created = _parse_iso_wib(item["created_at"])
            if (now - created).total_seconds() > 48 * 3600:
                item["status"] = "expired"
                item["status_reason"] = "no reply within 48h"
                item["updated_at"] = now.isoformat()
                changed.append(item["id"])
    return changed


@_with_lock
def resolve_context(
    thread_id: Optional[str] = None,
    now: Optional[str] = None,
) -> dict[str, Any]:
    """
    Apply expiry then find pending items for thread.
    Returns: {"state": "none"|"single"|"ambiguous", "pending": item|null, "candidates": [ids]}
    """
    if now:
        now_dt = _parse_iso_wib(now)
    else:
        now_dt = datetime.now(WIB)

    state = _read_state()
    _apply_expiry(state, now_dt)
    _write_state(state)

    # state already mutated by _apply_expiry and persisted
    if thread_id:
        items = [item for item in state["items"] if item["status"] == "open" and item["thread_id"] == thread_id]
    else:
        items = [item for item in state["items"] if item["status"] == "open"]

    if not items:
        return {"state": "none", "pending": None, "candidates": []}
    if len(items) == 1:
        return {"state": "single", "pending": items[0], "candidates": [items[0]["id"]]}

    return {
        "state": "ambiguous",
        "pending": None,
        "candidates": [item["id"] for item in items],
    }


@_with_lock
def mark_resolved(
    item_id: str,
    status: str,
    resolution: Optional[str] = None,
) -> dict[str, Any]:
    """Mark item as answered or cancelled. Only allowed from open status."""
    if status not in ("answered", "cancelled"):
        raise ValueError("status must be answered or cancelled")

    if resolution and len(resolution) > 500:
        raise ValueError("resolution max 500 chars")

    state = _read_state()
    item = next((item for item in state["items"] if item["id"] == item_id), None)

    if item is None:
        raise ValueError(f"Item {item_id} not found")

    if item["status"] != "open":
        raise ValueError(f"Cannot resolve item with status {item['status']}, only from open")

    item["status"] = status
    item["updated_at"] = _now_wib()
    if resolution:
        item["resolution"] = resolution

    _validate_item_keys(item)
    _write_state(state)

    return item


@_with_lock
def expire_pending(now: Optional[str] = None) -> list[str]:
    """Explicit expiry sweep. Returns list of changed IDs."""
    if now:
        now_dt = _parse_iso_wib(now)
    else:
        now_dt = datetime.now(WIB)

    state = _read_state()
    changed = _apply_expiry(state, now_dt)
    if changed:
        _write_state(state)
    return changed


def _parse_list(val: Optional[str]) -> list[str]:
    if not val:
        return []
    return [x.strip() for x in val.split(",") if x.strip()]


def _parse_int_list(val: Optional[str]) -> list[int]:
    if not val:
        return []
    return [int(x.strip()) for x in val.split(",") if x.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(prog="pending_checkin")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # create
    p_create = subparsers.add_parser("create")
    p_create.add_argument("--date", required=True)
    p_create.add_argument("--chat-id", required=True)
    p_create.add_argument("--thread-id", required=True)
    p_create.add_argument("--owner-user-id", required=True)
    p_create.add_argument("--task-ids", default="")
    p_create.add_argument("--question", default="")
    p_create.add_argument("--message-ids", default="")
    p_create.add_argument("--kind", default="evening")

    # list
    p_list = subparsers.add_parser("list")
    p_list.add_argument("--status", default="open")

    # resolve-context
    p_resolve = subparsers.add_parser("resolve-context")
    p_resolve.add_argument("--thread-id")
    p_resolve.add_argument("--now")

    # resolve
    p_mark = subparsers.add_parser("resolve")
    p_mark.add_argument("id")
    p_mark.add_argument("--status", required=True, choices=["answered", "cancelled"])
    p_mark.add_argument("--resolution")

    # expire
    p_expire = subparsers.add_parser("expire")
    p_expire.add_argument("--now")

    args = parser.parse_args()

    try:
        if args.command == "create":
            result = create_pending(
                date=args.date,
                chat_id=args.chat_id,
                thread_id=args.thread_id,
                owner_user_id=args.owner_user_id,
                task_ids=_parse_list(args.task_ids),
                question=args.question,
                message_ids=_parse_int_list(args.message_ids),
                kind=args.kind,
            )
            print(json.dumps(result, ensure_ascii=False))
            return 0

        elif args.command == "list":
            items = list_pending(args.status if args.status else None)
            print(json.dumps({"items": items}, ensure_ascii=False))
            return 0

        elif args.command == "resolve-context":
            result = resolve_context(thread_id=args.thread_id, now=args.now)
            print(json.dumps(result, ensure_ascii=False))
            if result["state"] == "ambiguous":
                return 2
            return 0

        elif args.command == "resolve":
            item = mark_resolved(args.id, args.status, args.resolution)
            print(json.dumps(item, ensure_ascii=False))
            return 0

        elif args.command == "expire":
            changed = expire_pending(args.now)
            print(json.dumps({"changed": changed}, ensure_ascii=False))
            return 0

    except (ValueError, TimeoutError) as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        return 1

    return 1


if __name__ == "__main__":
    sys.exit(main())