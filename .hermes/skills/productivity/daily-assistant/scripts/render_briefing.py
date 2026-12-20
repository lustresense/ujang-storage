#!/usr/bin/env python3
"""
render_briefing.py - Read-only Notion query utility with daily briefing/evening review rendering.

Features:
- Read-only querying against Notion Database / Data Source API.
- Default mode: --dry-run (renders to stdout; does not write to disk or deliver anywhere).
- Strict API error handling (fails gracefully with sanitized error messages, never leaking secrets).
- Automatic cursor-based pagination handling.
- Stable deterministic sorting by stack order, priority, deadline, timeline, and task name.
- Daily briefing and evening review rendering modes.
- Never outputs environment credentials / tokens.
"""

import argparse
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_DATA_SOURCE_ID = "29d27120-1743-812f-84ea-000b32c43c64"
NOTION_VERSION = "2025-09-03"

# Schema Property IDs as specified
PROP_TIMELINE = "E%7DXp"
PROP_DEADLINE = "w%5DGj"
PROP_DAY = "ukk%7B"
PROP_STATUS = "Status"
PROP_STATUS_ID = "qpaC"
PROP_PRIORITY = "f%7Dt%60"

# Indonesian localization mappings
MONTH_NAME_INDONESIAN = {
    1: "Jan",
    2: "Feb",
    3: "Mar",
    4: "Apr",
    5: "Mei",
    6: "Jun",
    7: "Jul",
    8: "Agu",
    9: "Sep",
    10: "Okt",
    11: "Nov",
    12: "Des",
}

MAX_ACTIVE_TASKS = int(os.environ.get("DA_MAX_ACTIVE_TASKS", "5"))
MAX_CHAR_BUDGET = 1400
MAX_TITLE_LEN = 100
MAX_STACK_LEN = 35

DETAIL_NOTE = 'Detail lengkap tetap di Notion; balas "detail" bila perlu.'

# Indonesian short date format: "Sen, 26 Okt 2026"
def format_short_date_indonesian(date_str: str) -> str:
    """Format YYYY-MM-DD to short Indonesian: 'Sen, 26 Okt 2026'."""
    try:
        dt = datetime.date.fromisoformat(date_str)
        day_en = dt.strftime("%A").upper()
        day_id = DAY_NAME_INDONESIAN.get(day_en, day_en[:3])
        month_id = MONTH_NAME_INDONESIAN.get(dt.month, str(dt.month))
        return f"{day_id[:3]}, {dt.day} {month_id} {dt.year}"
    except Exception:
        return date_str

# Canonical Stack mapping
STACK_ID_MAP = {
    "3cf27120-1743-8092-beb8-cddba2034417": "Computer Vision",
    "3e427120-1743-802f-8ee0-dc0ac6f480f5": "MPP Gen AI",
    "3cf27120-1743-8056-8fda-d7a7ac20affc": "MPP Digital Marketing",
    "3ba27120-1743-801b-acb4-c92edef789bd": "Research Team",
    "39527120-1743-8006-b113-f4f723d479f6": "Personal",
    "32327120-1743-8040-86c3-eb9db4350304": "Fovene",
    "32327120-1743-8063-a670-e75796bea5fb": "Final Task",
    "32327120-1743-80b8-844d-ea8089b98b80": "Diskominfo Internship",
}

STACK_DISPLAY_ORDER = [
    "Computer Vision",
    "MPP Gen AI",
    "MPP Digital Marketing",
    "Research Team",
    "Final Task",
    "Personal",
    "Fovene",
    "Diskominfo Internship",
    "Uncategorized",
    "Unknown",
]

DAY_NAME_INDONESIAN = {
    "MONDAY": "Senin",
    "TUESDAY": "Selasa",
    "WEDNESDAY": "Rabu",
    "THURSDAY": "Kamis",
    "FRIDAY": "Jumat",
    "SATURDAY": "Sabtu",
    "SUNDAY": "Minggu",
}

