#!/usr/bin/env python3
"""
Session Registry Manager for Hermes Agent (Ujang VM111)
Automated indexing, reconciliation, and query of Telegram topics and native sessions.
Preserves existing project-notes/INDEX.md content while providing an authoritative registry.
"""

import os
import sys
import json
import sqlite3
import fcntl
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple

HERMES_HOME = Path(os.environ.get("HERMES_HOME", Path.home() / ".hermes"))
INDEX_PATH = HERMES_HOME / "project-notes" / "INDEX.md"
LOCK_PATH = HERMES_HOME / "project-notes" / "INDEX.md.lock"
STATE_DB_PATH = HERMES_HOME / "state.db"
WIB = timezone(timedelta(hours=7))

TOPIC_CONFIG_MAP = {
    ("-1004325835124", "1"): {"name": "Projects / Settings & Watchdog (Topic 1)", "code": "PRJ1"},
    ("-1004325835124", "2"): {"name": "Projects / PA Sketchbook (Topic 2)", "code": "PRJ2"},
    ("-1004325835124", "5"): {"name": "Projects / canoPi Desktop (Topic 5)", "code": "PRJ5"},
    ("-1004325835124", "8"): {"name": "Projects / Khatmine (Topic 8)", "code": "PRJ8"},
    ("-1004421355449", "5"): {"name": "Ujang Daily / Daily Assistant", "code": "DA"},
    ("-1004421355449", "6"): {"name": "Ujang Daily / Daily Briefing", "code": "DB"},
    ("-1004421355449", "1"): {"name": "Ujang Daily / General", "code": "DG"},
    ("-5327996327", None): {"name": "Projects (Legacy Basic Group)", "code": "PRJ-LEGACY"},
}


def format_wib(timestamp: Optional[float]) -> str:
    if not timestamp:
        return "UNKNOWN"
    dt = datetime.fromtimestamp(timestamp, tz=WIB)
    return dt.strftime("%Y-%m-%d %H:%M WIB")


def get_db_connection() -> sqlite3.Connection:
    uri = f"file:{STATE_DB_PATH}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def load_authoritative_state() -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Read gateway_routing and telegram sessions from state.db."""
    conn = get_db_connection()
    cursor = conn.cursor()

    active_by_topic: Dict[str, Any] = {}
    cursor.execute("SELECT session_key, entry_json, updated_at FROM gateway_routing")
    for row in cursor.fetchall():
        try:
            entry = json.loads(row["entry_json"])
            origin = entry.get("origin", {})
            platform = origin.get("platform") or "telegram"
            chat_id = str(origin.get("chat_id") or "")
            thread_id = str(origin.get("thread_id")) if origin.get("thread_id") is not None else None
            session_id = entry.get("session_id")
            if chat_id and session_id:
                topic_key = f"{platform}:{chat_id}:{thread_id}" if thread_id else f"{platform}:{chat_id}"
                active_by_topic[topic_key] = {
                    "session_id": session_id,
                    "chat_id": chat_id,
                    "thread_id": thread_id,
                    "platform": platform,
                    "chat_name": origin.get("chat_name") or "",
                    "chat_topic": origin.get("chat_topic"),
                    "updated_at": row["updated_at"],
                }
        except Exception:
            continue

    cursor.execute("""
        SELECT id, source, chat_id, thread_id, display_name, title, started_at, ended_at, message_count
        FROM sessions
        WHERE source = 'telegram'
        ORDER BY started_at ASC
    """)
    all_tg_sessions = [dict(r) for r in cursor.fetchall()]
    conn.close()

    return active_by_topic, all_tg_sessions


