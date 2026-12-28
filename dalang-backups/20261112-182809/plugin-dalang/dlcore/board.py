# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Papan pendalangan: satu pesan per percakapan yang terus disunting selama sesi aktif.

Hanya file ini yang perlu diganti: watcher ringan memperhatikan commit SQLite (termasuk
perubahan dari CLI/proses lain) lewat PRAGMA data_version. Hook tidak melakukan HTTP,
tidak ada LLM, server tambahan, atau perubahan modul Dalang lainnya. Kirim/edit/pin
tetap melalui adapter harness dan hanya dijalankan di thread latar.
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import threading
import time
from typing import Optional

from . import adapter as _adapter, paths, policy as pol_mod, scope, store

KEY = "board:"

# Watcher baru dimulai dari thread wake milik Engine, bukan dari hook atau CLI.
# Tidak menyentuh Telegram bila SQLite tidak berubah; refresh tiap menit
# hanya untuk umur wayang / transisi STALE yang bergantung pada waktu.
_WATCH_POLL_SECONDS = 0.75
_WATCH_CLOCK_SECONDS = 60.0
_update_lock = threading.RLock()
_watch_lock = threading.Lock()
_watch_thread: Optional[threading.Thread] = None
_watch_pid = 0
_retry_at: Optional[float] = None


def _request_retry(when: float) -> None:
    """Panggil dengan _update_lock dipegang; coalesce retry banyak percakapan."""
    global _retry_at
    if _retry_at is None or when < _retry_at:
        _retry_at = when


def _watch_loop() -> None:
    """Deteksi commit dari koneksi/proses lain, bukan polling semua isi database.

    SQLite PRAGMA data_version adalah counter per-koneksi yang berubah jika ada
    commit dari koneksi lain. Koneksi watcher dipakai juga untuk render/edit;
    commit board sendiri tidak memicu loop edit tanpa akhir.
    """
    con = None
    try:
        con = store.shared_conn()  # koneksi khusus thread ini
        version = con.execute("PRAGMA data_version").fetchone()[0]
        due_clock = time.monotonic() + _WATCH_CLOCK_SECONDS
        dirty = True  # tangkap perubahan antara update pertama dan watcher dimulai
        while os.getpid() == _watch_pid:
            time.sleep(_WATCH_POLL_SECONDS)
            if paths.disabled_flag().exists() or not _adapter.get().board_supported():
                continue
            try:
                new_version = con.execute("PRAGMA data_version").fetchone()[0]
                if new_version != version:
                    version = new_version
                    dirty = True
                now_mono = time.monotonic()
                with _update_lock:
                    retry_due = _retry_at is not None and time.time() >= _retry_at
                if dirty or retry_due or now_mono >= due_clock:
                    dirty = False
                    due_clock = now_mono + _WATCH_CLOCK_SECONDS
                    update(con=con)
            except Exception:
                # Gateway harus tetap hidup meski database sedang busy / token hilang.
                dirty = True
                time.sleep(2)
    finally:
        # Connection adalah thread-local store; tutup melalui thread pemilik saja.
        # store.shared_conn meng-cache koneksi, jadi jangan close di sini.
        pass


def _start_watcher() -> None:
    global _watch_thread, _watch_pid
    with _watch_lock:
        pid = os.getpid()
        if _watch_thread is not None and _watch_thread.is_alive() and _watch_pid == pid:
            return
        _watch_pid = pid
        _watch_thread = threading.Thread(target=_watch_loop, name="dalang-board-watch", daemon=True)
        _watch_thread.start()


def _esc(s) -> str:
    return html.escape(str(s or ""), quote=False)


def _fmt_age(sec: float) -> str:
    sec = max(0, int(sec))
    if sec < 60:
        return "<1m"
    if sec < 3600:
        return f"{sec // 60}m"
    return f"{sec // 3600}j{(sec % 3600) // 60:02d}m"


