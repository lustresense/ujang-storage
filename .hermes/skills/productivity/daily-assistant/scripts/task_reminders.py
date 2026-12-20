#!/usr/bin/env python3
"""Read-only Notion task reminder poller; sends timed Timeline/Deadline alerts."""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_briefing as notion  # noqa: E402
import da_run  # noqa: E402

TZ = ZoneInfo("Asia/Jakarta")
CHAT_ID = "-1004421355449"
THREAD_ID = 7
DEFAULT_STATE = Path.home() / ".hermes/state/daily-assistant"
STATUS_DONE = "Done"


def local_datetime(value: str) -> dt.datetime | None:
    """Return value as Asia/Jakarta datetime. Date-only values are not alarms."""
    if not value or "T" not in value:
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.replace(tzinfo=TZ) if parsed.tzinfo is None else parsed.astimezone(TZ)
    except (ValueError, TypeError):
        return None


def active_task(page: dict[str, Any]) -> bool:
    props = page.get("properties", {})
    status = props.get("Status", {}).get("status") or props.get(notion.PROP_STATUS_ID, {}).get("status") or {}
    return status.get("name", "To-do") != STATUS_DONE


def candidates(pages: list[dict[str, Any]], now: dt.datetime) -> list[dict[str, Any]]:
    """Collect each timed field due now or earlier; field and timestamp remain distinct."""
    due: list[dict[str, Any]] = []
    for page in pages:
        if not active_task(page):
            continue
        task = notion.parse_task(page)
        if not task.get("id"):
            continue
        for field, raw in (("Timeline", task.get("timeline_start", "")),
                           ("Deadline", task.get("deadline", ""))):
            scheduled = local_datetime(raw)
            if scheduled and scheduled <= now:
                due.append({
                    "key": f"{task['id']}|{field}|{scheduled.isoformat()}",
                    "task_id": task["id"],
                    "field": field,
                    "scheduled_at": scheduled.isoformat(),
                    "title": task.get("name") or "Tanpa judul",
                    "deadline": task.get("deadline") or "",
                    "stack": task.get("stack") or "",
                })
    return due


def load_pages(fixture: str | None) -> list[dict[str, Any]]:
    if fixture:
        with open(fixture, encoding="utf-8") as f:
            data = json.load(f)
        return data.get("tasks", [])
    token = notion.get_notion_token()
    return notion.query_data_source_paginated(
        notion.DEFAULT_DATA_SOURCE_ID, token,
        filter_payload={"property": notion.PROP_STATUS, "status": {"does_not_equal": STATUS_DONE}},
    )


def read_ledger(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"version": 1, "reminders": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("reminders"), dict):
            raise ValueError("unexpected ledger shape")
        return data
    except Exception as exc:
        raise RuntimeError(f"corrupt reminder ledger; fail-closed: {exc}") from exc


