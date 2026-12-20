# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Scope: siapa pemilik sebuah state. Sebelum 0.0.14 HOLD, mandat, dan wake adalah satu nilai untuk seluruh DB,
jadi HOLD di satu thread menahan semua thread dan mandat baru menimpa mandat thread lain.

Tingkat scope:
- profile      : seluruh instalasi (kill switch, policy, HOLD yang sengaja global)
- conversation : satu percakapan (kunci percakapan dari harness; stabil walau session id berganti)
- mandate      : satu mandat (milik tepat satu percakapan)
- legacy       : HOLD lama tanpa asal-usul; diperlakukan profile-wide sampai owner melepasnya (fail-safe)

Kunci percakapan hanya berasal dari harness (hook/gateway), tidak pernah dari argumen atau teks agent.
HOLD efektif = gabungan semua tingkat (deny-wins). Melepas satu HOLD tidak menghapus HOLD tingkat lain."""
from __future__ import annotations

import hashlib
import time
from typing import Any, Optional

from . import adapter, store

LOCAL = "local"
# env yang membawa identitas percakapan ke proses anak (terminal agent). Tes harus membuangnya.
SESSION_ENV = ("HERMES_SESSION_KEY", "HERMES_SESSION_ID", "DALANG_SESSION_KEY", "_HERMES_GATEWAY")            # tanpa kunci percakapan (CLI dari shell, tes): satu scope bersama
OWNER_HOLDERS = {"po", "owner", "mandate", "mandate_stuck"}

CALLER: dict = {}          # diisi CLI: siapa yang menjalankan perintah ini (hasil caller_resolve)


def session_key() -> str:
    try:
        return adapter.get().session_key() or ""
    except Exception:
        return ""


def conv_id(key: str = "") -> str:
    key = (key or "").strip()
    if not key:
        return LOCAL
    return "c" + hashlib.sha256(key.encode("utf-8", "replace")).hexdigest()[:16]


def current_conv(con=None, explicit: str = "") -> str:
    """Percakapan untuk perintah yang sedang jalan. Urutan: argumen eksplisit dari kode tepercaya, pemanggil CLI
    yang dicatat hook, kunci percakapan proses ini, satu-satunya mandat aktif, lalu LOCAL."""
    if explicit:
        return explicit
    if CALLER.get("conv"):
        return CALLER["conv"]
    k = session_key()
    if k:
        return conv_id(k)
    if con is not None:
        act = mandates(con, active_only=True)
        if len(act) == 1:
            return act[0].get("conv") or LOCAL
    return LOCAL


# ---------------------------------------------------------------- HOLD

def _hkey(stype: str, sid: str) -> str:
    return f"hold:{stype}:{sid}"


def hold_set(con, stype: str, sid: str, by: str, reason: str, extra: Optional[dict] = None) -> dict:
    h = {"ts": time.time(), "by": by, "reason": reason, "scope": stype, "scope_id": sid, **(extra or {})}
    store.meta_set(con, _hkey(stype, sid), h)
    return h


def hold_all(con) -> list:
    out = []
    for r in con.execute("SELECT k, v FROM meta WHERE k='hold' OR k LIKE 'hold:%'").fetchall():
        h = store.meta_get(con, r["k"])
        if not isinstance(h, dict):
            continue
        h = dict(h)
        if r["k"] == "hold":
            h.setdefault("scope", "legacy")
            h.setdefault("scope_id", "*")
        h["_key"] = r["k"]
        out.append(h)
    return sorted(out, key=lambda x: (0 if x.get("by", "po") in OWNER_HOLDERS else 1, float(x.get("ts") or 0)))


def holds_for(con, conv: str, mandate_id: str = "") -> list:
    """HOLD yang berlaku untuk percakapan ini (deny-wins): profile, legacy, percakapan, dan mandatnya."""
    if not mandate_id:
        m = mandate_get(con, conv)
        mandate_id = (m or {}).get("id", "")
    out = []
    for h in hold_all(con):
        st, sid = h.get("scope"), h.get("scope_id")
        if st in ("profile", "legacy") or (st == "conversation" and sid == conv) \
                or (st == "mandate" and mandate_id and sid == mandate_id):
            out.append(h)
    return out


def hold_first(con, conv: str, mandate_id: str = "") -> Optional[dict]:
    hs = holds_for(con, conv, mandate_id)
    return hs[0] if hs else None


def hold_clear(con, h: dict) -> None:
    store.meta_del(con, h.get("_key") or _hkey(h.get("scope", ""), h.get("scope_id", "")))


# ---------------------------------------------------------------- mandat (satu aktif per percakapan)

def mandate_get(con, conv: str) -> Optional[dict]:
    m = store.meta_get(con, "mandate:" + conv)
    return m if isinstance(m, dict) else None


def mandate_set(con, m: dict) -> None:
    conv = m.get("conv") or conv_id(m.get("session_key", ""))
    m["conv"] = conv
    store.meta_set(con, "mandate:" + conv, m)


def mandates(con, active_only: bool = True) -> list:
    out = []
    for r in con.execute("SELECT k FROM meta WHERE k LIKE 'mandate:%'").fetchall():
        m = store.meta_get(con, r["k"])
        if isinstance(m, dict) and (not active_only or m.get("status") == "active"):
            m.setdefault("conv", r["k"].split(":", 1)[1])
            out.append(m)
    return sorted(out, key=lambda x: float(x.get("started") or 0))


def mandate_by_id(con, mid: str) -> Optional[dict]:
    if not mid:
        return None
    for m in mandates(con, active_only=False):
        if m.get("id") == mid:
            return m
    return None


def mandate_of_task(con, task_id: str) -> Optional[dict]:
    r = con.execute("SELECT mandate_id FROM tasks WHERE id=?", (task_id,)).fetchone()
    return mandate_by_id(con, r["mandate_id"]) if r and r["mandate_id"] else None


# ---------------------------------------------------------------- orchestrator (dalang) per percakapan

def orch_get(con, conv: str) -> dict:
    return store.meta_get(con, "orchestrator:" + conv, {}) or {}


def orch_set(con, conv: str, o: dict) -> None:
    o["conv"] = conv
    store.meta_set(con, "orchestrator:" + conv, o)
    store.meta_set(con, "orchestrator", o)      # yang terakhir aktif; dipakai jalur insiden tanpa mandat


# ---------------------------------------------------------------- pemanggil CLI
# Perintah `dalang ...` dijalankan agent lewat tool shell, di proses lain yang tidak membawa identitas sesi.
# Hook pre_tool (di proses harness, identitas tepercaya) mencatat siapa yang akan menjalankan perintah itu;
# CLI mencocokkan argv-nya dengan catatan itu. Tanpa catatan (shell owner) -> aturan current_conv().

def caller_note(con, text: str, info: dict) -> None:
    lst = [c for c in (store.meta_get(con, "callers") or []) if time.time() - float(c.get("ts") or 0) < 90][-24:]
    lst.append({"ts": time.time(), "text": (text or "")[:1500], **info})
    store.meta_set(con, "callers", lst)


def caller_resolve(con, argv: list) -> dict:
    toks = [str(a) for a in (argv or []) if a and len(str(a)) >= 2 and not str(a).startswith("-")][:8]
    if not toks:
        return {}
    lst = store.meta_get(con, "callers") or []
    now = time.time()
    for i in range(len(lst) - 1, -1, -1):
        c = lst[i]
        if now - float(c.get("ts") or 0) > 90 or c.get("used"):
            continue
        t = c.get("text") or ""
        if all(tok in t for tok in toks[:3]):
            lst[i]["used"] = True
            store.meta_set(con, "callers", lst)
            return c
    return {}


# ---------------------------------------------------------------- migrasi dari state tunggal (<= 0.0.13)

def migrate_legacy(con) -> list:
    """Idempoten. Mandat lama punya session_key -> pindah ke percakapannya. HOLD lama TIDAK punya asal-usul:
    dibiarkan di kunci `hold` dan diperlakukan profile-wide (legacy) sampai owner melepasnya."""
    done = []
    m = store.meta_get(con, "mandate")
    if isinstance(m, dict) and m.get("id"):
        conv = conv_id(m.get("session_key", ""))
        if not mandate_get(con, conv):
            m["conv"] = conv
            store.meta_set(con, "mandate:" + conv, m)     # tulis baru dulu, baru hapus lama
            done.append(f"mandate {m.get('id')} -> {conv}")
        store.meta_del(con, "mandate")
        wp = store.meta_get(con, "wake_pending")
        if wp:
            store.meta_set(con, "wake_pending:" + m["id"], wp)
    if store.meta_get(con, "wake_pending") is not None:
        store.meta_del(con, "wake_pending")
    o = store.meta_get(con, "orchestrator")
    if isinstance(o, dict) and o.get("session_id") and not o.get("conv"):
        conv = conv_id(o.get("session_key", ""))
        o["conv"] = conv
        store.meta_set(con, "orchestrator:" + conv, o)
        store.meta_set(con, "orchestrator", o)
        done.append(f"orchestrator -> {conv}")
    h = store.meta_get(con, "hold")
    if isinstance(h, dict) and not h.get("_legacy_logged"):
        h["_legacy_logged"] = True
        h.setdefault("scope", "legacy")
        store.meta_set(con, "hold", h)
        done.append("hold lama dipertahankan sebagai legacy (profile-wide) sampai owner melepas")
    if done:
        store.add_event(con, "info", "scope_migrate", "", "logged", detail={"steps": done})
    return done