def parse_existing_index(content: str) -> Dict[str, Any]:
    """Extract preserved blocks and any existing aliases from INDEX.md."""
    res = {
        "header_and_locator": "",
        "tail_sections": "",
        "existing_aliases": {},
        "existing_notes": {},
    }

    marker = "## Telegram Topics & Session Registry"
    if marker in content:
        parts = content.split(marker, 1)
        res["header_and_locator"] = parts[0].rstrip() + "\n\n"

        tail_match = re.search(r"\n(## Catatan otoritas / konflik sumber.*)", parts[1], re.DOTALL)
        if tail_match:
            res["tail_sections"] = tail_match.group(1).strip()
        else:
            tail_match2 = re.search(r"\n(## Aturan pemeliharaan.*)", parts[1], re.DOTALL)
            if tail_match2:
                res["tail_sections"] = tail_match2.group(1).strip()
            else:
                res["tail_sections"] = ""

        alias_pattern = re.compile(r"\|\s*`([^`]+)`\s*\|\s*`?([0-9a-zA-Z_]+)`?\s*\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|")
        for match in alias_pattern.finditer(parts[1]):
            alias = match.group(1).strip()
            sess_id = match.group(2).strip()
            note = match.group(6).strip()
            if sess_id and sess_id != "ID Native Hermes":
                res["existing_aliases"][sess_id] = alias
                if note and note not in {"Catatan", "Belum diringkas", "-"}:
                    res["existing_notes"][sess_id] = note
    else:
        # Split before "## Catatan otoritas / konflik sumber"
        split_match = re.search(r"\n(## Catatan otoritas / konflik sumber.*)", content, re.DOTALL)
        if split_match:
            res["header_and_locator"] = content[:split_match.start()].rstrip() + "\n\n"
            res["tail_sections"] = split_match.group(1).strip()
        else:
            res["header_and_locator"] = content.rstrip() + "\n\n"
            res["tail_sections"] = ""

    return res


def build_registry_data(
    active_by_topic: Dict[str, Any],
    all_tg_sessions: List[Dict[str, Any]],
    existing_aliases: Dict[str, str],
    existing_notes: Dict[str, str],
) -> Dict[str, Any]:
    """Organize sessions into groups/topics with stable monotonic aliases."""
    topics_data: Dict[str, Dict[str, Any]] = {}
    legacy_dm_sessions: List[Dict[str, Any]] = []

    for (chat_id, thread_id), meta in TOPIC_CONFIG_MAP.items():
        topic_key = f"telegram:{chat_id}:{thread_id}" if thread_id else f"telegram:{chat_id}"
        topics_data[topic_key] = {
            "key": topic_key,
            "chat_id": chat_id,
            "thread_id": thread_id,
            "name": meta["name"],
            "code": meta["code"],
            "sessions": [],
            "now_session": None,
        }

    alias_counters: Dict[str, int] = {}
    for s_id, al in existing_aliases.items():
        m = re.match(r"^([A-Z0-9\-]+)-S(\d+)$", al)
        if m:
            code, num = m.group(1), int(m.group(2))
            alias_counters[code] = max(alias_counters.get(code, 0), num)

    def get_or_create_alias(code: str, sess_id: str) -> str:
        if sess_id in existing_aliases:
            return existing_aliases[sess_id]
        cur = alias_counters.get(code, 0) + 1
        alias_counters[code] = cur
        al = f"{code}-S{cur:02d}"
        existing_aliases[sess_id] = al
        return al

    for s in all_tg_sessions:
        s_id = s["id"]
        chat_id = str(s.get("chat_id") or "")
        thread_id = str(s.get("thread_id")) if s.get("thread_id") is not None else None
        started_at = s.get("started_at")
        ended_at = s.get("ended_at")
        title = (s.get("title") or "").strip()
        if title and title != "None" and (not existing_notes.get(s_id) or existing_notes.get(s_id) in {"Initial connection test #3", "Initial connection test #2", "Initial connection test", "Tentukan topik pembahasan", "Belum diringkas"}):
            note = title
        else:
            note = existing_notes.get(s_id) or title or "Belum diringkas"

        topic_key = f"telegram:{chat_id}:{thread_id}" if thread_id else f"telegram:{chat_id}"

        if topic_key in topics_data:
            t_data = topics_data[topic_key]
            alias = get_or_create_alias(t_data["code"], s_id)
            is_active = False
            active_info = active_by_topic.get(topic_key)
            if active_info and active_info["session_id"] == s_id:
                is_active = True

            sess_entry = {
                "alias": alias,
                "session_id": s_id,
                "status": "NOW" if is_active else "ARSIP",
                "started_wib": format_wib(started_at),
                "ended_wib": format_wib(ended_at) if ended_at else "—",
                "note": note,
                "evidence": "Hermes gateway_routing / state.db",
                "started_at": started_at or 0,
            }
            t_data["sessions"].append(sess_entry)
            if is_active:
                t_data["now_session"] = sess_entry
        else:
            # DM or unassigned group session
            dm_code = f"DM-{thread_id}" if thread_id else "DM-ROOT"
            alias = get_or_create_alias(dm_code, s_id)
            is_active = False
            active_info = active_by_topic.get(topic_key)
            if active_info and active_info["session_id"] == s_id:
                is_active = True

            legacy_dm_sessions.append({
                "alias": alias,
                "session_id": s_id,
                "topic_key": topic_key,
                "status": "NOW" if is_active else "ARSIP",
                "started_wib": format_wib(started_at),
                "ended_wib": format_wib(ended_at) if ended_at else "—",
                "note": note,
                "evidence": "Hermes state.db / transcript",
                "started_at": started_at or 0,
            })

    for t_data in topics_data.values():
        if t_data["sessions"] and not t_data["now_session"]:
            # Fallback: if gateway_routing did not mark active, pick latest as NOW
            t_data["sessions"][-1]["status"] = "NOW"
            t_data["now_session"] = t_data["sessions"][-1]

    return {
        "topics_data": topics_data,
        "legacy_dm_sessions": legacy_dm_sessions,
    }