def write_ledger(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(path.parent, 0o700)
    fd, temp_name = tempfile.mkstemp(prefix=".task-reminders.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temp_name, 0o600)
        os.replace(temp_name, path)
        dirfd = os.open(path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(dirfd)
        finally:
            os.close(dirfd)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def reminder_keyboard(item: dict[str, Any], now: dt.datetime) -> dict[str, Any]:
    task_id = item["task_id"]
    deadline_str = item.get("deadline") or ""
    time_to_dl = 999.0
    if deadline_str:
        dl_dt = local_datetime(deadline_str)
        if dl_dt:
            time_to_dl = (dl_dt - now).total_seconds() / 3600

    row1 = [{"text": "▶️ Mulai (In Progress)", "callback_data": f"da:start:{task_id}"}]
    if time_to_dl <= 2.0 and deadline_str:
        row1.append({"text": "🚫 Snooze Dikunci (<2 Jam)", "callback_data": f"da:locked:{task_id}"})
    else:
        row1.append({"text": "⏳ Snooze 15m", "callback_data": f"da:snooze:{task_id}"})

    row2 = [
        {"text": "📅 Geser Nanti", "callback_data": f"da:reschedule:{task_id}"},
        {"text": "✅ Selesai", "callback_data": f"da:done:{task_id}"}
    ]
    return {"inline_keyboard": [row1, row2]}


def reminder_text(item: dict[str, Any]) -> str:
    label = "Jadwal Kerja" if item.get("field") == "Timeline" else "Tenggat Waktu"
    local = dt.datetime.fromisoformat(item["scheduled_at"]).astimezone(TZ)
    lines = [
        f"⏰ <b>ALARM {label.upper()}</b>",
        f"📌 <b>{item.get('title') or 'Tanpa judul'}</b>",
        f"📂 Stack: <i>{item.get('stack') or 'Umum'}</i>",
        f"🕒 Rencana: {local.strftime('%H:%M WIB')}",
    ]
    if item.get("deadline"):
        dl_dt = local_datetime(item["deadline"])
        if dl_dt:
            lines.append(f"🎯 Tenggat: {dl_dt.strftime('%d %b %Y %H:%M WIB')}")
    return "\n".join(lines)


def deliver(item: dict[str, str], token: str, api_base: str, reply_markup: dict[str, Any] | None = None) -> tuple[str, list[int]]:
    return da_run.send_telegram_message(token, CHAT_ID, THREAD_ID, reminder_text(item), api_base, reply_markup=reply_markup, parse_mode="HTML")


def run(args: argparse.Namespace) -> int:
    now = dt.datetime.fromisoformat(args.now).astimezone(TZ) if args.now else dt.datetime.now(TZ)
    if now.tzinfo is None:
        now = now.replace(tzinfo=TZ)
    pages = load_pages(args.fixture)
    due = candidates(pages, now)
    if args.dry_run:
        for item in due:
            print(json.dumps({k: v for k, v in item.items() if k != "title"} | {"message": reminder_text(item), "chat_id": CHAT_ID, "thread_id": THREAD_ID}, ensure_ascii=False))
        return 0

    args.state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    lock_path = args.state_dir / "task-reminders.lock"
    ledger_path = args.state_dir / "task-reminders-ledger.json"
    with lock_path.open("a+") as lock:
        os.chmod(lock_path, 0o600)
        fcntl.flock(lock, fcntl.LOCK_EX)
        ledger = read_ledger(ledger_path)
        entries = ledger["reminders"]
        pending = [item for item in due if entries.get(item["key"], {}).get("status") not in ("sent", "ambiguous")]
        if not pending:
            return 0
        token = args.token or da_run.get_telegram_token()
        for item in pending:
            entries[item["key"]] = {"status": "ambiguous", "field": item["field"],
                                     "scheduled_at": item["scheduled_at"], "task_id": item["task_id"],
                                     "updated_at": now.isoformat()}
            write_ledger(ledger_path, ledger)
            kb = reminder_keyboard(item, now)
            status, msg_ids = deliver(item, token, args.telegram_api_base, reply_markup=kb)
            entry = entries[item["key"]]
            entry.update(status=status, message_ids=msg_ids, updated_at=dt.datetime.now(TZ).isoformat())
            write_ledger(ledger_path, ledger)
            if status != "sent":
                print(f"delivery {status}; blocked pending item {item['key']}", file=sys.stderr)
                return 1 if status == "failed" else 2
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="No transport, no ledger writes")
    parser.add_argument("--fixture", help="JSON pages fixture; never queries Notion")
    parser.add_argument("--now", help="Test clock; ISO datetime, interpreted in Asia/Jakarta when naive")
    parser.add_argument("--state-dir", type=Path, default=DEFAULT_STATE)
    parser.add_argument("--telegram-api-base", default=os.environ.get("DA_TELEGRAM_API_BASE", da_run.DEFAULT_TELEGRAM_API_BASE), help=argparse.SUPPRESS)
    parser.add_argument("--token", help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        return run(args)
    except Exception as exc:
        print(f"task reminder error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

# Reminder timestamps intentionally use an IANA zone, not a fixed UTC+7 offset.
# The Hermes scheduler uses hermes_time's configured/system timezone; on this VM
# the verified machine-local zone is WIB (+07:00), matching Asia/Jakarta.