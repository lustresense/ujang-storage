#!/usr/bin/env python3
"""da-task-action.py - Handle daily-assistant alarm button callbacks."""
import datetime
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

SCRIPTS_DIR = Path("/home/agentops/.hermes/skills/productivity/daily-assistant/scripts")
sys.path.insert(0, str(SCRIPTS_DIR))

try:
    import render_briefing as notion
    get_notion_token = notion.get_notion_token
except ImportError:
    def get_notion_token():
        return os.environ.get("NOTION_API_KEY", "")

TZ = ZoneInfo("Asia/Jakarta")


def update_notion_page(page_id, properties):
    token = get_notion_token()
    if not token:
        raise RuntimeError("Missing NOTION_API_KEY")
    url = f"https://api.notion.com/v1/pages/{page_id}"
    data = json.dumps({"properties": properties}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": f"Bearer {token}",
            "Notion-Version": "2022-06-28",
            "Content-Type": "application/json",
        },
        method="PATCH",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_notion_page(page_id):
    token = get_notion_token()
    if not token:
        raise RuntimeError("Missing NOTION_API_KEY")
    url = f"https://api.notion.com/v1/pages/{page_id}"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Notion-Version": "2022-06-28",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    if len(sys.argv) < 3:
        print(json.dumps({"error": "Usage: da-task-action.py <task_id> <verb>"}), file=sys.stderr)
        sys.exit(1)

    task_id = sys.argv[1]
    verb = sys.argv[2]

    try:
        page = get_notion_page(task_id)
        props = page.get("properties", {})
        title_list = props.get("Name", {}).get("title", [])
        title = title_list[0].get("plain_text", "Tanpa judul") if title_list else "Tanpa judul"
    except Exception:
        title = "Task"

    now = datetime.datetime.now(TZ)
    result = {}

    if verb == "start":
        update_notion_page(task_id, {"Status": {"status": {"name": "In progress"}}})
        new_text = (
            f"⚡ <b>SEDANG DIKERJAKAN</b>\n"
            f"📌 <b>{title}</b>\n"
            f"🕒 Dimulai: {now.strftime('%H:%M WIB')}\n\n"
            f"<i>Fokus selesaikan. Klik selesai jika sudah tuntas.</i>"
        )
        new_keyboard = [
            [
                {"text": "✅ Tandai Selesai", "callback_data": f"da:done:{task_id}"},
                {"text": "⏸️ Jeda / Ada Kendala", "callback_data": f"da:pause:{task_id}"}
            ]
        ]
        result = {
            "label": "⚡ In progress",
            "text": new_text,
            "inline_keyboard": new_keyboard
        }

    elif verb == "done":
        update_notion_page(task_id, {"Status": {"status": {"name": "Done"}}})
        new_text = (
            f"✅ <b>TASK SELESAI</b>\n"
            f"📌 <b>{title}</b>\n"
            f"🕒 Tuntas: {now.strftime('%H:%M WIB')}\n\n"
            f"<i>Mantap, status task sudah di-update ke Notion!</i>"
        )
        result = {
            "label": "✅ Selesai",
            "text": new_text,
            "inline_keyboard": None
        }

    elif verb == "snooze":
        snooze_time = (now + datetime.timedelta(minutes=15)).replace(second=0, microsecond=0)
        # 1. Update Notion Timeline so source of truth has the new alarm time
        update_notion_page(task_id, {
            "Timeline": {"date": {"start": snooze_time.isoformat()}}
        })
        # 2. Schedule one-shot trigger at exact snooze time
        try:
            import shutil
            import subprocess
            sched_str = snooze_time.strftime("%Y-%m-%dT%H:%M:00")
            agy_tg_bin = os.environ.get("AGY_TG_BIN") or "/home/agentops/.hermes/agy-tg/bin/agy-tg"
            if os.path.isfile(agy_tg_bin) and os.access(agy_tg_bin, os.X_OK):
                cron_prefix = [agy_tg_bin, "cron", "create"]
            else:
                cron_prefix = [shutil.which("agy-tg") or "hermes", "cron", "create"]
            res = subprocess.run(
                cron_prefix + [
                    sched_str,
                    "--name", f"snooze-{task_id[:8]}",
                    "--script", "da-task-reminders.sh",
                    "--no-agent", "--deliver", "local"
                ],
                capture_output=True,
                text=True,
                check=False
            )
            if res.returncode != 0:
                print(
                    f"da-task-action snooze cron warning ({res.returncode}): {(res.stderr or '').strip()}",
                    file=sys.stderr,
                )
        except Exception as snooze_err:
            print(f"da-task-action snooze cron warning: {snooze_err}", file=sys.stderr)

        new_text = (
            f"⏳ <b>ALARM DI-SNOOZE (+15 MENIT)</b>\n"
            f"📌 <b>{title}</b>\n"
            f"🕒 Alarm berdering lagi: {snooze_time.strftime('%H:%M WIB')}\n\n"
            f"<i>Santai sejenak, jangan lupa balik lagi!</i>"
        )
        new_keyboard = [
            [
                {"text": "▶️ Mulai Sekarang", "callback_data": f"da:start:{task_id}"},
                {"text": "✅ Selesai", "callback_data": f"da:done:{task_id}"}
            ]
        ]
        result = {
            "label": "⏳ Di-snooze +15m",
            "text": new_text,
            "inline_keyboard": new_keyboard
        }

    elif verb == "reschedule":
        new_timeline = (now + datetime.timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
        update_notion_page(task_id, {
            "Timeline": {"date": {"start": new_timeline.isoformat()}}
        })
        new_text = (
            f"📅 <b>JADWAL DIGESER +1 JAM</b>\n"
            f"📌 <b>{title}</b>\n"
            f"🕒 Jadwal baru: {new_timeline.strftime('%H:%M WIB')}\n\n"
            f"<i>Timeline Notion otomatis diperbarui.</i>"
        )
        result = {
            "label": "📅 Digeser +1 jam",
            "text": new_text,
            "inline_keyboard": None
        }

    elif verb == "pause":
        update_notion_page(task_id, {"Status": {"status": {"name": "To-do"}}})
        new_text = (
            f"⏸️ <b>TASK DIJEDA</b>\n"
            f"📌 <b>{title}</b>\n"
            f"🕒 Dijeda: {now.strftime('%H:%M WIB')}\n\n"
            f"<i>Status dikembalikan ke To-do di Notion.</i>"
        )
        new_keyboard = [
            [
                {"text": "▶️ Lanjutkan", "callback_data": f"da:start:{task_id}"},
                {"text": "✅ Selesai", "callback_data": f"da:done:{task_id}"}
            ]
        ]
        result = {
            "label": "⏸️ Dijeda",
            "text": new_text,
            "inline_keyboard": new_keyboard
        }

    else:
        result = {"label": f"Action {verb} unknown", "text": None, "inline_keyboard": None}

    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
