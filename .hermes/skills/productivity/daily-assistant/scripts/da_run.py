#!/usr/bin/env python3
"""
da_run.py - Single authoritative entrypoint for daily-assistant morning/evening delivery.

Features:
- WIB date resolution (Asia/Jakarta UTC+7)
- Persistent global ledger.lock held for entire non-dry-run execution
- Exclusive non-blocking flock per mode/date
- Fail-closed corrupt ledger (quarantine/keep corrupt blocking future runs, do not send)
- Directory chmod 700 and fsync directory after atomic rename
- Write-ahead ambiguous record before first send (blocks rerun on kill/crash)
- Ambiguous status on partial chunk success + later failure or malformed JSON
- Evening sent repair: restore missing pending check-in using task_ids without resending
"""

import argparse
import datetime
import fcntl
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCRIPTS_DIR = Path(__file__).parent
sys.path.insert(0, str(SCRIPTS_DIR))

try:
    from render_briefing import (
        DEFAULT_DATA_SOURCE_ID,
        build_message,
        get_notion_token,
        get_wib_today,
        parse_task,
        render_briefing,
        render_evening_review,
    )
except ImportError as e:
    print(f"Failed to import render_briefing: {e}", file=sys.stderr)
    sys.exit(1)

# Defaults
DEFAULT_STATE_DIR = "/home/agentops/.hermes/state/daily-assistant"
DEFAULT_TELEGRAM_API_BASE = "https://api.telegram.org"
DEFAULT_CHAT_ID = "-1004421355449"
DEFAULT_THREAD_MORNING = 6
DEFAULT_THREAD_EVENING = 5
DEFAULT_OWNER_USER_ID = 931592129
MAX_MESSAGE_CHARS = 4000
TELEGRAM_TIMEOUT = 20
MAX_TELEGRAM_RETRIES = 2
LEDGER_FILE = "ledger.json"
LEDGER_LOCK_FILE = "ledger.lock"
LOCK_PREFIX = "lock-"


def get_env(key: str, default: str = "") -> str:
    """Get environment variable with default."""
    return os.environ.get(key, default)