PRIORITY_RANK = {
    "1. High": 1,
    "High": 1,
    "2. Medium": 2,
    "Medium": 2,
    "3. Low": 3,
    "Low": 3,
}


def get_notion_token() -> str:
    """Retrieve Notion API token from environment or ~/.hermes/.env without printing."""
    token = os.environ.get("NOTION_API_TOKEN") or os.environ.get("NOTION_API_KEY")
    if token:
        return token.strip()

    env_path = os.path.expanduser("~/.hermes/.env")
    if os.path.exists(env_path):
        try:
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("NOTION_API_KEY=") or line.startswith("NOTION_API_TOKEN="):
                        val = line.split("=", 1)[1].strip()
                        if val:
                            return val
        except Exception as e:
            raise RuntimeError(f"Failed to read environment configuration: {e}")

    raise RuntimeError("Missing Notion API credentials in NOTION_API_TOKEN / NOTION_API_KEY")


def get_notion_api_base() -> str:
    """Get Notion API base URL from environment override."""
    return os.environ.get("DA_NOTION_API_BASE", "https://api.notion.com").rstrip("/")


def query_data_source_paginated(
    data_source_id: str,
    token: str,
    filter_payload: Optional[Dict[str, Any]] = None,
    sorts_payload: Optional[List[Dict[str, Any]]] = None,
    page_size: int = 100,
) -> List[Dict[str, Any]]:
    """Execute paginated Notion query with strict API error handling and retries."""
    base_url = get_notion_api_base()
    url = f"{base_url}/v1/data_sources/{data_source_id}/query"
    headers = {
        "Authorization": f"Bearer {token}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json",
    }

    all_results: List[Dict[str, Any]] = []
    has_more = True
    start_cursor: Optional[str] = None

    while has_more:
        body: Dict[str, Any] = {"page_size": min(page_size, 100)}
        if filter_payload:
            body["filter"] = filter_payload
        if sorts_payload:
            body["sorts"] = sorts_payload
        if start_cursor:
            body["start_cursor"] = start_cursor

        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers=headers,
            method="POST",
        )

        # Retry counters
        retries_429 = 0
        retries_5xx = 0
        delays_5xx = [float(x) for x in os.environ.get("DA_RETRY_DELAYS", "2,4").split(",")]

        while True:
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    resp_data = json.loads(resp.read().decode("utf-8"))
                break  # success
            except urllib.error.HTTPError as e:
                error_body = ""
                try:
                    raw_body = e.read().decode("utf-8", errors="replace")
                    parsed_err = json.loads(raw_body)
                    error_body = parsed_err.get("message", raw_body)
                except Exception:
                    pass

                if e.code in (401, 403):
                    raise RuntimeError("Notion auth failed (HTTP 401)")
                elif e.code == 429:
                    # Honor Retry-After header, cap at 30s
                    retry_after = None
                    try:
                        ra_header = e.headers.get("Retry-After")
                        if ra_header is not None:
                            retry_after = min(int(ra_header), 30)
                    except Exception:
                        pass
                    if retries_429 < 3:
                        retries_429 += 1
                        if retry_after is not None:
                            time.sleep(retry_after)
                        else:
                            time.sleep(2 ** retries_429)
                        continue
                    raise RuntimeError("Notion API rate limited (HTTP 429)")
                elif 500 <= e.code < 600:
                    if retries_5xx < len(delays_5xx):
                        delay = delays_5xx[retries_5xx]
                        retries_5xx += 1
                        time.sleep(delay)
                        continue
                    raise RuntimeError(f"Notion API server error (HTTP {e.code})")
                else:
                    raise RuntimeError(f"Notion API query error HTTP {e.code}: {error_body}")
            except urllib.error.URLError as e:
                if retries_5xx < len(delays_5xx):
                    delay = delays_5xx[retries_5xx]
                    retries_5xx += 1
                    time.sleep(delay)
                    continue
                raise RuntimeError(f"Notion API network error: {e.reason}")
            except Exception as e:
                if retries_5xx < len(delays_5xx):
                    delay = delays_5xx[retries_5xx]
                    retries_5xx += 1
                    time.sleep(delay)
                    continue
                raise RuntimeError(f"Unexpected error querying Notion API: {e}")

        if resp_data.get("object") != "list":
            code = resp_data.get("code", "unknown_error")
            msg = resp_data.get("message", "API response object is not list")
            raise RuntimeError(f"Notion API returned non-list object ({code}): {msg}")

        results = resp_data.get("results", [])
        all_results.extend(results)

        has_more = bool(resp_data.get("has_more"))
        start_cursor = resp_data.get("next_cursor")

    return all_results