def active_convs(con) -> list:
    """Percakapan yang papannya harus terbuka (ada mandat berjalan atau wayang bergerak) + yang papannya masih
    terbuka (harus ditutup)."""
    out = {m.get("conv") for m in scope.mandates(con, active_only=True) if m.get("conv")}
    for r in con.execute("SELECT DISTINCT conv FROM children WHERE stopped_at IS NULL AND conv!=''").fetchall():
        out.add(r["conv"])
    for r in con.execute("SELECT k FROM meta WHERE k LIKE 'board:%'").fetchall():
        b = store.meta_get(con, r["k"]) or {}
        if b.get("open"):
            out.add(r["k"][len(KEY):])
    out.discard(scope.LOCAL)
    return sorted(out)


def is_live(con, conv: str) -> bool:
    m = scope.mandate_get(con, conv) or {}
    if m.get("status") == "active":
        return True
    return bool(con.execute("SELECT 1 FROM children WHERE stopped_at IS NULL AND conv=?", (conv,)).fetchone())


_GROUPS = (   # (judul, emoji, status kontrak)
    ("Bergerak", "▶️", ("RUNNING",)),
    ("Perlu perhatian", "⚠️", ("BLOCKED", "STALE", "ERROR")),
    ("Menunggu dibuktikan", "📤", ("RETURNED", "STOPPED")),
    ("Antre", "⏳", ("PLANNED", "QUARANTINED")),
    ("Selesai", "✅", ("VERIFIED", "ACCEPTED")),
    ("Dibatalkan", "🚫", ("CANCELLED",)),
)
_TOOL_ICON = {"write_file": "✏️", "patch": "✏️", "edit_file": "✏️", "Write": "✏️", "Edit": "✏️", "terminal": "💻",
              "Bash": "💻", "read_file": "📖", "Read": "📖", "search_files": "🔎", "Grep": "🔎",
              "web_search": "🌐", "web_fetch": "🌐", "execute_code": "🐍"}


def _tool_icon(name: str) -> str:
    if name and name in _adapter.get().spawn_tools:
        return "🎭"
    return _TOOL_ICON.get(name or "", "🔧")


def _bar(done: int, total: int, width: int = 10) -> str:
    if total <= 0:
        return ""
    n = round(width * done / total)
    return "▰" * n + "▱" * (width - n)


_EVENT_LABELS = {
    "mandate_start": "Mandat dimulai", "mandate_progress": "Dalang mencatat progres",
    "mandate_done": "Mandat diselesaikan", "mandate_stop": "Mandat dihentikan",
    "task_add": "Task ditambahkan", "bind": "Worker terhubung",
    "child_stop": "Worker berhenti", "lease_create": "Lease dibuat",
    "lease_released": "Lease dilepas", "lease_revoked": "Lease dicabut",
    "hold": "Pekerjaan ditahan (HOLD)", "unhold": "HOLD dilepas",
}


def _recent_events(con, conv: str, mandate_id: str, task_ids: set, worker_ids: set,
                   session_ids: set, limit: int = 3) -> list:
    """Event yang jelas milik percakapan ini saja; jangan bocorkan event thread lain.

    Beberapa event CLI versi ini tidak menyimpan conv/session. Perubahan state-nya
    tetap muncul di bagian mandat/task; hanya event yang bisa dipetakan dengan
    aman yang masuk ke linimasa.
    """
    found = []
    for r in store.rows(con, "SELECT id,kind,rule,task_id,session_id,tool,detail FROM events "
                              "ORDER BY id DESC LIMIT 150"):
        rule = str(r["rule"] or "")
        if not rule or rule == "board" or rule.startswith("board_"):
            continue
        related = ((r["task_id"] and r["task_id"] in (task_ids | worker_ids))
                   or (r["session_id"] and r["session_id"] in session_ids))
        if not related:
            try:
                detail = json.loads(r["detail"] or "{}")
            except (ValueError, TypeError):
                detail = {}
            if isinstance(detail, dict):
                related = (detail.get("conv") == conv
                           or (bool(mandate_id) and (detail.get("mandate") == mandate_id
                                                      or detail.get("id") == mandate_id))
                           or (isinstance(detail.get("task"), str) and detail["task"] in task_ids)
                           or (isinstance(detail.get("lease"), str) and detail["lease"] in task_ids)
                           or (isinstance(detail.get("child"), str) and detail["child"] in worker_ids))
        if not related:
            continue
        label = _EVENT_LABELS.get(rule, rule.replace("_", " "))[:48]
        if r["kind"] in ("rule_hit", "error"):
            label = "⚠️ " + label
        if r["tool"]:
            label += " · " + str(r["tool"])[:24]
        found.append((r["id"], label))
        if len(found) >= limit:
            break
    return list(reversed(found))