def get_telegram_token() -> str:
    """Get Telegram bot token from env or ~/.hermes/.env without printing."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if token:
        return token.strip()

    env_path = os.path.expanduser("~/.hermes/.env")
    if os.path.exists(env_path):
        try:
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("TELEGRAM_BOT_TOKEN="):
                        val = line.split("=", 1)[1].strip()
                        if val:
                            return val
        except Exception:
            pass

    raise RuntimeError("Missing TELEGRAM_BOT_TOKEN in environment or ~/.hermes/.env")


def get_state_dir() -> Path:
    """Get state directory from env, ensure it exists with 700 perms."""
    state_dir = Path(get_env("DA_STATE_DIR", DEFAULT_STATE_DIR))
    state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        os.chmod(state_dir, 0o700)
    except OSError:
        pass
    return state_dir


def get_ledger_path(state_dir: Path) -> Path:
    return state_dir / LEDGER_FILE


def get_lock_path(state_dir: Path, mode: str, date_str: str) -> Path:
    return state_dir / f"{LOCK_PREFIX}{mode}-{date_str}"


class CorruptLedgerError(Exception):
    """Raised when ledger JSON is malformed."""
    pass


def read_ledger(ledger_path: Path) -> Dict[str, Any]:
    """
    Read ledger JSON. Fail closed on corruption: do not treat as empty,
    raise CorruptLedgerError (keeps corrupt file intact to block future runs).
    """
    if not ledger_path.exists():
        return {}
    try:
        with open(ledger_path, "r", encoding="utf-8") as f:
            content = f.read()
            if not content.strip():
                return {}
            data = json.loads(content)
            if not isinstance(data, dict):
                raise ValueError("Ledger root is not a dict")
            return data
    except Exception as e:
        raise CorruptLedgerError(f"Ledger file corrupted: {e}") from e


def write_ledger_atomic(ledger_path: Path, data: Dict[str, Any]) -> None:
    """
    Write ledger atomically: temp + fsync + replace + dir fsync.
    Caller holds global ledger lock (persistent inode, no unlink).
    """
    ledger_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        os.chmod(ledger_path.parent, 0o700)
    except OSError:
        pass

    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=ledger_path.parent, delete=False, prefix=".ledger.", suffix=".tmp"
    ) as tmp:
        json.dump(data, tmp, ensure_ascii=False, separators=(",", ":"))
        tmp.flush()
        os.fsync(tmp.fileno())
        tmp_name = tmp.name

    os.replace(tmp_name, ledger_path)
    try:
        os.chmod(ledger_path, 0o600)
    except OSError:
        pass

    # fsync directory after replace
    try:
        dir_fd = os.open(str(ledger_path.parent), os.O_DIRECTORY | os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    except OSError:
        pass


def make_ledger_key(date_str: str, mode: str, chat_id: str, thread_id: int) -> str:
    return f"{date_str}|{mode}|{chat_id}:{thread_id}"


def strip_bold_markers(text: str) -> str:
    """Strip * bold markers to avoid formatting issues."""
    return text.replace("*", "")


def chunk_message(text: str, max_chars: int = MAX_MESSAGE_CHARS) -> List[str]:
    """Split message at newline boundaries into chunks <= max_chars."""
    if len(text) <= max_chars:
        return [text]

    chunks: List[str] = []
    lines = text.split("\n")
    current_chunk: List[str] = []

    for line in lines:
        line_len = len(line) + 1
        if current_chunk and len("\n".join(current_chunk)) + line_len > max_chars:
            chunks.append("\n".join(current_chunk))
            current_chunk = [line]
        else:
            current_chunk.append(line)

    if current_chunk:
        chunks.append("\n".join(current_chunk))

    final_chunks: List[str] = []
    for chunk in chunks:
        if len(chunk) <= max_chars:
            final_chunks.append(chunk)
        else:
            for i in range(0, len(chunk), max_chars):
                final_chunks.append(chunk[i : i + max_chars])

    return final_chunks


def telegram_entities(text: str) -> List[Dict[str, Any]]:
    """Style literal text. Telegram offsets use UTF-16, independently per chunk."""
    entities = []
    offset = 0
    headings = {
        "LEWAT TENGGAT", "TENGGAT HARI INI", "AGENDA HARI INI", "MENDEKATI · H-1 s/d H-3",
        "SEDANG JALAN / RENCANA AKTIF", "RENCANA LAMA · PERLU DITINJAU", "NANTI / TANPA TANGGAL",
        "🔴 LEWAT TENGGAT", "🟡 TENGGAT HARI INI", "🟡 AGENDA HARI INI", "🟡 MENDEKATI · H-1 s/d H-3",
        "⚪ SEDANG JALAN / RENCANA AKTIF", "⚪ RENCANA LAMA · PERLU DITINJAU", "⚪ NANTI / TANPA TANGGAL"
    }
    for line in text.splitlines(keepends=True):
        body = line.rstrip('\r\n')
        stripped = body.lstrip(' │')
        start = 0
        kind = None
        if (body.startswith(('Agenda ·', 'Check-in ·', 'SIMULASI UI', 'SIMULASI PAGI')) or
            body in headings or
            any(body.endswith(h) for h in headings) or
            body.startswith(('🔴 ', '🟡 ', '⚪ '))):
            kind = 'bold'
        elif stripped.startswith(('└─ ', '├─ ')):
            start = len(body) - len(stripped) + 3
            kind = 'bold'
        elif (stripped.startswith(('Prioritas ', 'Tinggi', 'Sedang', 'Rendah', 'Tenggat ', 'Rencana ', 'Di lokasi', '📍', 'Tanpa tanggal')) or
              body.endswith('sedang dikerjakan')):
            start = len(body) - len(stripped)
            kind = 'italic'
        if kind and body[start:]:
            entities.append({'type': kind, 'offset': offset + len(body[:start].encode('utf-16-le')) // 2,
                             'length': len(body[start:].encode('utf-16-le')) // 2})
        offset += len(line.encode('utf-16-le')) // 2
    return entities


def send_telegram_message(
    token: str,
    chat_id: str,
    thread_id: int,
    text: str,
    api_base: str,
    reply_markup: Optional[Dict[str, Any]] = None,
    parse_mode: Optional[str] = None,
) -> Tuple[str, List[int]]:
    """
    Send message via Telegram Bot API sendMessage.
    Returns (status, message_ids) where status is 'sent', 'failed', or 'ambiguous'.
    If any chunk succeeded followed by later failure or malformed JSON, returns 'ambiguous'.
    """
    url = f"{api_base}/bot{token}/sendMessage"
    chunks = chunk_message(text)
    message_ids: List[int] = []

    for idx, chunk in enumerate(chunks):
        payload: Dict[str, Any] = {
            "chat_id": chat_id,
            "message_thread_id": thread_id,
            "text": chunk,
            "disable_web_page_preview": True,
        }
        if reply_markup and idx == len(chunks) - 1:
            payload["reply_markup"] = reply_markup

        if parse_mode:
            payload["parse_mode"] = parse_mode
        else:
            entities = telegram_entities(chunk)
            if entities:
                payload["entities"] = entities
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        sent_ok = False
        delays_5xx = [float(x) for x in os.environ.get("DA_RETRY_DELAYS", "2,4").split(",")]
        retries_429 = 0
        retries_5xx = 0

        while True:
            try:
                with urllib.request.urlopen(req, timeout=TELEGRAM_TIMEOUT) as resp:
                    resp_bytes = resp.read()
                    try:
                        resp_data = json.loads(resp_bytes.decode("utf-8"))
                    except Exception:
                        # Malformed JSON response after request was sent -> ambiguous
                        return "ambiguous", message_ids

                if not isinstance(resp_data, dict) or not resp_data.get("ok"):
                    err_code = resp_data.get("error_code", 0) if isinstance(resp_data, dict) else 0
                    if err_code == 429 and retries_429 < MAX_TELEGRAM_RETRIES:
                        retries_429 += 1
                        retry_after = 0
                        try:
                            ra = resp.headers.get("Retry-After")
                            if ra:
                                retry_after = min(int(ra), 30)
                        except Exception:
                            pass
                        time.sleep(retry_after if retry_after else 2 ** retries_429)
                        continue
                    elif 500 <= err_code < 600 and retries_5xx < len(delays_5xx):
                        delay = delays_5xx[retries_5xx]
                        retries_5xx += 1
                        time.sleep(delay)
                        continue
                    # Error status: if partial chunks already sent, mark ambiguous to prevent duplicate sends
                    return ("ambiguous" if message_ids else "failed"), message_ids

                result = resp_data.get("result", {})
                msg_id = result.get("message_id")
                recv_thread_id = result.get("message_thread_id")

                if msg_id is None:
                    return ("ambiguous" if message_ids else "failed"), message_ids

                if str(recv_thread_id) != str(thread_id):
                    return ("ambiguous" if message_ids else "failed"), message_ids

                message_ids.append(msg_id)
                sent_ok = True
                break

            except urllib.error.HTTPError as e:
                if e.code == 429 and retries_429 < MAX_TELEGRAM_RETRIES:
                    retries_429 += 1
                    retry_after = 0
                    try:
                        ra = e.headers.get("Retry-After")
                        if ra:
                            retry_after = min(int(ra), 30)
                    except Exception:
                        pass
                    time.sleep(retry_after if retry_after else 2 ** retries_429)
                    continue
                elif 500 <= e.code < 600 and retries_5xx < len(delays_5xx):
                    delay = delays_5xx[retries_5xx]
                    retries_5xx += 1
                    time.sleep(delay)
                    continue
                else:
                    return ("ambiguous" if message_ids else "failed"), message_ids

            except (urllib.error.URLError, TimeoutError, OSError):
                # Connection dropped / timeout after request was sent -> ambiguous
                return "ambiguous", message_ids

            except Exception:
                return ("ambiguous" if message_ids else "failed"), message_ids

        if not sent_ok:
            return ("ambiguous" if message_ids else "failed"), message_ids

    return "sent", message_ids


def acquire_lock(lock_path: Path) -> Optional[int]:
    """Acquire exclusive non-blocking flock. Returns fd or None if held."""
    try:
        fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
    except Exception:
        return None

    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return fd
    except (BlockingIOError, OSError):
        os.close(fd)
        return None


def release_lock(fd: Optional[int]) -> None:
    if fd is not None:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        except Exception:
            pass
        try:
            os.close(fd)
        except Exception:
            pass


def _repair_evening_pending(
    today_str: str,
    chat_id: str,
    thread_id: int,
    owner_user_id: int,
    entry: Dict[str, Any],
) -> bool:
    """Repair missing pending check-in for already sent evening review without re-sending.
    Returns True on success, False on failure (caller should exit 1)."""
    try:
        import pending_checkin

        state_items = pending_checkin.list_pending(status=None)
        item_id = f"{today_str}-evening-{thread_id}"
        found = any(it.get("id") == item_id for it in state_items)
        if not found:
            task_ids = entry.get("task_ids", [])
            message_ids = entry.get("message_ids", [])
            pending_checkin.create_pending(
                date=today_str,
                chat_id=str(chat_id),
                thread_id=str(thread_id),
                owner_user_id=str(owner_user_id),
                task_ids=task_ids,
                question="Evening check-in",
                message_ids=message_ids,
            )
        return True
    except Exception as e:
        print(f"Error: could not repair pending check-in: {e}", file=sys.stderr)
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Authoritative Daily Assistant briefing and review runner.")
    parser.add_argument("mode", choices=["morning", "evening"], help="Delivery mode: morning or evening")
    parser.add_argument("--date", dest="override_date", default=None, help="Date override in YYYY-MM-DD")
    parser.add_argument("--dry-run", action="store_true", help="Render and print to stdout; no Telegram, no ledger")
    parser.add_argument("--force", action="store_true", help="Ignore ledger 'sent' entry")
    parser.add_argument("--fixture", dest="fixture_file", default=None, help="Load tasks from fixture JSON")

    args = parser.parse_args()

    # WIB date
    try:
        today_str, day_todo = get_wib_today(args.override_date)
    except Exception as e:
        print(f"Date resolution error: {e}", file=sys.stderr)
        return 1

    mode = args.mode
    state_dir = get_state_dir()
    chat_id = get_env("DA_CHAT_ID", DEFAULT_CHAT_ID)
    thread_morning = int(get_env("DA_THREAD_MORNING", str(DEFAULT_THREAD_MORNING)))
    thread_evening = int(get_env("DA_THREAD_EVENING", str(DEFAULT_THREAD_EVENING)))
    owner_user_id = int(get_env("DA_OWNER_USER_ID", str(DEFAULT_OWNER_USER_ID)))
    telegram_api_base = get_env("DA_TELEGRAM_API_BASE", DEFAULT_TELEGRAM_API_BASE)

    thread_id = thread_morning if mode == "morning" else thread_evening
    ledger_key = make_ledger_key(today_str, mode, chat_id, thread_id)
    ledger_path = get_ledger_path(state_dir)

    # In --dry-run: no lock or ledger check needed, render and print
    if args.dry_run:
        try:
            if args.fixture_file:
                with open(args.fixture_file, "r", encoding="utf-8") as f:
                    fixture_data = json.load(f)
                if mode == "morning":
                    tasks = [parse_task(p) for p in fixture_data.get("tasks", [])]
                    overdue = [parse_task(p) for p in fixture_data.get("overdue", [])]
                    text = render_briefing(tasks, overdue, today_str)
                else:
                    completed = [parse_task(p) for p in fixture_data.get("completed", [])]
                    in_progress = [parse_task(p) for p in fixture_data.get("in_progress", [])]
                    todo = [parse_task(p) for p in fixture_data.get("todo", [])]
                    text = render_evening_review(completed, in_progress, todo, today_str)
            else:
                data_source_id = get_env("NOTION_DATA_SOURCE_ID", DEFAULT_DATA_SOURCE_ID)
                token = get_notion_token()
                text, _ = build_message(mode, today_str, day_todo, data_source_id, token)

            sys.stdout.write(text)
            return 0
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1

    # Acquire global ledger lock for entire non-dry-run execution (persistent inode, no unlink)
    ledger_lock_path = state_dir / LEDGER_LOCK_FILE
    ledger_lock_fd = os.open(ledger_lock_path, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(ledger_lock_fd, fcntl.LOCK_EX)
    except Exception as e:
        os.close(ledger_lock_fd)
        print(f"Failed to acquire global ledger lock: {e}", file=sys.stderr)
        return 1

    # Exclusive non-blocking lock on $DA_STATE_DIR/lock-<mode>-<date>
    lock_path = get_lock_path(state_dir, mode, today_str)
    lock_fd = acquire_lock(lock_path)
    if lock_fd is None:
        # Lock held by another process -> release global ledger lock and exit 0 silently
        release_lock(ledger_lock_fd)
        return 0

    try:
        # Check ledger under lock, fail-closed on corrupt ledger (do not send)
        try:
            ledger = read_ledger(ledger_path)
        except CorruptLedgerError as e:
            print(f"Fail-closed: corrupt ledger detected, delivery blocked: {e}", file=sys.stderr)
            return 1

        entry = ledger.get(ledger_key, {})

        if not args.force:
            status = entry.get("status")
            if status == "sent":
                # Evening sent repair check: if evening was sent but pending is missing, repair without resending
                if mode == "evening":
                    if not _repair_evening_pending(today_str, chat_id, thread_id, owner_user_id, entry):
                        return 1
                # Idempotent re-run: silent exit 0
                return 0
            elif status == "ambiguous":
                print("ambiguous previous delivery; verify manually, use --force to resend", file=sys.stderr)
                return 2

        attempts = entry.get("attempts", 0) + 1

        # Query Notion or read fixture
        try:
            if args.fixture_file:
                with open(args.fixture_file, "r", encoding="utf-8") as f:
                    fixture_data = json.load(f)
                if mode == "morning":
                    tasks = [parse_task(p) for p in fixture_data.get("tasks", [])]
                    overdue = [parse_task(p) for p in fixture_data.get("overdue", [])]
                    text = render_briefing(tasks, overdue, today_str)
                    raw_ids = [t["id"] for t in tasks if t.get("id")] + [t["id"] for t in overdue if t.get("id")]
                else:
                    completed = [parse_task(p) for p in fixture_data.get("completed", [])]
                    in_progress = [parse_task(p) for p in fixture_data.get("in_progress", [])]
                    todo = [parse_task(p) for p in fixture_data.get("todo", [])]
                    text = render_evening_review(completed, in_progress, todo, today_str)
                    raw_ids = (
                        [t["id"] for t in completed if t.get("id")]
                        + [t["id"] for t in in_progress if t.get("id")]
                        + [t["id"] for t in todo if t.get("id")]
                    )
                seen = set()
                task_ids = []
                for tid in raw_ids:
                    if tid not in seen:
                        seen.add(tid)
                        task_ids.append(tid)
            else:
                data_source_id = get_env("NOTION_DATA_SOURCE_ID", DEFAULT_DATA_SOURCE_ID)
                token = get_notion_token()
                text, task_ids = build_message(mode, today_str, day_todo, data_source_id, token)

        except Exception as e:
            ledger[ledger_key] = {
                "status": "failed",
                "message_ids": [],
                "attempts": attempts,
                "task_ids": [],
                "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
            write_ledger_atomic(ledger_path, ledger)
            print(f"Error: {e}", file=sys.stderr)
            return 1

        # Telegram delivery credentials
        try:
            telegram_token = get_telegram_token()
        except RuntimeError as e:
            ledger[ledger_key] = {
                "status": "failed",
                "message_ids": [],
                "attempts": attempts,
                "task_ids": task_ids,
                "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
            write_ledger_atomic(ledger_path, ledger)
            print(f"Error: {e}", file=sys.stderr)
            return 1

        # WRITE-AHEAD: record status 'ambiguous' before first send (crash/kill blocks rerun)
        # Store only task_ids in ledger for repair (no private task titles/text)
        ledger[ledger_key] = {
            "status": "ambiguous",
            "message_ids": [],
            "attempts": attempts,
            "task_ids": task_ids,
            "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        write_ledger_atomic(ledger_path, ledger)

        delivery_text = strip_bold_markers(text)

        delivery_status, message_ids = send_telegram_message(
            telegram_token,
            chat_id,
            thread_id,
            delivery_text,
            telegram_api_base,
        )

        if delivery_status == "sent":
            # Evening check-in hook: create pending BEFORE updating ledger to sent
            if mode == "evening":
                try:
                    import pending_checkin

                    pending_checkin.create_pending(
                        date=today_str,
                        chat_id=str(chat_id),
                        thread_id=str(thread_id),
                        owner_user_id=str(owner_user_id),
                        task_ids=task_ids,
                        question="Evening check-in",
                        message_ids=message_ids,
                    )
                except Exception as e:
                    print(f"pending not stored: {e}", file=sys.stderr)
                    # Do not mark sent if pending failed to persist
                    ledger[ledger_key] = {
                        "status": "ambiguous",
                        "message_ids": message_ids,
                        "attempts": attempts,
                        "task_ids": task_ids,
                        "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    }
                    write_ledger_atomic(ledger_path, ledger)
                    return 1

                # Schedule escalation triggers for evening check-in (19:45, 20:15, 21:00)
                try:
                    import shutil
                    import subprocess
                    real_today_str, _ = get_wib_today()
                    if today_str >= real_today_str:
                        agy_tg_bin = os.environ.get("AGY_TG_BIN") or "/home/agentops/.hermes/agy-tg/bin/agy-tg"
                        if os.path.isfile(agy_tg_bin) and os.access(agy_tg_bin, os.X_OK):
                            cron_prefix = [agy_tg_bin, "cron", "create"]
                        else:
                            cron_prefix = [shutil.which("agy-tg") or "hermes", "cron", "create"]
                        for sched_str, jname in [
                            (f"{today_str}T19:45:00", f"evening-escalate-1945-{today_str}"),
                            (f"{today_str}T20:15:00", f"evening-escalate-2015-{today_str}"),
                            (f"{today_str}T21:00:00", f"evening-escalate-2100-{today_str}"),
                        ]:
                            res = subprocess.run(
                                cron_prefix + [
                                    sched_str,
                                    "--name", jname,
                                    "--script", "da-evening-escalation.py",
                                    "--no-agent", "--deliver", "local",
                                ],
                                capture_output=True,
                                text=True,
                                check=False,
                            )
                            if res.returncode != 0:
                                detail = (res.stderr or res.stdout or "").strip()
                                raise RuntimeError(f"cron create {jname} exited {res.returncode}: {detail}")
                except Exception as esc_err:
                    print(f"Failed to schedule escalation: {esc_err}", file=sys.stderr)
                    ledger[ledger_key] = {
                        "status": "ambiguous",
                        "message_ids": message_ids,
                        "attempts": attempts,
                        "task_ids": task_ids,
                        "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    }
                    write_ledger_atomic(ledger_path, ledger)
                    return 1

            ledger[ledger_key] = {
                "status": "sent",
                "message_ids": message_ids,
                "attempts": attempts,
                "task_ids": task_ids,
                "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
            write_ledger_atomic(ledger_path, ledger)
            return 0

        elif delivery_status == "ambiguous":
            ledger[ledger_key] = {
                "status": "ambiguous",
                "message_ids": message_ids,
                "attempts": attempts,
                "task_ids": task_ids,
                "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
            write_ledger_atomic(ledger_path, ledger)
            print("ambiguous previous delivery; verify manually, use --force to resend", file=sys.stderr)
            return 2

        else:  # failed (no chunks reached destination)
            ledger[ledger_key] = {
                "status": "failed",
                "message_ids": message_ids,
                "attempts": attempts,
                "task_ids": task_ids,
                "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
            write_ledger_atomic(ledger_path, ledger)
            print("Telegram delivery failed", file=sys.stderr)
            return 1

    finally:
        release_lock(lock_fd)
        release_lock(ledger_lock_fd)


if __name__ == "__main__":
    sys.exit(main())