def parse_task(page: Dict[str, Any]) -> Dict[str, Any]:
    """Parse task page into structured fields for sorting and rendering."""
    props = page.get("properties", {})

    # Title / Name
    title_list = props.get("Name", {}).get("title", [])
    if not title_list and "title" in props:
        title_list = props.get("title", {}).get("title", [])
    name = title_list[0].get("plain_text", "Untitled") if title_list else "Untitled"

    # Status
    status_obj = props.get("Status", {}).get("status") or props.get(PROP_STATUS_ID, {}).get("status") or {}
    status = status_obj.get("name", "To-do")

    # Priority
    prio_obj = props.get("Priority", {}).get("select") or props.get(PROP_PRIORITY, {}).get("select") or {}
    priority = prio_obj.get("name", "2. Medium")

    # Day to-do
    day_obj = props.get("Day to-do", {}).get("select") or props.get(PROP_DAY, {}).get("select") or {}
    day_todo = day_obj.get("name", "")

    # Place
    place_list = props.get("Place", {}).get("multi_select", [])
    place = place_list[0].get("name", "Flexible") if place_list else "Flexible"

    # Timeline
    timeline_obj = props.get("Timeline", {}).get("date") or props.get(PROP_TIMELINE, {}).get("date") or {}
    timeline_start = timeline_obj.get("start") or ""
    timeline_end = timeline_obj.get("end") or ""

    # Deadline
    deadline_obj = props.get("Deadline", {}).get("date") or props.get(PROP_DEADLINE, {}).get("date") or {}
    deadline_start = deadline_obj.get("start") or ""

    # Last edited time
    last_edited_time = page.get("last_edited_time", "")

    # Stacks relation
    stacks_list = props.get("Stacks", {}).get("relation", [])
    stack_name = "Uncategorized"
    if stacks_list:
        first_stack_id = stacks_list[0].get("id", "")
        stack_name = STACK_ID_MAP.get(first_stack_id, "Unknown")

    return {
        "id": page.get("id", ""),
        "name": name,
        "status": status,
        "priority": priority,
        "day_todo": day_todo,
        "place": place,
        "timeline_start": timeline_start,
        "timeline_end": timeline_end,
        "deadline": deadline_start,
        "last_edited_time": last_edited_time,
        "stack": stack_name,
    }