def render_markdown(
    parsed_base: Dict[str, Any],
    registry_data: Dict[str, Any],
) -> str:
    topics_data = registry_data["topics_data"]
    legacy_dm_sessions = registry_data["legacy_dm_sessions"]
    now_wib = datetime.now(tz=WIB).strftime("%Y-%m-%d %H:%M WIB")

    lines = []
    lines.append("## Telegram Topics & Session Registry")
    lines.append("")
    lines.append(f"> Diperbarui otomatis: {now_wib} | Sumber: Native Hermes state.db & gateway_routing | Status: OK")
    lines.append("")
    lines.append("### 1. Ringkasan Topik & Sesi Aktif (NOW)")
    lines.append("")
    lines.append("| Project / Topic | Telegram Topic Key | Session NOW | ID Native Hermes | Jumlah | Catatan singkat terakhir | Updated WIB |")
    lines.append("|---|---|---|---|---:|---|---|")

    for t_key, t in topics_data.items():
        now_sess = t["now_session"]
        now_alias = f"`{now_sess['alias']}`" if now_sess else "`UNKNOWN`"
        now_id = f"`{now_sess['session_id']}`" if now_sess else "`UNKNOWN`"
        count = len(t["sessions"])
        note = now_sess["note"] if now_sess else "Belum ada sesi"
        time_str = now_sess["started_wib"] if now_sess else "UNKNOWN"
        lines.append(f"| {t['name']} | `{t_key}` | {now_alias} | {now_id} | {count} | {note} | {time_str} |")

    lines.append("")
    lines.append("### 2. Riwayat Sesi per Topik")
    lines.append("")

    for t_key, t in topics_data.items():
        lines.append(f"#### {t['name']} (`{t_key}`)")
        lines.append("")
        if not t["sessions"]:
            lines.append("*Belum ada sesi tercatat.*")
            lines.append("")
            continue

        lines.append("| Alias | Native Session ID | Status | Mulai WIB | Akhir WIB | Ringkasan 1 baris | Asal bukti |")
        lines.append("|---|---|---|---|---|---|---|")
        # Newest first
        for s in sorted(t["sessions"], key=lambda x: x["started_at"], reverse=True):
            lines.append(f"| `{s['alias']}` | `{s['session_id']}` | {s['status']} | {s['started_wib']} | {s['ended_wib']} | {s['note']} | {s['evidence']} |")
        lines.append("")

    lines.append("### 3. Unassigned / Legacy DM Sessions")
    lines.append("")
    lines.append("> Sesi historis 1-on-1 DM Telegram (`chat_id: 931592129`). Dipertahankan sebagai arsip, tidak dipindahkan ke grup.")
    lines.append("")
    lines.append("| Alias | Native Session ID | Telegram Key | Status | Mulai WIB | Ringkasan 1 baris | Asal bukti |")
    lines.append("|---|---|---|---|---|---|---|")

    # Show all legacy DM sessions
    for s in sorted(legacy_dm_sessions, key=lambda x: x["started_at"], reverse=True):
        lines.append(f"| `{s['alias']}` | `{s['session_id']}` | `{s['topic_key']}` | {s['status']} | {s['started_wib']} | {s['note']} | {s['evidence']} |")

    lines.append("")
    lines.append("### 4. Metadata & Housekeeping Registry")
    lines.append("")
    lines.append("- **Registry source:** Native Hermes session store (`state.db`) & gateway routing table (`gateway_routing`). File `INDEX.md` adalah proyeksi/cache deterministik.")
    lines.append("- **Active routing:** Per `(profile, platform=telegram, chat_id, thread_id)`. Tiap forum topic supergroup terisolasi permanen.")
    lines.append(f"- **Last sync:** {now_wib} | **Sync status:** `OK` | **Last error:** `None`")
    lines.append("- **Legend:** `NOW` = Terikat aktif ke Topic saat ini; `ARSIP` = Riwayat historis; `UNKNOWN` = Belum teridentifikasi; `RESTORED` = Sesi lama diikat kembali.")
    lines.append("- **Housekeeping rules:** Penulisan atomik via `INDEX.md.tmp` + `os.replace`, eksklusif dengan flock `INDEX.md.lock`. Jangan edit manual tabel ini saat gateway aktif.")
    lines.append("- **CLI Query:** Cek status aktif kapan saja dengan `python3 ~/.hermes/scripts/session_registry_manager.py current`.")
    lines.append("")

    registry_block = "\n".join(lines)

    result = parsed_base["header_and_locator"] + registry_block + "\n"
    if parsed_base["tail_sections"]:
        result += parsed_base["tail_sections"] + "\n"

    return result


