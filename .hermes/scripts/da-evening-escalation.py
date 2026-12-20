#!/usr/bin/env python3
"""da-evening-escalation.py - Gradual follow-up reminder for evening check-in."""
import sys
import os
import json
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Jakarta")
SCRIPTS_DIR = Path("/home/agentops/.hermes/skills/productivity/daily-assistant/scripts")
sys.path.insert(0, str(SCRIPTS_DIR))

try:
    import da_run
    import pending_checkin
except ImportError as e:
    print(f"Error importing modules: {e}", file=sys.stderr)
    sys.exit(1)

CHAT_ID = "-1004421355449"
THREAD_ID = 5  # Daily Assistant


def main():
    now = datetime.now(TZ)
    hour = now.hour
    minute = now.minute

    # Check if there is an open pending check-in for today
    open_items = pending_checkin.list_pending(status="open")
    if not open_items:
        # User already answered/resolved! Exit silently.
        print("Check-in already answered/resolved. Exiting silently.")
        sys.exit(0)

    item = open_items[0]

    # Guard: check if user has already replied in chat since check-in was created
    # Check both agy-tg sessions.sqlite kv (`last_user_msg_ts`) and legacy state.db.
    try:
        import sqlite3
        created_dt = datetime.fromisoformat(item["created_at"])
        created_ts = created_dt.timestamp()
        user_replied = False

        hermes_home = Path(os.environ.get("HERMES_HOME") or (Path.home() / ".hermes"))
        agy_db_candidates = []
        if os.environ.get("AGY_TG_DB_PATH"):
            agy_db_candidates.append(Path(os.environ["AGY_TG_DB_PATH"]))
        agy_db_candidates.extend([
            hermes_home / "agy-tg" / "runtime" / "sessions.sqlite",
            hermes_home / "agy-telegram-router" / "runtime" / "sessions.sqlite",
        ])
        agy_db_found = False
        target_kv_key = f"last_user_msg_ts:{CHAT_ID}:{THREAD_ID}"
        for agy_db in agy_db_candidates:
            if not agy_db.exists():
                continue
            try:
                con = sqlite3.connect(f"file:{agy_db}?mode=ro", uri=True, timeout=1.0)
                cur = con.cursor()
                has_kv = cur.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='kv'"
                ).fetchone()
                if has_kv:
                    agy_db_found = True
                    row = cur.execute("SELECT v FROM kv WHERE k = ?", (target_kv_key,)).fetchone()
                    if row and float(row[0]) > created_ts:
                        user_replied = True
                con.close()
                if agy_db_found or user_replied:
                    break
            except Exception:
                pass

        if not user_replied and not agy_db_found:
            db_path = hermes_home / "state.db"
            if db_path.exists():
                con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=1.0)
                cur = con.cursor()
                res = cur.execute(
                    "SELECT COUNT(*) FROM messages WHERE role = 'user' AND timestamp > ?",
                    (created_ts,)
                ).fetchone()
                con.close()
                if res and res[0] > 0:
                    user_replied = True

        if user_replied:
            # User has replied in chat! Auto-resolve and exit silently.
            pending_checkin.mark_resolved(
                item["id"],
                status="answered",
                resolution="User replied in conversation."
            )
            print("User already replied in chat after check-in. Auto-resolved; exiting silently.")
            sys.exit(0)
    except Exception as e:
        print(f"User reply check warning: {e}", file=sys.stderr)

    token = da_run.get_telegram_token()
    api_base = da_run.get_env("DA_TELEGRAM_API_BASE", da_run.DEFAULT_TELEGRAM_API_BASE)

    # Step determination by time:
    # 19:45 or 20:15 -> ping "Gimana laporan hari ini?"
    # 21:00 or later -> auto wrap-up
    if hour < 21:
        text = "Gimana laporan hari ini?"
        status, msg_ids = da_run.send_telegram_message(
            token, CHAT_ID, THREAD_ID, text, api_base
        )
        print(f"Follow-up ping sent ({hour:02d}:{minute:02d} WIB): {status} {msg_ids}")
    else:
        # Jam 21:00 atau lebih: Simpulkan sendiri (auto-close without LLM), bawa task ke besok
        pending_checkin.mark_resolved(
            item["id"],
            status="answered",
            resolution="Auto-wrapup 21:00 WIB (tidak ada respons); task aktif dilanjutkan besok."
        )
        text = "Belum ada balasan sampai 21:00 WIB. Laporan hari ini ditutup otomatis, sisa task aktif dibawa ke agenda besok."
        status, msg_ids = da_run.send_telegram_message(
            token, CHAT_ID, THREAD_ID, text, api_base
        )
        print(f"Auto-wrapup at 21:00 WIB completed: {status} {msg_ids}")


if __name__ == "__main__":
    main()