def _clean(value: Any, limit: int) -> str:
    text = " ".join(str(value or "").split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


def _local_date(value: str) -> Optional[datetime.date]:
    try:
        if "T" in value:
            dt = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
            if dt.tzinfo:
                dt = dt.astimezone(datetime.timezone(datetime.timedelta(hours=7)))
            return dt.date()
        return datetime.date.fromisoformat(value)
    except (ValueError, TypeError):
        return None


def _short_date(value: str, today: Optional[datetime.date] = None) -> str:
    dt = _local_date(value)
    if not dt:
        return "tanggal perlu diperiksa"
    suffix = f" {dt.year}" if today and dt.year != today.year else ""
    return f"{dt.day} {MONTH_NAME_INDONESIAN[dt.month]}{suffix}"


def format_task_line(task: Dict[str, Any]) -> str:
    """Plain-text, phone-friendly title and separate task metadata."""
    name = _clean(task.get("name") or "Tanpa judul", MAX_TITLE_LEN)
    stack = _clean(task.get("stack") or "Tanpa Stack", MAX_STACK_LEN)
    meta = [stack]
    if task.get("deadline"):
        meta.append("Tenggat " + _short_date(task["deadline"]))
    if task.get("timeline_start"):
        meta.append("Rencana " + _short_date(task["timeline_start"]))
    return f"• {name}\n  " + " · ".join(meta)


def stack_priority_rank(stack_name: str) -> int:
    s = (stack_name or "").strip().lower()
    if any(k in s for k in ["final task", "tugas akhir", " pa"]) or s == "pa":
        return 0
    if any(k in s for k in ["mpp", "ws ", "digmar", "digital marketing", "gen ai", "kuliah", "matkul"]):
        return 1
    if "fovene" in s:
        return 2
    if "personal" in s:
        return 3
    if "research" in s:
        return 4
    return 5


def _task_time_key(task: Dict[str, Any], today: Optional[datetime.date] = None) -> tuple:
    """Extract chronological time key in WIB for sorting within day: (match_today, has_time, time_str, priority)"""
    t_start = task.get("timeline_start") or ""
    d_start = task.get("deadline") or ""

    def parse_dt(val):
        if not val:
            return None
        try:
            if "T" in val:
                dt = datetime.datetime.fromisoformat(val.replace("Z", "+00:00"))
                zone = datetime.timezone(datetime.timedelta(hours=7))
                dt = dt.astimezone(zone) if dt.tzinfo else dt.replace(tzinfo=zone)
                return (dt.date(), dt.strftime("%H:%M"))
            d = datetime.date.fromisoformat(val[:10])
            return (d, "99:99")
        except Exception:
            return None

    dt_timeline = parse_dt(t_start)
    dt_deadline = parse_dt(d_start)

    p_rank = PRIORITY_RANK.get(task.get("priority"), 2)

    if dt_timeline and today and dt_timeline[0] == today:
        has_time = 0 if dt_timeline[1] != "99:99" else 1
        return (0, has_time, dt_timeline[1], p_rank)
    if dt_deadline and today and dt_deadline[0] == today:
        has_time = 0 if dt_deadline[1] != "99:99" else 1
        return (0, has_time, dt_deadline[1], p_rank)

    earliest_date = "9999-12-31"
    earliest_time = "99:99"
    has_time = 1
    for dt in [dt_timeline, dt_deadline]:
        if dt:
            d_str = dt[0].isoformat()
            if d_str < earliest_date:
                earliest_date = d_str
                earliest_time = dt[1]
                has_time = 0 if dt[1] != "99:99" else 1
            elif d_str == earliest_date and dt[1] < earliest_time:
                earliest_time = dt[1]
                has_time = 0 if dt[1] != "99:99" else 1

    return (1, earliest_date, has_time, earliest_time, p_rank)


def deterministic_sort_key(task: Dict[str, Any]) -> tuple:
    def date_key(value):
        dt = _local_date(value or "")
        return dt.isoformat() if dt else "9999-12-31"
    return (PRIORITY_RANK.get(task.get("priority"), 2),
            date_key(task.get("deadline")), date_key(task.get("timeline_start")),
            _clean(task.get("name"), 1000).casefold(), str(task.get("id") or ""))


def _unique_active(tasks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    result = []
    for task in tasks:
        if task.get("status") == "Done":
            continue
        key = ("id", task["id"]) if task.get("id") else ("content", json.dumps(task, sort_keys=True, ensure_ascii=False))
        if key not in seen:
            seen.add(key)
            result.append(task)
    return sorted(result, key=deterministic_sort_key)


def _clock(value: str) -> str:
    if not value or "T" not in value:
        return ""
    try:
        dt = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
        zone = datetime.timezone(datetime.timedelta(hours=7))
        dt = dt.astimezone(zone) if dt.tzinfo else dt.replace(tzinfo=zone)
        return dt.strftime("%H:%M WIB")
    except (ValueError, TypeError):
        return ""


def _deadline_relative_label(value: str, today: Optional[datetime.date]) -> str:
    date = _local_date(value)
    if not date or not today:
        return "tanggal perlu diperiksa"
    delta = (date - today).days
    return ("Hari ini" if delta == 0 else "Besok" if delta == 1 else
            f"{delta} hari lagi" if delta > 1 else f"Telat {-delta} hari")


def _urgency(task: Dict[str, Any], today: Optional[datetime.date]) -> int:
    due = _local_date(task.get("deadline", ""))
    start = _local_date(task.get("timeline_start", ""))
    end = _local_date(task.get("timeline_end", "") or task.get("timeline_start", ""))
    if today and due:
        delta = (due - today).days
        if delta < 0: return 0
        if delta == 0: return 1
        if delta <= 3: return 2
    if today and ((start and start == today) or (end and end == today)):
        return 1
    if task.get("status") == "In progress" or (today and start and end and start <= today <= end):
        return 3
    if today and end and end < today:
        return 4
    return 5


def _format_timeline(task: Dict[str, Any], today: Optional[datetime.date]) -> str:
    start = task.get("timeline_start", "")
    end = task.get("timeline_end", "")
    if not start:
        return ""
    text = "Rencana " + _short_date(start, today)
    clock = _clock(start)
    if clock:
        text += " " + clock
    if end and end != start:
        text += " – " + _short_date(end, today)
        end_clock = _clock(end)
        if end_clock:
            text += " " + end_clock
    return text


def _tree_meta(task: Dict[str, Any], today: Optional[datetime.date]) -> str:
    priority = {"1. High": "Tinggi", "2. Medium": "Sedang", "3. Low": "Rendah",
                "High": "Tinggi", "Medium": "Sedang", "Low": "Rendah"}
    parts = ["Prioritas " + priority.get(task.get("priority"), "belum ditetapkan")]
    if task.get("status") == "In progress":
        parts.append("Sedang dikerjakan")
    due = task.get("deadline", "")
    if due:
        rel = _deadline_relative_label(due, today)
        due_part = f"Tenggat {_short_date(due, today)} ({rel})"
        if _clock(due):
            due_part += f" · {_clock(due)}"
        parts.append(due_part)
    timeline = _format_timeline(task, today)
    if timeline:
        parts.append(timeline)
    if not due and not timeline:
        parts.append("Tanpa tanggal")
    if str(task.get("place", "")).strip().casefold() in ("on site", "on-site"):
        parts.append("📍 Di lokasi")
    # Preserve compact status line, put dates/location on separate lines.
    header = " · ".join(parts[:2]) if task.get("status") == "In progress" else parts[0]
    rest = parts[2:] if task.get("status") == "In progress" else parts[1:]
    lines = [header]
    for part in rest:
        if part == "📍 Di lokasi" and lines and lines[-1].startswith("Rencana "):
            lines[-1] += " · " + part
        else:
            lines.append(part)
    return "\n".join(lines)


def _render_tree(tasks: List[Dict[str, Any]], date_str: str, evening: bool) -> str:
    today = _local_date(date_str)
    active = sorted(_unique_active(tasks), key=lambda t: (_urgency(t, today), stack_priority_rank(t.get('stack')), _task_time_key(t, today), deterministic_sort_key(t)))
    date_label = (f"{list(DAY_NAME_INDONESIAN.values())[today.weekday()]}, {today.day} {MONTH_NAME_INDONESIAN[today.month]} {today.year}"
                  if today else "tanggal perlu diperiksa")
    base = [("Check-in" if evening else "Agenda") + " · " + date_label, "",
            f"{len(active)} belum selesai · {sum(t.get('status') == 'In progress' for t in active)} sedang dikerjakan"]
    if not active:
        base += ["", "Tidak ada tugas aktif dalam hasil query Notion."]
    labels = ["🔴 LEWAT TENGGAT", "🟡 AGENDA HARI INI", "🟡 MENDEKATI · H-1 s/d H-3",
              "⚪ SEDANG JALAN / RENCANA AKTIF", "⚪ RENCANA LAMA · PERLU DITINJAU", "⚪ NANTI / TANPA TANGGAL"]
    late = sum(_urgency(t, today) == 0 for t in active)
    stale = sum(bool(today and _local_date(t.get('timeline_end') or t.get('timeline_start', '')) and
                     _local_date(t.get('timeline_end') or t.get('timeline_start', '')) < today) for t in active)
    def assemble(count):
        lines = list(base)
        selected = active[:count]
        for rank, label in enumerate(labels):
            rows = [t for t in selected if _urgency(t, today) == rank]
            if not rows:
                continue
            lines += ["", label]
            stacks = {}
            for task in rows:
                # Group by raw context, truncate only presentation.
                stack = str(task.get('stack') or 'Tanpa Stack')
                stacks.setdefault(stack, []).append(task)
            sorted_stacks = sorted(
                stacks.items(),
                key=lambda it: (
                    stack_priority_rank(it[0]),
                    min(PRIORITY_RANK.get(t.get("priority"), 2) for t in it[1]),
                    it[0].casefold(),
                ),
            )
            for si, (stack, rows) in enumerate(sorted_stacks):
                last_stack = si == len(sorted_stacks) - 1
                lines.append(('└─ ' if last_stack else '├─ ') + _clean(stack, MAX_STACK_LEN))
                lead = '   ' if last_stack else '│  '
                sorted_rows = sorted(rows, key=lambda t: (_task_time_key(t, today), deterministic_sort_key(t)))
                for ti, task in enumerate(sorted_rows):
                    last = ti == len(sorted_rows) - 1
                    lines.append(lead + ('└─ ' if last else '├─ ') + _clean(task.get('name') or 'Tanpa judul', MAX_TITLE_LEN))
                    for meta in _tree_meta(task, today).splitlines():
                        lines.append(lead + ('   ' if last else '│  ') + meta)
        if len(active) > count:
            lines += ["", f"+{len(active)-count} task lainnya."]
        notes = []
        if late: notes.append(f"{late} task melewati tenggat.")
        if stale: notes.append(f"{stale} task memakai rencana lama; bukan otomatis dijadwal ulang.")
        if notes: lines += ["", " ".join(notes)]
        if evening:
            lines += ["", "Gimana progresnya hari ini? Balas nama task + selesai, lanjut, atau kendala.", "Besok mau ngerjain apa? Sebut task dan jam rencana; deadline kalau ada."]
        return "\n".join(lines) + "\n"
    visible = min(MAX_ACTIVE_TASKS, len(active))
    text = assemble(visible)
    while visible and len(text) > MAX_CHAR_BUDGET:
        visible -= 1
        text = assemble(visible)
    return text


def _render_mobile(tasks: List[Dict[str, Any]], date_str: str, evening: bool) -> str:
    return _render_tree(tasks, date_str, evening)


def render_briefing(tasks: List[Dict[str, Any]], overdue_tasks: List[Dict[str, Any]], date_str: str) -> str:
    return _render_mobile(list(tasks) + list(overdue_tasks), date_str, False)


def render_evening_review(completed_tasks: List[Dict[str, Any]], in_progress_tasks: List[Dict[str, Any]], todo_tasks: List[Dict[str, Any]], date_str: str) -> str:
    # Historical Done remains available to build_message's ID context, not printed.
    return _render_mobile(list(in_progress_tasks) + list(todo_tasks), date_str, True)


def get_wib_today(override_date: Optional[str] = None) -> Tuple[str, str]:
    """Return date string YYYY-MM-DD and Indonesian day name."""
    if override_date:
        dt = datetime.date.fromisoformat(override_date)
    else:
        # Asia/Jakarta UTC+7
        tz_wib = datetime.timezone(datetime.timedelta(hours=7))
        dt = datetime.datetime.now(tz_wib).date()

    date_str = dt.isoformat()
    day_english = dt.strftime("%A").upper()
    day_indonesian = DAY_NAME_INDONESIAN.get(day_english, "")
    return date_str, day_indonesian


def build_agenda_filter(today_str: str, day_todo: str) -> Dict[str, Any]:
    """Build the agenda OR-filter: (Day to-do = today) OR (Timeline <= today) OR (Deadline <= today)."""
    return {
        "or": [
            {"property": PROP_DAY, "select": {"equals": day_todo}},
            {"property": PROP_TIMELINE, "date": {"on_or_before": today_str}},
            {"property": PROP_DEADLINE, "date": {"on_or_before": today_str}},
        ]
    }


def run_morning_query(data_source_id: str, token: str, today_str: str, day_todo: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Execute live queries for daily morning briefing."""
    # 1. Main tasks query: agenda filter AND Status != Done
    agenda_filter = build_agenda_filter(today_str, day_todo)
    filter_main: Dict[str, Any] = {
        "and": [
            agenda_filter,
            {"property": PROP_STATUS, "status": {"does_not_equal": "Done"}},
        ]
    }
    raw_tasks = query_data_source_paginated(data_source_id, token, filter_payload=filter_main)
    tasks = [parse_task(p) for p in raw_tasks]

    # 2. Overdue query: Status != Done AND (Deadline < today OR Timeline < today)
    filter_overdue: Dict[str, Any] = {
        "and": [
            {"property": PROP_STATUS, "status": {"does_not_equal": "Done"}},
            {
                "or": [
                    {"property": PROP_DEADLINE, "date": {"before": today_str}},
                    {"property": PROP_TIMELINE, "date": {"before": today_str}},
                ]
            },
        ]
    }
    raw_overdue = query_data_source_paginated(data_source_id, token, filter_payload=filter_overdue)
    # Further filter in memory if timeline has an end date still in the future
    parsed_overdue: List[Dict[str, Any]] = []
    for p in raw_overdue:
        task_data = parse_task(p)
        tl_end = task_data.get("timeline_end")
        # If deadline is before today, definitely overdue
        dl = task_data.get("deadline")
        if dl and dl < today_str:
            parsed_overdue.append(task_data)
        elif tl_end and tl_end >= today_str:
            # Timeline end is today or in future -> not overdue
            continue
        else:
            parsed_overdue.append(task_data)

    return tasks, parsed_overdue


def run_evening_query(
    data_source_id: str, token: str, today_str: str, day_todo: str
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Execute live queries for evening review."""
    agenda_filter = build_agenda_filter(today_str, day_todo)

    # 1. Completed today: Status = Done AND agenda filter
    filter_completed: Dict[str, Any] = {
        "and": [
            {"property": PROP_STATUS, "status": {"equals": "Done"}},
            agenda_filter,
        ]
    }
    raw_completed = query_data_source_paginated(data_source_id, token, filter_payload=filter_completed)
    completed_tasks = [parse_task(p) for p in raw_completed]

    # 2. In progress: Status = In progress
    filter_in_progress: Dict[str, Any] = {
        "property": PROP_STATUS,
        "status": {"equals": "In progress"},
    }
    raw_in_progress = query_data_source_paginated(data_source_id, token, filter_payload=filter_in_progress)
    in_progress_tasks = [parse_task(p) for p in raw_in_progress]

    # 3. To-do for today: Status = To-do AND agenda filter
    filter_todo: Dict[str, Any] = {
        "and": [
            {"property": PROP_STATUS, "status": {"equals": "To-do"}},
            agenda_filter,
        ]
    }
    raw_todo = query_data_source_paginated(data_source_id, token, filter_payload=filter_todo)
    todo_tasks = [parse_task(p) for p in raw_todo]

    return completed_tasks, in_progress_tasks, todo_tasks


def build_message(mode: str, today_str: str, day_todo: str, data_source_id: str, token: str) -> Tuple[str, List[str]]:
    """Build message text and collect task IDs for the given mode."""
    if mode == "morning":
        tasks, overdue = run_morning_query(data_source_id, token, today_str, day_todo)
        text = render_briefing(tasks, overdue, today_str)
        task_ids = [t["id"] for t in tasks if t.get("id")]
        task_ids += [t["id"] for t in overdue if t.get("id")]
        # dedupe while preserving order
        seen = set()
        deduped = []
        for tid in task_ids:
            if tid not in seen:
                seen.add(tid)
                deduped.append(tid)
        return text, deduped
    elif mode == "evening":
        completed, in_progress, todo = run_evening_query(data_source_id, token, today_str, day_todo)
        text = render_evening_review(completed, in_progress, todo, today_str)
        task_ids = [t["id"] for t in completed if t.get("id")]
        task_ids += [t["id"] for t in in_progress if t.get("id")]
        task_ids += [t["id"] for t in todo if t.get("id")]
        # dedupe while preserving order
        seen = set()
        deduped = []
        for tid in task_ids:
            if tid not in seen:
                seen.add(tid)
                deduped.append(tid)
        return text, deduped
    else:
        raise ValueError(f"Invalid mode: {mode}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only Notion briefing & evening review renderer (default: dry-run, no side effects)."
    )
    parser.add_argument(
        "--mode",
        choices=["morning", "evening", "both"],
        default="morning",
        help="Rendering mode: morning (default), evening, or both.",
    )
    parser.add_argument(
        "--date",
        dest="override_date",
        default=None,
        help="Date override in YYYY-MM-DD format (default: today Asia/Jakarta).",
    )
    parser.add_argument(
        "--data-source-id",
        "--database-id",
        dest="data_source_id",
        default=DEFAULT_DATA_SOURCE_ID,
        help="Target Notion data source ID.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=True,
        help="Read-only print to stdout (default: True).",
    )
    parser.add_argument(
        "--fixture",
        dest="fixture_file",
        default=None,
        help="Load tasks from JSON fixture instead of live query (offline testing).",
    )

    args = parser.parse_args()

    try:
        today_str, day_todo = get_wib_today(args.override_date)
    except Exception as e:
        print(f"Error parsing date: {e}", file=sys.stderr)
        return 1

    try:
        if args.fixture_file:
            with open(args.fixture_file, "r", encoding="utf-8") as f:
                fixture_data = json.load(f)

            if args.mode in ("morning", "both"):
                tasks = [parse_task(p) for p in fixture_data.get("tasks", [])]
                overdue = [parse_task(p) for p in fixture_data.get("overdue", [])]
                sys.stdout.write(render_briefing(tasks, overdue, today_str))

            if args.mode in ("evening", "both"):
                completed = [parse_task(p) for p in fixture_data.get("completed", [])]
                in_progress = [parse_task(p) for p in fixture_data.get("in_progress", [])]
                todo = [parse_task(p) for p in fixture_data.get("todo", [])]
                sys.stdout.write(render_evening_review(completed, in_progress, todo, today_str))
            return 0

        # Live mode: fetch Notion credentials safely
        token = get_notion_token()

        if args.mode in ("morning", "both"):
            tasks, overdue = run_morning_query(args.data_source_id, token, today_str, day_todo)
            rendered_morning = render_briefing(tasks, overdue, today_str)
            sys.stdout.write(rendered_morning)

        if args.mode in ("evening", "both"):
            completed, in_progress, todo = run_evening_query(args.data_source_id, token, today_str, day_todo)
            rendered_evening = render_evening_review(completed, in_progress, todo, today_str)
            sys.stdout.write(rendered_evening)

        return 0

    except Exception as e:
        # Output clean error without sensitive data
        print(f"Execution error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())