def _fit_lines(lines: list, limit: int = 3900) -> list:
    """Batas Bot API tanpa memotong HTML; pertahankan event/pesan terbaru di ekor."""
    if len("\n".join(lines)) <= limit:
        return lines
    tail = list(lines[-min(15, max(1, len(lines) - 1)):])
    while len("\n".join(tail)) > limit - 300 and len(tail) > 1:
        tail.pop(0)
    suffix = ["… detail lain dipersingkat"] + tail
    budget = limit - len("\n".join(suffix)) - 2
    used, keep = 0, []
    for line in lines[:-len(tail)]:
        if used + len(line) + 1 > budget:
            break
        keep.append(line)
        used += len(line) + 1
    return keep + suffix


def render(con, conv: str, now: Optional[float] = None, final: bool = False, fmt: str = "html") -> tuple:
    """(teks, hash isi tanpa jam edit). Hash mengikuti teks NYATA, termasuk tool/call,
    bukan hanya status task. fmt 'html' untuk papan chat, 'md' untuk /dalang status."""
    from . import status as _st, tasks as _t
    now = now or time.time()
    if fmt == "html":
        B = lambda x: f"<b>{_esc(x)}</b>"          # noqa: E731
        I = lambda x: f"<i>{_esc(x)}</i>"          # noqa: E731
        C = lambda x: f"<code>{_esc(x)}</code>"    # noqa: E731
        E = _esc
    else:
        B = lambda x: f"**{x}**"                   # noqa: E731
        I = lambda x: f"_{x}_"                     # noqa: E731
        C = lambda x: f"`{x}`"                     # noqa: E731
        E = lambda x: str(x or "")                 # noqa: E731
    m = scope.mandate_get(con, conv) or {}
    kids = store.rows(con, "SELECT subagent_id, lease_id, started_at, last_activity, tool_calls, last_tool, strikes, "
                           "frozen FROM children WHERE stopped_at IS NULL AND conv=? ORDER BY started_at", (conv,))
    by_task = {k["lease_id"]: k for k in kids if k["lease_id"]}
    past = store.rows(con, "SELECT lease_id, summary FROM children WHERE stopped_at IS NOT NULL AND conv=? "
                           "ORDER BY started_at DESC LIMIT 100", (conv,))
    summaries = {}
    for c in past:
        if c["lease_id"] and c["lease_id"] not in summaries:
            summaries[c["lease_id"]] = c["summary"] or ""
    out = []
    task_ids = set()
    title = (m.get("goal") or (f"mandat {m.get('id')}" if m else "wayang bergerak"))[:70]
    out.append(f"🎭 {B('DALANG')} · {E(title)}")

    if m:
        p = _t.plan(con, m["id"])
        rows = []
        for x in p:
            r = dict(con.execute("SELECT * FROM tasks WHERE id=?", (x["id"],)).fetchone())
            rows.append((x, r, _st.task_state(con, r, now)))
            task_ids.add(x["id"])
        done = sum(1 for _, _, s in rows if s in ("VERIFIED", "ACCEPTED"))
        state = {"active": "🟢 berjalan", "done": "🏁 selesai · menunggu review owner", "stuck": "🔴 MACET · butuh owner",
                 "stopped": "⏹️ dihentikan"}.get(m.get("status"), m.get("status", ""))
        el = _fmt_age(now - float(m.get("started") or now))
        out.append(f"{state} · ⏱ {E(el)}")
        if rows:
            out.append(f"{_bar(done, len(rows))}  {B(f'{done}/{len(rows)}')} task terbukti")
        if m.get("progress"):
            out.append(f"📈 {B('Progres dalang')} · {int(m['progress'])} laporan terbukti")
            if m.get("last_note"):
                out.append(f"   └ {E(str(m['last_note'])[:170])}")
        for title_g, emo, states in _GROUPS:
            grp = [t for t in rows if t[2] in states]
            if not grp:
                continue
            out.append("")
            out.append(f"{emo} {B(f'{title_g} ({len(grp)})')}")
            if title_g == "Selesai" and len(grp) > 4:
                out.append("   " + ", ".join(f"W{x['nomor']}" for x, _, _ in grp))
                continue
            for x, r, stt in grp[:8]:
                nm = f"W{x['nomor']}" + (f" ({x['peran']})" if x.get("peran") else "")
                out.append(f"  {B(nm)} · {E(x['title'][:52])}")
                k = by_task.get(x["id"])
                sub = ""
                if k:
                    ico = _tool_icon(k["last_tool"])
                    sub = (f"{E(_fmt_age(now - float(k['started_at'])))} · {k['tool_calls']} call"
                           + (f" · {ico} {E(k['last_tool'])}" if k["last_tool"] else ""))
                    if k["frozen"]:
                        sub += " · 🧊 dibekukan"
                    elif k["strikes"]:
                        sub += f" · ⚠️ {k['strikes']} teguran"
                    if stt == "STALE":
                        sub += f" · diam {E(_fmt_age(now - float(k['last_activity'])))}"
                elif stt == "PLANNED" and x["status"] == "WAITING" and x["after"]:
                    nm_of = {xx["id"]: f"W{xx['nomor']}" for xx, _, _ in rows}
                    sub = "⛓ tunggu " + ", ".join(E(nm_of.get(a, a)) for a in x["after"])
                elif stt == "PLANNED":
                    sub = "siap diturunkan"
                elif stt == "BLOCKED":
                    sub = "🛑 " + E((r.get("blocker") or "")[:70])
                elif stt == "ERROR":
                    sub = "❌ bukti gagal, perlu diulang"
                elif stt in ("RETURNED", "STOPPED"):
                    sub = "lapor selesai, belum terbukti" if stt == "RETURNED" else "berhenti tanpa laporan"
                    if summaries.get(x["id"]):
                        sub += " · " + E(summaries[x["id"]][:90])
                elif stt == "QUARANTINED":
                    sub = "🚧 menunggu wayang lama berhenti"
                if sub:
                    out.append(f"   └ {sub}")
            if len(grp) > 8:
                out.append(f"   … +{len(grp) - 8} lagi")
    loose = [k for k in kids if not k["lease_id"] or not m]
    if loose:
        out.append("")
        out.append(f"▶️ {B(f'Wayang tanpa task ({len(loose)})')}")
        for k in loose[:6]:
            ico = _tool_icon(k["last_tool"])
            out.append(f"  {C(k['subagent_id'][:10])} · {E(_fmt_age(now - float(k['started_at'])))} · {k['tool_calls']} call"
                       + (f" · {ico} {E(k['last_tool'])}" if k["last_tool"] else ""))
    # Pekerjaan Dalang/worker tidak hanya berwujud perubahan status task: tampilkan
    # jenis pesan dan event yang betul-betul terikat pada conversation ini.
    recent_msgs = store.rows(con, "SELECT id,dari,ke,jenis FROM messages WHERE conv=? "
                                  "ORDER BY id DESC LIMIT 3", (conv,))
    if recent_msgs:
        out.append("")
        out.append(f"💬 {B('Pesan terbaru')}")
        for msg in reversed(recent_msgs):
            out.append(f"  #{msg['id']} {E(msg['dari'][:24])} → {E(msg['ke'][:24])} · {E(msg['jenis'][:26])}")
    child_ids = {k["subagent_id"] for k in kids}
    session_ids = set()
    # Sertakan worker yang sudah berhenti; event terakhir mereka juga relevan.
    for c in store.rows(con, "SELECT subagent_id,session_id,parent_session_id FROM children WHERE conv=? "
                             "ORDER BY started_at DESC LIMIT 100", (conv,)):
        child_ids.add(c["subagent_id"])
        for sid in (c["session_id"], c["parent_session_id"]):
            if sid:
                session_ids.add(sid)
    if m and m.get("session_key"):
        r = con.execute("SELECT session_id FROM roots WHERE session_key=? "
                        "ORDER BY last_seen DESC LIMIT 1", (m["session_key"],)).fetchone()
        if r:
            session_ids.add(r["session_id"])
    recent = _recent_events(con, conv, m.get("id", ""), task_ids, child_ids, session_ids)
    if recent:
        out.append("")
        out.append(f"📡 {B('Event terkini')}")
        for eid, label in recent:
            out.append(f"  #{eid} {E(label)}")
    hs = scope.holds_for(con, conv)
    if hs:
        out.append("")
        for h in hs[:3]:
            who = "owner" if h.get("by", "po") in scope.OWNER_HOLDERS else "dalang"
            out.append(f"⏸️ {B('HOLD')} {E(h.get('scope'))} · milik {who} · {E(str(h.get('reason', ''))[:70])}")
    if len(out) <= 1 and not final:
        return "", ""
    out.append("")
    if final:
        out.append(I("Tidak ada wayang bergerak. Papan ditutup."))
    # Jam update bukan sumber perubahan. Semua isi lain (termasuk nama tool,
    # jumlah call, note, pesan, event dan waktu hidup) harus ikut menentukan hash.
    out.append(I(f"🕐 diperbarui {time.strftime('%H:%M:%S', time.localtime(now))}"))
    out = _fit_lines(out)
    digest = hashlib.sha256("\n".join(out[:-1]).encode("utf-8")).hexdigest()
    return "\n".join(out), digest