def sync_registry(index_path: Path = INDEX_PATH) -> bool:
    """Execute atomic reconciliation of INDEX.md with authoritative runtime state."""
    index_path.parent.mkdir(parents=True, exist_ok=True)
    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(LOCK_PATH, "w") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            content = index_path.read_text(encoding="utf-8") if index_path.exists() else ""
            parsed = parse_existing_index(content)
            active_by_topic, all_tg_sessions = load_authoritative_state()
            reg_data = build_registry_data(
                active_by_topic,
                all_tg_sessions,
                parsed["existing_aliases"],
                parsed["existing_notes"],
            )
            new_content = render_markdown(parsed, reg_data)

            # Verification assertions before writing
            assert "## Registry proyek" in new_content, "Missing Registry proyek"
            assert "## Telegram Topics & Session Registry" in new_content, "Missing new section"
            assert "## Catatan otoritas / konflik sumber" in new_content, "Missing Catatan otoritas"

            tmp_path = index_path.parent / f".{index_path.name}.tmp"
            tmp_path.write_text(new_content, encoding="utf-8")
            os.replace(tmp_path, index_path)
            return True
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def get_current_info(chat_id: Optional[str] = None, thread_id: Optional[str] = None) -> str:
    """Answer 'session berapa sekarang?' with verified data."""
    active_by_topic, _ = load_authoritative_state()

    if chat_id:
        target_key = f"telegram:{chat_id}:{thread_id}" if thread_id else f"telegram:{chat_id}"
        binding = active_by_topic.get(target_key)
        if not binding:
            return f"Topic {target_key} | Belum terikat session aktif | Status indeks: OK"
        sess_id = binding["session_id"]
        # Look up alias from INDEX.md
        alias = "NOW"
        if INDEX_PATH.exists():
            text = INDEX_PATH.read_text(encoding="utf-8")
            m = re.search(r"\|\s*`([^`]+)`\s*\|\s*`" + re.escape(sess_id) + r"`", text)
            if m:
                alias = m.group(1)
        name = TOPIC_CONFIG_MAP.get((chat_id, thread_id), {}).get("name") or binding.get("chat_name") or target_key
        time_str = format_wib(binding.get("updated_at"))
        return f"{name} | {alias} | native Hermes ID {sess_id} | mulai {time_str} | status indeks OK"
    else:
        # List all active project topics
        res = []
        for (c_id, t_id), meta in TOPIC_CONFIG_MAP.items():
            t_key = f"telegram:{c_id}:{t_id}" if t_id else f"telegram:{c_id}"
            b = active_by_topic.get(t_key)
            if b:
                s_id = b["session_id"]
                res.append(f"{meta['name']} ({t_key}): native ID {s_id}")
        return "\n".join(res) if res else "Tidak ada topic aktif ditemukan."


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "sync"
    if action == "sync":
        ok = sync_registry()
        print("SYNC OK" if ok else "SYNC FAILED")
    elif action == "current":
        cid = sys.argv[2] if len(sys.argv) > 2 else None
        tid = sys.argv[3] if len(sys.argv) > 3 else None
        print(get_current_info(cid, tid))
    else:
        print(f"Unknown action: {action}")
