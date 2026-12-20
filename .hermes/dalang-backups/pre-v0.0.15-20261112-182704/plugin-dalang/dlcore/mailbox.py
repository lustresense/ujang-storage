# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Mailbox: pesan antara dalang dan wayang (dan antar wayang). Isi pesan adalah DATA, bukan perintah owner:
pesan tidak bisa membawa persetujuan owner, melepas HOLD, atau mengubah wewenang.

Alamat: 'dalang' atau id task (wayang dikenali dari task yang dikerjakannya). Jenis terstruktur mengikuti skema
DalangTeammateMessage v1.0 (HANDOFF, REVIEW_REQUEST, TASK_COMPLETED, BLOCKER_ALERT): bukti (perintah + keluaran)
dipisah dari narasi."""
from __future__ import annotations

import hashlib
import json
import re
import time
from typing import Optional

from . import policy as pol_mod, store

PROTOCOL_VERSION = "1.0"
ACTIONS = {"HANDOFF", "REVIEW_REQUEST", "TASK_COMPLETED", "BLOCKER_ALERT"}
KINDS = ACTIONS | {"text", "plan_request", "plan_reply", "idle"}
MAX_LEN = 4000

_SECRET_RX = re.compile(
    r"(sk-[A-Za-z0-9_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}"
    r"|xox[baprs]-[A-Za-z0-9-]{10,}|(?i:(api[_-]?key|token|secret|password|passwd)\s*[=:]\s*\S{12,}))")


def validate_payload(jenis: str, payload: Optional[dict]) -> str:
    """Kosong = sah. Jenis terstruktur wajib membawa ringkasan dan perintah bukti."""
    if jenis not in ACTIONS:
        return ""
    if not isinstance(payload, dict):
        return f"{jenis} butuh payload: summary + evidence_command"
    for k in ("summary", "evidence_command"):
        if not isinstance(payload.get(k), str) or not payload.get(k).strip():
            return f"{jenis}: payload.{k} wajib diisi"
    if "modified_artifacts" in payload and not isinstance(payload["modified_artifacts"], list):
        return "payload.modified_artifacts harus daftar"
    return ""


def send(con, dari: str, ke: str, isi: str, jenis: str = "text", task_id: str = "", payload: Optional[dict] = None,
         reply_to: Optional[int] = None, conv: str = "", mandate_id: str = "") -> dict:
    isi = (isi or "").strip()
    if jenis not in KINDS:
        return {"ok": False, "error": f"jenis tidak dikenal: {jenis}"}
    if not isi and not payload:
        return {"ok": False, "error": "pesan kosong"}
    if len(isi) > MAX_LEN:
        return {"ok": False, "error": f"pesan terlalu panjang ({len(isi)} > {MAX_LEN}); ringkas atau tulis ke berkas"}
    blob = isi + " " + (json.dumps(payload, ensure_ascii=False) if payload else "")
    if _SECRET_RX.search(blob):
        return {"ok": False, "error": "pesan berisi sesuatu yang tampak seperti rahasia (kunci/token). Tidak dikirim."}
    err = validate_payload(jenis, payload)
    if err:
        return {"ok": False, "error": err}
    if ke != "dalang" and not con.execute("SELECT 1 FROM tasks WHERE id=?", (ke,)).fetchone():
        return {"ok": False, "error": f"penerima tidak dikenal: {ke}. Pakai 'dalang' atau id task wayang tujuan "
                                      "(lihat `dalang team`)."}
    lim = int(pol_mod.load_policy()["thresholds"].get("msg_per_minute", 10))
    n = con.execute("SELECT COUNT(*) FROM messages WHERE dari=? AND ts>?", (dari, time.time() - 60)).fetchone()[0]
    if dari != "sistem" and lim and n >= lim:
        store.open_incident(con, f"msg_flood:{dari}", "B", "msg_flood", dari,
                            f"{dari} mengirim {n} pesan dalam 1 menit (batas {lim}).", conv)
        return {"ok": False, "error": f"batas {lim} pesan per menit tercapai; tunggu."}
    if not mandate_id:
        r = con.execute("SELECT mandate_id FROM tasks WHERE id=?", (task_id or (ke if ke != "dalang" else dari),)).fetchone()
        mandate_id = (r["mandate_id"] if r else "") or ""
    cur = con.execute("INSERT INTO messages(ts,dari,ke,conv,mandate_id,task_id,jenis,isi,payload,sha256,reply_to) "
                      "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                      (time.time(), dari, ke, conv, mandate_id, task_id, jenis, isi,
                       json.dumps(payload, ensure_ascii=False) if payload else "",
                       hashlib.sha256(blob.encode("utf-8", "replace")).hexdigest(), reply_to))
    mid = int(cur.lastrowid)
    if jenis == "BLOCKER_ALERT" and dari != "dalang":
        con.execute("UPDATE tasks SET blocker=?, updated_at=? WHERE id=?",
                    ((payload or {}).get("summary", isi)[:300], time.time(), dari))
    store.add_event(con, "info", "msg", "", "logged", detail={"id": mid, "dari": dari, "ke": ke, "jenis": jenis})
    return {"ok": True, "id": mid, "ke": ke, "mandate_id": mandate_id}


def fmt(r: dict) -> str:
    head = f"[dalang-msg #{r['id']} dari {r['dari']}" + (f" · {r['jenis']}" if r["jenis"] != "text" else "") + "]"
    body = r["isi"]
    if r.get("payload"):
        try:
            p = json.loads(r["payload"])
            body = (body + " | " if body else "") + f"ringkasan: {p.get('summary', '')} | bukti: `{p.get('evidence_command', '')}`"
            if p.get("evidence_output"):
                body += f" -> {str(p['evidence_output'])[:300]}"
        except Exception:
            pass
    return f"{head} {body}"


def pending(con, ke: str, mark: bool = True, limit: int = 4, via: str = "") -> list:
    rows = store.rows(con, "SELECT * FROM messages WHERE ke=? AND delivered_at IS NULL ORDER BY id LIMIT ?", (ke, limit))
    if rows and mark:
        con.execute("UPDATE messages SET delivered_at=? WHERE id IN (%s)" % ",".join("?" * len(rows)),
                    [time.time()] + [r["id"] for r in rows])
    return rows


def pending_dalang(con, mandate_ids: list, mark: bool = True, limit: int = 6) -> list:
    if not mandate_ids:
        q, a = "SELECT * FROM messages WHERE ke='dalang' AND delivered_at IS NULL AND mandate_id='' ORDER BY id LIMIT ?", [limit]
    else:
        q = ("SELECT * FROM messages WHERE ke='dalang' AND delivered_at IS NULL AND mandate_id IN (%s) ORDER BY id LIMIT ?"
             % ",".join("?" * len(mandate_ids)))
        a = list(mandate_ids) + [limit]
    rows = store.rows(con, q, a)
    if rows and mark:
        con.execute("UPDATE messages SET delivered_at=? WHERE id IN (%s)" % ",".join("?" * len(rows)),
                    [time.time()] + [r["id"] for r in rows])
    return rows


def inbox(con, who: str, all_: bool = False, limit: int = 20) -> list:
    q = "SELECT id,ts,dari,ke,jenis,isi,payload,delivered_at,reply_to FROM messages WHERE ke=?"
    if not all_:
        q += " AND read_at IS NULL"
    rows = store.rows(con, q + " ORDER BY id DESC LIMIT ?", (who, limit))
    if rows:
        con.execute("UPDATE messages SET read_at=?, delivered_at=COALESCE(delivered_at,?) WHERE id IN (%s)"
                    % ",".join("?" * len(rows)), [time.time(), time.time()] + [r["id"] for r in rows])
    return rows


def as_protocol(r: dict) -> dict:
    """Bentuk DalangTeammateMessage v1.0 untuk pesan terstruktur."""
    try:
        payload = json.loads(r.get("payload") or "{}")
    except Exception:
        payload = {}
    return {"version": PROTOCOL_VERSION, "message_id": str(r["id"]),
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(float(r["ts"]))),
            "from_worker": r["dari"], "to_worker": r["ke"], "mandate_id": r.get("mandate_id", ""),
            "action": r["jenis"], "payload": payload or {"summary": r["isi"], "evidence_command": ""}}