def _cfg() -> dict:
    return pol_mod.load_policy().get("board") or {}


def target_for(con, conv: str) -> dict:
    """Ke mana papan dikirim: chat/topik asal percakapan (dari gateway)."""
    keys = [m.get("session_key") for m in [scope.mandate_get(con, conv) or {}] if m.get("session_key")]
    keys.append((scope.orch_get(con, conv) or {}).get("session_key", ""))
    for k in [x for x in keys if x]:
        r = con.execute("SELECT platform, chat_id, thread_id FROM roots WHERE session_key=? AND chat_id!='' "
                        "ORDER BY last_seen DESC LIMIT 1", (k,)).fetchone()
        if r:
            return {"platform": r["platform"], "chat_id": r["chat_id"], "thread_id": r["thread_id"], "key": k}
    for r in con.execute("SELECT session_key, platform, chat_id, thread_id FROM roots WHERE chat_id!='' "
                         "AND session_key!='' ORDER BY last_seen DESC LIMIT 50").fetchall():
        if scope.conv_id(r["session_key"]) == conv:
            return {"platform": r["platform"], "chat_id": r["chat_id"], "thread_id": r["thread_id"],
                    "key": r["session_key"]}
    return {}


def update(con=None, now: Optional[float] = None) -> list:
    """Satu putaran untuk semua percakapan. Wake loop juga mengaktifkan watcher.

    Kunci proses mencegah thread wake 10-detik dan watcher menimpa board bersamaan.
    """
    global _retry_at
    from_wake = con is None and threading.current_thread().name == "dalang-wake"
    if paths.disabled_flag().exists():
        return []
    cfg = _cfg()
    if not cfg.get("enabled", True):
        return []
    ad = _adapter.get()
    if not ad.board_supported():
        return []
    con = con if con is not None else store.shared_conn()
    now = now if now is not None else time.time()
    with _update_lock:
        _retry_at = None
        acts = []
        for conv in active_convs(con):
            try:
                acts += _one(con, ad, conv, now, cfg)
            except Exception as e:
                store.add_event(con, "error", "board", "", "logged", detail={"conv": conv, "error": repr(e)[:300]})
                _request_retry(time.time() + 10)
    if from_wake:
        _start_watcher()
    return acts


def _one(con, ad, conv: str, now: float, cfg: dict) -> list:
    b = store.meta_get(con, KEY + conv) or {}
    live = is_live(con, conv)
    acts = []
    if not b.get("open"):
        if not live:
            return []
        if b.get("reopen_after") and now < float(b["reopen_after"]):
            _request_retry(float(b["reopen_after"]))
            return []
        # Kirim gagal (token/chat/akses salah): jangan bombardir sendMessage.
        if b.get("send_failed") and now - float(b["send_failed"]) < 20:
            _request_retry(float(b["send_failed"]) + 20)
            return []
        tgt = target_for(con, conv)
        if not tgt:
            return []
        txt, h = render(con, conv, now)
        if not txt:
            return []
        mid = ad.board_send(tgt, txt)
        if not mid:
            if not b.get("send_failed"):
                store.add_event(con, "error", "board_send", "", "logged", detail={"conv": conv, "platform": tgt.get("platform")})
            b["send_failed"] = now
            store.meta_set(con, KEY + conv, b)
            _request_retry(now + 20)
            return ["send_failed"]
        b = {"open": True, "msg_id": mid, "target": tgt, "hash": h, "last_edit": now, "opened": now, "pinned": False}
        acts.append("open")
        if cfg.get("pin", True):
            b["pinned"] = bool(ad.board_pin(tgt, mid))
            acts.append("pin" if b["pinned"] else "pin_failed")
            if not b["pinned"]:
                store.add_event(con, "info", "board_pin_failed", "", "logged",
                                detail={"conv": conv, "hint": "bot butuh hak 'pin messages' (admin) di grup"})
        store.meta_set(con, KEY + conv, b)
        return acts
    tgt = b.get("target") or {}
    if not live:
        txt, _h = render(con, conv, now, final=True)
        if txt and not ad.board_edit(tgt, b["msg_id"], txt):
            b["close_failed"] = int(b.get("close_failed", 0)) + 1
            if b["close_failed"] < 3:
                store.meta_set(con, KEY + conv, b)
                _request_retry(now + 5 * b["close_failed"])
                return ["close_edit_failed"]
            # Pesan barangkali sudah dihapus: hentikan retry yang tak ada ujungnya.
        if b.get("pinned"):
            ad.board_unpin(tgt, b["msg_id"])
        store.meta_set(con, KEY + conv, {"open": False, "msg_id": b["msg_id"], "closed": now, "target": tgt})
        store.add_event(con, "info", "board_close", "", "logged", detail={"conv": conv})
        return ["close", "unpin"] if b.get("pinned") else ["close"]
    txt, h = render(con, conv, now)
    if txt and h != b.get("hash"):
        # Policy lama menetapkan 10 dtk; realtime di file ini memakai jeda 2 dtk
        # (opsional: board.realtime_edit_min_seconds), untuk menghindari flood Telegram.
        gap = max(1.0, float(cfg.get("realtime_edit_min_seconds", 2)))
        retry_after = float(b.get("edit_retry_at") or 0)
        due = max(float(b.get("last_edit") or 0) + gap, retry_after)
        if now < due:
            _request_retry(due)
            return acts
        ok = ad.board_edit(tgt, b["msg_id"], txt)
        b["last_attempt"] = now
        if ok:
            b.update({"hash": h, "last_edit": now, "edit_failed": 0, "edit_retry_at": 0})
        else:
            b["edit_failed"] = int(b.get("edit_failed") or 0) + 1
            if b["edit_failed"] >= 3:
                # Jangan simpan hash baru bila edit gagal. Jika pesan hilang,
                # buka papan baru pada retry berikutnya; pin tidak wajib.
                if b.get("pinned"):
                    ad.board_unpin(tgt, b["msg_id"])
                b = {"open": False, "msg_id": b["msg_id"], "target": tgt,
                     "reopen_after": now + 3}
                _request_retry(now + 3)
            else:
                b["edit_retry_at"] = now + min(30, 3 * (2 ** (b["edit_failed"] - 1)))
                _request_retry(b["edit_retry_at"])
        store.meta_set(con, KEY + conv, b)
        acts.append("edit" if ok else "edit_failed")
    return acts
