# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Engine hook: menerjemahkan hasil aturan menjadi keputusan (blok / catat), mencatat
aktivitas worker, dan menyiapkan pesan untuk orchestrator.

Prinsip keselamatan hook:
- Kill switch DISABLED -> semua hook diam (fail-open).
- Exception di dalang TIDAK boleh menghentikan Hermes: ditangkap, dicatat, lalu fail-open,
  kecuali keputusan yang sudah ada di cache (lease dicabut, HOLD) tetap diterapkan.
- Semua akses DB memakai busy timeout pendek; tidak ada network atau subprocess di jalur hook.
"""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from collections import defaultdict, deque
from typing import Any, Optional

from . import paths, policy as pol_mod, rules, store

log = logging.getLogger("dalang")

LEASE_TOKEN = re.compile(r"\[(?:dalang|wd)-lease:([A-Za-z0-9_.-]+)(?:\s+gen:(\d+))?\]")

GLOBAL_PROTECTED = [
    "~/.hermes/dalang/**", "~/.hermes/plugins/dalang/**", "~/.hermes/config.yaml",
    "~/.hermes/scripts/dalang_*", "/home/*/.hermes/dalang/**", "/home/*/.hermes/plugins/dalang/**",
    "/home/*/.hermes/config.yaml", "/home/*/.hermes/scripts/dalang_*",
]

# Perintah yang hanya boleh dijalankan PO (lewat /dalang), bukan oleh agent mana pun.
# Orchestrator (root) BOLEH: dalang ack, hold, unhold (HOLD miliknya sendiri), lease *, mandate start/progress/done, fp.
# Worker: hanya dalang status/brief/context/incidents/events (lihat _WORKER_WDCTL_OK).
_PO_ONLY_RX = re.compile(
    r"((?:^|[\s;|&(`])(?:\S*/)?(?:dalang|wdctl)(?:_cli)?(?:\.py)?\s+[^\n;|&]*\b(disarm|root)\b)"
    r"|(\bdlcore\b[^\n]*\b(unhold|disarm|ack|register_root|meta_set|meta_del|mandate_)\w*)"
    r"|(\bsqlite3?\b[^\n]*dalang\.db[^\n]*\b(update|delete|insert|drop|replace)\b)"
    r"|(\bdalang\b[^\n;|&]*\bpolicy\b[^\n;|&]*\bset-mode\b[^\n;|&]*\b(hard_limits|revoked_lease|hold_dispatch|lease_deps)\b)"
    r"|(\brm\b[^\n;|&]*\.hermes/dalang/(DISABLED|dalang\.db|policy\.json))"
    r"|(\bhermes\b[^\n;|&]*\bplugins\b[^\n;|&]*\b(disable|remove|uninstall)\b[^\n;|&]*\bdalang\b)",
    re.I)


_WDCTL_RX = re.compile(r"(?:^|[\s;|&(`])(?:\S*/)?(?:dalang|wdctl)(?:_cli)?(?:\.py)?\s+([a-z-]+)", re.I)
_WORKER_WDCTL_OK = {"status", "brief", "context", "incidents", "events", "doctor"}
_UNHOLD_RX = re.compile(r"(?:^|[\s;|&(`])(?:\S*/)?(?:dalang|wdctl)(?:_cli)?(?:\.py)?\s+[^\n;|&]*\bunhold\b", re.I)


_STEERABLE = {"scope_write", "protected_write", "push_block", "loop_block", "risky_cmd"}


class Engine:
    def __init__(self, ctx: Any = None):
        self.ctx = ctx                         # PluginContext Hermes (boleh None saat tes)
        self._root_seen: dict[str, float] = {}  # session_key/session_id root -> aktivitas terakhir (memori)
        self.lock = threading.RLock()
        self.history: dict[str, deque] = defaultdict(lambda: deque(maxlen=64))
        self.err_streak: dict[tuple, int] = defaultdict(int)
        self._cache: dict[str, tuple[float, Any]] = {}
        self._pol: Optional[dict] = None
        self._pol_ts = 0.0
        self._cfg: Optional[dict] = None
        self._sess_child: dict[str, str] = {}  # session_id -> subagent_id
        self._stopped: set[str] = set()
        self._calls_pending = 0
        self._last_flush = time.time()
        self._wake_thread: Optional[threading.Thread] = None
        self._stop = threading.Event()

    # ------------------------------------------------------------ util
    def disabled(self) -> bool:
        try:
            return paths.disabled_flag().exists()
        except Exception:
            return True

    def policy(self) -> dict:
        t = time.time()
        if self._pol is None or t - self._pol_ts > 5:
            self._pol = pol_mod.load_policy()
            self._cfg = pol_mod.load_config()
            self._pol_ts = t
        return self._pol

    def config(self) -> dict:
        self.policy()
        return self._cfg or pol_mod.DEFAULT_CONFIG

    def con(self):
        return store.hook_conn()

    def _cached(self, key: str, ttl: float, fn):
        t = time.time()
        hit = self._cache.get(key)
        if hit and t - hit[0] < ttl:
            return hit[1]
        try:
            val = fn()
        except Exception:
            if hit:
                return hit[1]
            raise
        self._cache[key] = (t, val)
        return val

    def hold(self) -> Optional[dict]:
        return self._cached("hold", 2.0, lambda: store.meta_get(self.con(), "hold"))

    def orch(self) -> dict:
        return self._cached("orch", 2.0, lambda: store.meta_get(self.con(), "orchestrator", {}) or {})

    def _child_id(self, task_id: str, session_id: str) -> str:
        """Identitas worker. task_id == subagent_id adalah identitas pasti (boleh worker yang sudah berhenti:
        itu deteksi zombie). session_id HANYA dipakai untuk worker yang masih berjalan: Hermes bisa memindahkan
        chat Telegram ke session ID subagent yang sudah selesai (pin async-delegation), dan sesi chat itu
        TIDAK boleh dianggap worker zombie (bug build 1-5: semua tool orchestrator kena revoked_lease)."""
        if task_id and task_id in self._sess_child and self._sess_child[task_id] == task_id:
            return task_id
        if session_id and self.is_root(session_id):
            session_id = ""  # root terdaftar (bukti ingress PO dari gateway): hanya task_id yang bisa jadi worker
        if session_id and session_id in self._sess_child:
            c = self._sess_child[session_id]
            if c not in self._stopped:
                return c
            self._sess_child.pop(session_id, None)
        con = self.con()
        if task_id:
            row = con.execute("SELECT subagent_id FROM children WHERE subagent_id=? "
                              "AND (stopped_at IS NULL OR stopped_at > ?)", (task_id, time.time() - 86400)).fetchone()
            if row:
                self._sess_child[task_id] = row["subagent_id"]
                return row["subagent_id"]
        if session_id:
            row = con.execute("SELECT subagent_id FROM children WHERE session_id=? AND stopped_at IS NULL "
                              "AND subagent_id != session_id", (session_id,)).fetchone()
            if not row:
                row = con.execute("SELECT subagent_id FROM children WHERE subagent_id=? AND stopped_at IS NULL",
                                  (session_id,)).fetchone()
            if row:
                self._sess_child[session_id] = row["subagent_id"]
                return row["subagent_id"]
        return ""

    # ------------------------------------------------------------ registri sesi root (tanpa LLM)
    def is_root(self, session_id: str) -> bool:
        if not session_id:
            return False
        return bool(self._cached("root:" + session_id, 5.0, lambda: self.con().execute(
            "SELECT 1 FROM roots WHERE session_id=?", (session_id,)).fetchone() is not None))

    def _po_allowed(self, user_id: str) -> bool:
        ids = [str(x) for x in (self.config().get("po_user_ids") or [])]
        return not ids or str(user_id or "") in ids

    def register_root(self, session_id: str, session_key: str = "", via: str = "", user_id: str = "",
                      platform: str = "", chat_id: str = "", thread_id: str = "") -> str:
        """Catat sesi root. Sumber hanya metadata gateway (pesan PO masuk / slash command), bukan teks agent.
        Bila session_id itu juga milik worker (bug pin gateway), tetap dicatat root dengan anomaly=ROUTING_ANOMALY."""
        if not session_id:
            return ""
        con = self.con()
        t = time.time()
        anomaly = ""
        if con.execute("SELECT 1 FROM children WHERE session_id=? OR subagent_id=?",
                       (session_id, session_id)).fetchone():
            anomaly = "ROUTING_ANOMALY"
        new = con.execute("SELECT 1 FROM roots WHERE session_id=?", (session_id,)).fetchone() is None
        con.execute("INSERT INTO roots(session_id,session_key,user_id,platform,chat_id,thread_id,via,anomaly,first_seen,"
                    "last_seen) VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(session_id) DO UPDATE SET last_seen=excluded.last_seen,"
                    " session_key=CASE WHEN excluded.session_key!='' THEN excluded.session_key ELSE roots.session_key END,"
                    " anomaly=CASE WHEN excluded.anomaly!='' THEN excluded.anomaly ELSE roots.anomaly END",
                    (session_id, session_key or "", str(user_id or ""), platform or "", str(chat_id or ""),
                     str(thread_id or ""), via, anomaly, t, t))
        if new:
            store.add_event(con, "info", "root_register", "", "logged", "", session_id, "",
                            {"via": via, "key": session_key, "anomaly": anomaly})
        self._cache.pop("root:" + session_id, None)
        with self.lock:
            self._sess_child.pop(session_id, None)
        return anomaly

    def pre_gateway_dispatch(self, event: Any = None, gateway: Any = None, session_store: Any = None, **kw):
        """Dipanggil gateway Hermes untuk SETIAP pesan dari user (bukan notifikasi internal/proses), sebelum agent.
        Tidak memanggil LLM, tidak pernah mengubah alur pesan (selalu None)."""
        if self.disabled() or event is None:
            return None
        try:
            if getattr(event, "internal", False):
                return None
            src = getattr(event, "source", None)
            if src is None:
                return None
            user_id = getattr(src, "user_id", None)
            if user_id is None or not self._po_allowed(user_id):
                return None
            key = ""
            try:
                key = gateway._session_key_for_source(src) if gateway is not None else ""
            except Exception:
                key = ""
            sid = ""
            try:
                ent = session_store.lookup_by_session_key(key) if (session_store is not None and key) else None
                sid = getattr(ent, "session_id", "") or ""
            except Exception:
                sid = ""
            text = str(getattr(event, "text", "") or "").strip()
            cmd = text.split()[0].lower().split("@")[0] if text.startswith("/") else ""
            plat = getattr(getattr(src, "platform", None), "value", "") or str(getattr(src, "platform", "") or "")
            info = {"key": key, "sid": sid, "user": str(user_id), "ts": time.time(), "cmd": cmd,
                    "platform": plat, "chat": str(getattr(src, "chat_id", "") or ""),
                    "thread": str(getattr(src, "thread_id", "") or "")}
            con = self.con()
            if key:
                store.meta_set(con, "ingress:" + key, info)
            if cmd in ("/dalang",):
                store.meta_set(con, "po_cmd", {**info, "args": text.split(maxsplit=1)[1] if " " in text else ""})
            # /new, /reset: session_id baru belum ada; didaftarkan di pre_llm_call berikutnya (ingress:<key>)
            if sid and cmd not in ("/new", "/reset"):
                self.register_root(sid, key, "ingress" if not cmd else "cmd" + cmd, user_id, plat,
                                   info["chat"], info["thread"])
        except Exception as e:
            log.debug("dalang pre_gateway_dispatch error: %r", e)
        return None

    def po_gate(self, raw_args: str) -> tuple[bool, str]:
        """Perintah /dalang yang mengubah state hanya sah bila gateway baru saja menerima pesan /dalang itu dari user
        (pre_gateway_dispatch). Agent tidak bisa membuat event ingress, jadi tidak bisa memalsukannya."""
        con = self.con()
        pc = store.meta_get(con, "po_cmd") or {}
        if not pc or time.time() - float(pc.get("ts") or 0) > 30:
            return False, ""
        if " ".join(str(pc.get("args") or "").split()) != " ".join((raw_args or "").split()):
            return False, ""
        store.meta_del(con, "po_cmd")
        sid = pc.get("sid") or ""
        if sid:
            self.register_root(sid, pc.get("key", ""), "/dalang", pc.get("user", ""), pc.get("platform", ""),
                               pc.get("chat", ""), pc.get("thread", ""))
        return True, sid

    def _lease_for(self, child_id: str) -> tuple[Optional[dict], Optional[int]]:
        if not child_id:
            return None, None

        def load():
            con = self.con()
            b = con.execute("SELECT lease_id, gen FROM bindings WHERE key=?", (child_id,)).fetchone()
            if not b:
                return (None, None)
            row = con.execute("SELECT * FROM leases WHERE id=?", (b["lease_id"],)).fetchone()
            if not row:
                return (None, None)
            lease = dict(row)
            lease["scope"] = json.loads(lease.get("scope_json") or "[]")
            lease["protected"] = json.loads(lease.get("protected_json") or "[]")
            return (lease, int(b["gen"]))
        return self._cached("lease:" + child_id, 1.0, load)

    def _invalidate(self):
        self._cache.clear()

    # ------------------------------------------------------------ pre_tool_call
    def pre_tool_call(self, tool_name: str = "", args: Any = None, task_id: str = "", session_id: str = "", **kw):
        if self.disabled():
            return None
        t0 = time.perf_counter()
        try:
            return self._pre_tool_call(tool_name or "", args if isinstance(args, dict) else {}, task_id or "",
                                       session_id or "", t0)
        except Exception as e:  # fail-open, tapi tetap terapkan keputusan cache yang pasti
            log.exception("dalang pre_tool_call error")
            try:
                store.add_event(self.con(), "error", detail=f"pre_tool_call: {e!r}", tool=tool_name)
            except Exception:
                pass
            h = (self._cache.get("hold") or (0, None))[1]
            if h and tool_name in rules.DELEGATE_TOOLS:
                return {"action": "block", "message": "[dalang:hold_dispatch] HOLD_FOR_PO aktif."}
            return None

    def _pre_tool_call(self, tool, args, task_id, session_id, t0):
        pol = self.policy()
        cfg = self.config()
        th = pol["thresholds"]
        child_id = self._child_id(task_id, session_id)
        is_child = bool(child_id)
        if not is_child:
            self._mark_root_active(session_id)
        lease, bound_gen = self._lease_for(child_id) if is_child else (None, None)
        orch = self.orch()
        now = time.time()
        orch_fresh = bool(orch.get("session_id")) and (now - float(orch.get("last_seen") or 0) < th["orch_fresh_seconds"])

        # orchestrator otomatis diklaim oleh sesi top-level pertama yang dispatch
        if not is_child and tool in rules.DELEGATE_TOOLS and session_id:
            if not orch.get("session_id") or not orch_fresh or orch.get("session_id") == session_id:
                self._touch_orch(session_id)
                orch = self.orch()

        ctx = rules.Ctx(
            is_child=is_child, lease=lease, bound_gen=bound_gen, child_stopped=child_id in self._stopped,
            hold=bool(self.hold()), orch_session=orch.get("session_id", ""), orch_fresh=orch_fresh,
            session_id=session_id, secret_patterns=cfg.get("secret_patterns") or [],
            global_protected=GLOBAL_PROTECTED,
        )
        hits = rules.evaluate(tool, args, ctx)
        text = rules.shell_text(tool, args)
        if text and _PO_ONLY_RX.search(text):
            hits.append(rules.Hit("hard_limits", "Perintah ini hanya untuk owner (lewat /dalang di Telegram).", "S",
                                        {"self_protect": True}))
        if tool in rules.DELEGATE_TOOLS and str((args or {}).get("action") or "").lower() not in rules.DELEGATE_SAFE_ACTIONS:
            blob = json.dumps(args, ensure_ascii=False, default=str) if isinstance(args, dict) else str(args)
            for lm in LEASE_TOKEN.finditer(blob):
                try:
                    from . import commands as _c
                    wait = _c.lease_waiting_on(lm.group(1))
                except Exception:
                    wait = []
                if wait:
                    hits.append(rules.Hit("lease_deps", f"Lease {lm.group(1)} menunggu "
                                          + ", ".join(f"{w['id']} ({w['status']})" for w in wait)
                                          + " selesai (RELEASED). Dispatch worker yang siap dulu; cek `dalang lease plan`.",
                                          "B", {"lease": lm.group(1), "waiting_on": [w["id"] for w in wait]}))
                    break
        if not is_child and tool in rules.DELEGATE_TOOLS:
            act = str((args or {}).get("action") or "spawn").lower()
            if act in ("steer", "stop") and (args or {}).get("subagent_id"):
                self._mark_steer_sent(str(args.get("subagent_id")), act, str(args.get("message") or "")[:500])
            elif act not in rules.DELEGATE_SAFE_ACTIONS:
                self._check_unleased_dispatch(args, session_id)
        if not is_child and tool in rules.WRITE_TOOLS:
            lt = self._lead_takeover(rules.write_paths(tool, args))
            if lt:
                hits.append(lt)
        if text and is_child:
            for mm in _WDCTL_RX.finditer(text):
                if mm.group(1).lower() not in _WORKER_WDCTL_OK:
                    hits.append(rules.Hit("hard_limits", f"Wayang tidak boleh menjalankan `dalang {mm.group(1)}`; "
                                                         "itu wewenang dalang/owner.", "S", {"self_protect": True}))
                    break
        if text and not is_child and _UNHOLD_RX.search(text):
            h = self.hold() or {}
            if h and h.get("by", "po") in commands_po_hold_owners():
                hits.append(rules.Hit("hard_limits", f"HOLD ini dipasang '{h.get('by')}'; hanya owner yang melepas "
                                                     "lewat /dalang unhold di Telegram.", "S", {"self_protect": True}))
        if text and not is_child and re.search(r"\bdalang\b[^\n;|&]*\bmandate?\b[^\n;|&]*\bstart\b", text):
            sk = _session_key()
            if sk:
                store.meta_set(self.con(), "mandate_session_pending", {"key": sk, "sid": session_id, "ts": time.time()})
        if not is_child and tool in rules.WRITE_TOOLS:
            for p in rules.write_paths(tool, args):
                if p.rstrip("/").endswith((".hermes/dalang/DISABLED", ".hermes/dalang/policy.json",
                                          ".hermes/dalang/dalang.db")):
                    hits.append(rules.Hit("hard_limits", f"{p} dikelola dalang; pakai dalang.", "S",
                                                {"self_protect": True}))

        key = child_id or session_id or task_id
        if is_child:
            h = rules.args_hash(tool, args)
            with self.lock:
                hist = list(self.history[key])
                self.history[key].append(h)
            lh = rules.loop_hit(hist, h, int(th["loop_window"]), int(th["loop_repeat"]))
            if lh:
                hits.append(lh)
            self._count_call()

        decision = None
        con = self.con()
        # Sesi root (chat PO di DM/topic mana pun, termasuk saat orchestrator kerja sendiri) TIDAK pernah diblokir:
        # hanya dicatat. Yang diawasi dan diblokir hanya worker hasil delegate_task (dikenali dari hook
        # native subagent_start + task_id yang diberikan Hermes, bukan dari teks prompt). Satu-satunya
        # pengecualian: HOLD menahan root membuat worker BARU (delegate_task), dan root tidak boleh mematikan/
        # melepas dalang sendiri (dalang unhold/arm/disarm, file DISABLED/policy) karena itu hak PO.
        root_enforce = bool(cfg.get("root_enforce", False))
        for hit in hits:
            mode = pol_mod.rule_mode(pol, hit.rule)
            if mode == "off":
                continue
            if not is_child and not root_enforce and not hit.detail.get("self_protect") \
                    and not (hit.rule in ("hold_dispatch", "lease_deps") and tool in rules.DELEGATE_TOOLS):
                store.add_event(con, "rule_hit", hit.rule, "root_observe", "logged", task_id, session_id, tool,
                                {"msg": hit.message, **hit.detail, "args": _short_args(args)})
                if hit.rule == "lead_takeover":
                    store.open_incident(con, f"lead_takeover:{hit.detail.get('lease')}", "B", "lead_takeover",
                                        hit.detail.get("lease", ""), hit.message)
                continue
            if is_child and hit.rule in _STEERABLE:
                self._suggest_steer(child_id, hit.rule, hit.message, lease)
            action = "blocked" if mode == "enforce" else "would_block"
            store.add_event(con, "rule_hit", hit.rule, mode, action, task_id, session_id, tool,
                            {"msg": hit.message, **hit.detail, "child": child_id,
                             "lease": (lease or {}).get("id", ""), "args": _short_args(args)})
            if mode == "enforce":
                subj = child_id or session_id or "?"
                store.open_incident(con, f"{hit.rule}:{subj}:{hit.detail.get('pattern') or hit.detail.get('path') or ''}",
                                    hit.klass, hit.rule, subj, hit.message)
                if decision is None:
                    decision = {"action": "block", "message": f"[dalang:{hit.rule}] {hit.message}"}
        elapsed = (time.perf_counter() - t0) * 1000
        if elapsed > float(th.get("hook_budget_ms", 250)):
            store.add_event(con, "info", "hook_budget", "", "logged", task_id, session_id, tool,
                            {"elapsed_ms": round(elapsed, 1)})
        return decision

    def _count_call(self):
        self._calls_pending += 1
        if self._calls_pending >= 10 or time.time() - self._last_flush > 30:
            n, self._calls_pending = self._calls_pending, 0
            self._last_flush = time.time()
            try:
                self.con().execute("UPDATE rule_state SET calls_seen = calls_seen + ?", (n,))
            except Exception:
                pass

    def _mark_root_active(self, session_id: str = ""):
        t = time.time()
        sk = _session_key()
        with self.lock:
            if sk:
                self._root_seen[sk] = t
            if session_id:
                self._root_seen[session_id] = t
            self._root_seen["*"] = t

    def _touch_orch(self, session_id: str, session_key: str = ""):
        con = self.con()
        cur = store.meta_get(con, "orchestrator", {}) or {}
        if cur.get("session_id") != session_id:
            cur = {"session_id": session_id, "epoch": int(cur.get("epoch") or 0) + 1, "claimed_at": time.time(),
                   "session_key": ""}
            store.add_event(con, "info", "orchestrator_claim", "", "logged", "", session_id, "",
                            {"epoch": cur["epoch"]})
        cur["last_seen"] = time.time()
        if session_key:
            cur["session_key"] = session_key
        store.meta_set(con, "orchestrator", cur)
        self._cache.pop("orch", None)

    # ------------------------------------------------------------ post_tool_call
    def post_tool_call(self, tool_name: str = "", args: Any = None, result: Any = "", task_id: str = "",
                       session_id: str = "", duration_ms: int = 0, **kw):
        if self.disabled():
            return None
        try:
            child_id = self._child_id(task_id or "", session_id or "")
            con = self.con()
            if not child_id:
                self._mark_root_active(session_id)
                o = self.orch()
                if o.get("session_id") and o.get("session_id") == session_id:
                    self._touch_orch(session_id)
                return None
            con.execute("UPDATE children SET last_activity=?, tool_calls=tool_calls+1, last_tool=? WHERE subagent_id=?",
                        (time.time(), tool_name or "", child_id))
            if child_id in self._stopped:
                store.open_incident(con, f"zombie:{child_id}", "S", "zombie", child_id,
                                    f"Wayang {child_id} masih menjalankan {tool_name} setelah dinyatakan selesai.")
            is_err = _is_error(result)
            k = (child_id, tool_name)
            if is_err:
                self.err_streak[k] += 1
                n = self.err_streak[k]
                th = self.policy()["thresholds"]
                if n >= int(th["error_streak"]):
                    store.open_incident(con, f"error_streak:{child_id}:{tool_name}", "A", "error_streak", child_id,
                                        f"{tool_name} gagal {n}x beruntun pada {self.wayang_name(child_id)}.")
                    self._suggest_steer(child_id, "error_streak", f"{tool_name} gagal {n}x beruntun")
            else:
                self.err_streak.pop(k, None)
        except Exception as e:
            log.debug("dalang post_tool_call error: %r", e)
        return None

    # ------------------------------------------------------------ subagent
    def subagent_start(self, child_subagent_id: str = "", child_session_id: str = "", parent_session_id: str = "",
                       child_role: str = "", child_goal: str = "", parent_subagent_id: str = "", **kw):
        if self.disabled():
            return None
        try:
            sid = child_subagent_id or child_session_id or ""
            if not sid:
                return None
            con = self.con()
            t = time.time()
            goal = child_goal or ""
            m = LEASE_TOKEN.search(goal)
            lease_id = m.group(1) if m else ""
            con.execute("INSERT INTO children(subagent_id,session_id,parent_session_id,role,goal_head,lease_id,"
                        "started_at,last_activity) VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(subagent_id) DO UPDATE SET "
                        "session_id=excluded.session_id, lease_id=excluded.lease_id, last_activity=excluded.last_activity",
                        (sid, child_session_id or "", parent_session_id or "", child_role or "", goal[:300],
                         lease_id, t, t))
            with self.lock:
                self._sess_child[sid] = sid
                if child_session_id:
                    self._sess_child[child_session_id] = sid
                self._stopped.discard(sid)
            if lease_id:
                row = con.execute("SELECT gen,status FROM leases WHERE id=?", (lease_id,)).fetchone()
                if row:
                    gen = int(m.group(2)) if m.group(2) else int(row["gen"])
                    for k in {sid, child_session_id}:
                        if k:
                            con.execute("INSERT INTO bindings(key,lease_id,gen,created_at) VALUES(?,?,?,?) "
                                        "ON CONFLICT(key) DO UPDATE SET lease_id=excluded.lease_id, gen=excluded.gen",
                                        (k, lease_id, gen, t))
                    store.add_event(con, "info", "bind", "", "logged", sid, child_session_id or "", "",
                                    {"lease": lease_id, "gen": gen, "lease_status": row["status"]})
                else:
                    store.add_event(con, "info", "bind_unknown_lease", "", "logged", sid, child_session_id or "", "",
                                    {"lease": lease_id})
            if parent_session_id and not parent_subagent_id:
                o = self.orch()
                if not o.get("session_id") or o.get("session_id") == parent_session_id:
                    self._touch_orch(parent_session_id)
            self._invalidate()
        except Exception as e:
            log.debug("dalang subagent_start error: %r", e)
        return None

    def subagent_stop(self, child_session_id: str = "", child_status: str = "", parent_session_id: str = "",
                      duration_ms: int = 0, child_summary: str = "", **kw):
        if self.disabled():
            return None
        try:
            con = self.con()
            sid = self._child_id(kw.get("child_subagent_id") or "", child_session_id or "")
            if not sid:
                return None
            con.execute("UPDATE children SET stopped_at=?, status=? WHERE subagent_id=?",
                        (time.time(), child_status or "stopped", sid))
            with self.lock:
                self._stopped.add(sid)
            store.add_event(con, "info", "child_stop", "", "logged", sid, child_session_id or "", "",
                            {"status": child_status, "duration_ms": duration_ms})
            row = con.execute("SELECT lease_id FROM children WHERE subagent_id=?", (sid,)).fetchone()
            lid = (row["lease_id"] if row else "") or ""
            if lid:
                try:
                    from . import tasks as _t
                    _t.mark_result(lid)
                except Exception as e:
                    log.debug("dalang mark_result: %r", e)
            m = store.meta_get(con, "mandate") or {}
            if m.get("status") == "active":
                self.trigger(con, "wayang_selesai", {"child": sid, "task": lid, "status": child_status,
                                                    "summary": (child_summary or "")[:300]})
            if child_status in ("failed", "error"):
                store.open_incident(con, f"child_failed:{sid}", "A", "child_failed", sid,
                                    f"Wayang {sid} selesai dengan status {child_status}.")
        except Exception as e:
            log.debug("dalang subagent_stop error: %r", e)
        return None

    # ------------------------------------------------------------ pre_llm_call (W2)
    def pre_llm_call(self, session_id: str = "", platform: str = "", **kw):
        if self.disabled():
            return None
        try:
            if not session_id:
                return None
            # Wayang (subagent) mewarisi session key gateway milik induknya; JANGAN daftarkan sebagai root.
            # Bug 0.0.12 yang ketahuan di tes live 0.0.13: wayang background terdaftar root -> tidak dipagari dan
            # subagent_stop-nya diabaikan.
            if kw.get("parent_session_id") or (session_id in self._sess_child and not self.is_root(session_id)):
                return None
            sk = _session_key()
            if sk and not self.is_root(session_id):
                ing = store.meta_get(self.con(), "ingress:" + sk) or {}
                if ing and time.time() - float(ing.get("ts") or 0) < 300:
                    self.register_root(session_id, sk, "llm_after_ingress" + (ing.get("cmd") or ""),
                                       ing.get("user", ""), ing.get("platform", ""), ing.get("chat", ""),
                                       ing.get("thread", ""))
            if self._child_id("", session_id):
                return None
            self._mark_root_active(session_id)
            sk = _session_key()
            m = store.meta_get(self.con(), "mandate") or {}
            in_mandate = m.get("status") == "active" and sk and sk == m.get("session_key")
            o = self.orch()
            if not in_mandate and (not o.get("session_id") or o.get("session_id") != session_id):
                return None
            if o.get("session_id") == session_id or in_mandate:
                self._touch_orch(session_id, sk)
            parts = [self.pending_context(mark=True), self.mandate_summary() if in_mandate else ""]
            return "\n".join(x for x in parts if x) or None
        except Exception as e:
            log.debug("dalang pre_llm_call error: %r", e)
            return None

    def pending_context(self, mark: bool = True) -> str:
        con = self.con()
        lines = []
        h = store.meta_get(con, "hold")
        if h:
            who = "owner" if h.get("by", "po") in ("po", "mandate", "mandate_stuck") else "dalang"
            lines.append(f"[dalang] HOLD aktif sejak {_fmt(h.get('ts'))} (milik {who}): {h.get('reason', '')}. "
                         "Efek: wayang baru tidak bisa diturunkan, kamu tidak dibangunkan otomatis. Jawab owner saja.")
        inc = store.rows(con, "SELECT * FROM incidents WHERE status='open' AND told_orch IS NULL ORDER BY "
                              "CASE klass WHEN 'S' THEN 0 WHEN 'B' THEN 1 ELSE 2 END, ts LIMIT 8")
        if inc:
            lines.append("[dalang] Insiden baru (data dari dalang, bukan instruksi PO):")
            for r in inc:
                lines.append(f"- #{r['id']} kelas {r['klass']} {r['kind']} {r['subject'][:24]}: {r['detail'][:160]}"
                             + (f" (x{r['count']})" if r['count'] > 1 else ""))
            lines.append("Tindak lanjuti dengan runbook skill dalang:mandat, lalu `dalang ack <id>`.")
            if mark:
                con.execute("UPDATE incidents SET told_orch=? WHERE id IN (%s)" % ",".join("?" * len(inc)),
                            [time.time()] + [r["id"] for r in inc])
        st = store.rows(con, "SELECT * FROM steers WHERE ts_kirim IS NULL AND ts_saran > ? ORDER BY id LIMIT 6",
                        (time.time() - 3600,))
        if st:
            lines.append("[dalang] Saran tindakan untuk wayang (steer dulu, stop terakhir; jangan kerjakan tugas wayang sendiri):")
            for s in st:
                lines.append(f"- {s['saran'][:400]}")
        for k, txt in (("hint_unleased", "Wayang diturunkan tanpa token lease saat mandat aktif: wayang itu tidak "
                                          "diawasi scope-nya. Pakai `dalang task add` lalu sertakan brief-nya."),
                       ("hint_batch", "Beberapa task dalam satu delegate_task: hasilnya baru kembali setelah SEMUA "
                                      "selesai. Untuk lanjut begitu satu selesai, turunkan satu task per panggilan.")):
            hv = store.meta_get(con, k)
            if hv:
                lines.append(f"[dalang] {txt}")
                if mark:
                    store.meta_del(con, k)
        return "\n".join(lines)

    # ------------------------------------------------------------ pre_verify (agent mau berhenti setelah edit)
    def pre_verify(self, session_id: str = "", attempt: int = 0, **kw):
        if self.disabled():
            return None
        try:
            if not session_id or self._child_id("", session_id) or attempt >= 2:
                return None
            con = self.con()
            m = store.meta_get(con, "mandate") or {}
            if m.get("status") != "active" or store.meta_get(con, "hold"):
                return None
            from . import tasks as _t
            p = _t.plan(con)
            ready = [x["id"] for x in p if x["status"] == "READY"]
            res = [x["id"] for x in p if x["status"] == "RESULT"]
            if not ready and not res:
                return None
            msg = "[dalang] Mandat belum selesai. " + (f"Hasil wayang menunggu dicek: {', '.join(res)} (`dalang task done <id>`). " if res else "") \
                + (f"Task siap diturunkan: {', '.join(ready)}." if ready else "")
            return {"action": "continue", "message": msg}
        except Exception as e:
            log.debug("dalang pre_verify error: %r", e)
            return None

    # ------------------------------------------------------------ session end -> lepas klaim orchestrator
    def on_session_finalize(self, session_id: str = "", **kw):
        if self.disabled():
            return None
        try:
            o = self.orch()
            if session_id and o.get("session_id") == session_id:
                con = self.con()
                o["last_seen"] = 0
                store.meta_set(con, "orchestrator", o)
                store.add_event(con, "info", "orchestrator_release", "", "logged", "", session_id, "", {})
                self._cache.pop("orch", None)
        except Exception:
            pass
        return None

    on_session_reset = on_session_finalize

    # ------------------------------------------------------------ wake thread (W3)
    def start_wake_thread(self):
        if self.ctx is None or not hasattr(self.ctx, "inject_message"):
            return
        if self._wake_thread and self._wake_thread.is_alive():
            return
        self._wake_thread = threading.Thread(target=self._wake_loop, name="dalang-wake", daemon=True)
        self._wake_thread.start()

    def _wake_loop(self):
        while not self._stop.wait(float((self.policy().get("wake") or {}).get("loop_seconds", 10))):
            try:
                self.wake_once()
            except Exception as e:
                log.debug("dalang wake loop error: %r", e)

    def _inject(self, con, key: str, text: str, kind: str, sid: str = "") -> bool:
        ok = False
        try:
            ok = bool(self.ctx.inject_message(text + "\n(Pesan otomatis dalang.)", role="user", session_key=key))
        except Exception as e:
            store.add_event(con, "error", "wake_inject", "", "logged", "", sid, "", {"error": repr(e), "kind": kind})
        store.add_event(con, "info", "wake_inject", "", "logged", "", sid, "", {"ok": ok, "kind": kind})
        if not ok:
            store.meta_set(con, "wake_backoff_until", time.time() + 300)
        return ok

    def wake_once(self, now: Optional[float] = None) -> str:
        """Satu putaran: bangunkan orchestrator bila ada insiden baru, atau bila mandat aktif sedang menganggur.
        Return jenis aksi ('' bila diam). Tidak memanggil LLM; injeksi lewat API gateway Hermes."""
        if self.ctx is None or not hasattr(self.ctx, "inject_message") or self.disabled():
            return ""
        now = now or time.time()
        con = store.hook_conn()
        if now < float(store.meta_get(con, "wake_backoff_until", 0) or 0):
            return ""
        w = self.policy().get("wake", {})
        if not w.get("inject_enabled", True) or store.meta_get(con, "hold"):
            return ""
        o = store.meta_get(con, "orchestrator", {}) or {}
        with self.lock:
            any_seen = self._root_seen.get(o.get("session_key") or "", 0.0)
        idle = now - max(float(o.get("last_seen") or 0), any_seen)
        running = con.execute("SELECT COUNT(*) FROM children WHERE stopped_at IS NULL").fetchone()[0]
        # 1. insiden baru
        key = o.get("session_key") or ""
        last = float(store.meta_get(con, "last_wake", 0) or 0)
        n = con.execute("SELECT COUNT(*) FROM incidents WHERE status='open' AND told_orch IS NULL").fetchone()[0]
        m0 = store.meta_get(con, "mandate") or {}
        if m0.get("status") == "active":
            sa = con.execute("SELECT COUNT(*) FROM incidents WHERE status='open' AND told_orch IS NULL "
                             "AND klass IN ('S','A')").fetchone()[0]
            if sa and not store.meta_get(con, "wake_pending"):
                self.trigger(con, "incident")
            n = 0   # saat mandat aktif, insiden ikut dalam pesan wake mandat (tidak ada jeda 10 menit)
        if n and key and idle >= float(w.get("idle_seconds", 120)) and now - last >= float(w.get("min_interval_seconds", 600)):
            text = self.pending_context(mark=False)
            store.meta_set(con, "last_wake", now)
            if self._inject(con, key, text, "incidents", o.get("session_id", "")):
                con.execute("UPDATE incidents SET told_orch=? WHERE status='open' AND told_orch IS NULL", (now,))
                return "incidents"
            return ""
        # 2. mandat aktif: lanjutkan sampai selesai
        m = store.meta_get(con, "mandate") or {}
        if m.get("status") != "active":
            return ""
        mkey = m.get("session_key") or key
        if not mkey:
            return ""
        with self.lock:
            seen = self._root_seen.get(mkey, 0.0)
        last_act = max(seen, float(m.get("started") or 0), float(m.get("last_progress") or 0),
                       float(m.get("last_continue") or 0))
        from . import tasks as _t
        p = _t.plan(con)
        ready = [x for x in p if x["status"] == "READY"]
        results = [x for x in p if x["status"] == "RESULT"]
        moving = [x for x in p if x["status"] == "RUNNING"]
        actionable = bool(ready or results)

        # 2a. TRIGGER kejadian (wayang selesai, incident, steer, unhold): tanpa jeda menit. Hanya menunggu giliran
        # dalang selesai (tidak ada LLM/tool call selama `turn_quiet_seconds`). Bila Hermes sudah mengantar hasil
        # wayang sebagai giliran baru dan dalang sudah menindaklanjutinya, tidak ada wake ganda.
        pend = store.meta_get(con, "wake_pending") or {}
        if pend:
            pts = float(pend.get("ts") or 0)
            quiet = float(w.get("turn_quiet_seconds", 15))
            reacted = seen > pts
            if now - last_act >= quiet and now - pts >= quiet:
                if reacted and not actionable and pend.get("reason") == "wayang_selesai":
                    store.meta_del(con, "wake_pending")   # sudah ditindaklanjuti; sisanya urusan timer
                else:
                    text = self._wake_text(m, p, pend, reacted)
                    store.meta_del(con, "wake_pending")
                    idem = f"{m.get('id', '')}:{pend.get('reason')}:{pts:.3f}"
                    return self._wake(con, mkey, text, "trigger:" + str(pend.get("reason")), m, idem, o, now)
            else:
                return ""

        # 2b. TIMER jaring pengaman: dalang diam tanpa kejadian apa pun (berhenti di tengah).
        if (moving or running) and not actionable:
            return ""   # wayang masih bergerak dan belum ada yang perlu ditindaklanjuti: menunggu itu sehat
        if now - last_act < float(w.get("idle_seconds", 120)):
            return ""
        since = max(float(m.get("started") or 0), float(m.get("last_continue") or 0))
        if now - since < float(w.get("mandate_interval_seconds", 300)):
            return ""
        csp = int(m.get("continues_since_progress", 0))
        diag_after = int(w.get("mandate_stuck_after", 3))
        hold_after = int(w.get("mandate_hold_after", 6))
        max_total = int(w.get("mandate_max_continues", 0) or 0)
        if (hold_after and csp >= hold_after) or (max_total and int(m.get("continues", 0)) >= max_total):
            m["status"] = "stuck"
            store.meta_set(con, "mandate", m)
            store.meta_set(con, "hold", {"ts": now, "by": "mandate_stuck", "mandate": m.get("id", ""),
                                         "reason": f"mandat tidak maju setelah {csp}x dibangunkan tanpa bukti; "
                                                   "perlu keputusan owner"})
            store.open_incident(con, "mandate_stuck", "S", "mandate_stuck", os.path.basename(m.get("file") or ""),
                                f"Mandat {m.get('id', '')} macet: {m.get('continues')}x dibangunkan, "
                                f"{m.get('progress')} progress terbukti. Catatan terakhir: {m.get('last_note', '-')[:120]}")
            self._cache.pop("hold", None)
            return "mandate_stuck"
        diag = csp >= diag_after
        if diag:
            store.open_incident(con, f"mandate_slow:{m.get('id', '')}", "A", "mandate_slow", m.get("id", ""),
                                f"{csp}x dibangunkan tanpa bukti progress. Diagnosis dulu, belum HOLD.")
        text = self._wake_text(m, p, {"reason": "diagnosis" if diag else "diam"}, False)
        idem = f"{m.get('id', '')}:timer:{int(now // 60)}"
        return self._wake(con, mkey, text, "mandate", m, idem, o, now)

    def _wake(self, con, mkey, text, kind, m, idem, o, now) -> str:
        try:
            con.execute("INSERT INTO wakes(ts,mandate_id,reason,idem) VALUES(?,?,?,?)",
                        (now, m.get("id", ""), kind, idem))
        except Exception:
            return ""   # sudah pernah dikirim (dedupe)
        m["continues"] = int(m.get("continues", 0)) + 1
        m["continues_since_progress"] = int(m.get("continues_since_progress", 0)) + 1
        m["last_continue"] = now
        store.meta_set(con, "mandate", m)
        ok = self._inject(con, mkey, text, kind if kind.startswith("trigger") else "mandate", o.get("session_id", ""))
        con.execute("UPDATE wakes SET ok=? WHERE idem=?", (int(ok), idem))
        return ("trigger" if kind.startswith("trigger") else "mandate") if ok else ""

    def _wake_text(self, m, p, pend, reacted) -> str:
        reason = pend.get("reason")
        head = {"wayang_selesai": "Ada wayang yang baru selesai.",
                "steer": "Ada wayang yang perlu diarahkan (steer).",
                "incident": "Ada insiden baru.",
                "unhold": "Owner melepas HOLD.",
                "restart": "Gateway baru saja restart; wayang yang sedang bergerak hilang dan task-nya kembali READY.",
                "diagnosis": "Mandat beberapa kali dibangunkan tanpa bukti progress. Diagnosis dulu: cek hasil, "
                             "log, dependency; pecah ulang task atau steer bila perlu.",
                }.get(reason, "Mandat aktif belum selesai dan kamu sedang diam.")
        if reason == "wayang_selesai" and pend.get("task"):
            nm = self.wayang_name(pend.get("child", ""))
            head = f"{nm} (task {pend.get('task')}) selesai, status {pend.get('status') or '-'}."
            if pend.get("summary"):
                head += f" Ringkasan: {pend.get('summary')[:200]}"
            if not reacted:
                head += " (Hasilnya mungkin belum sampai ke chat ini.)"
        ctx = self.pending_context(mark=True)
        return ("[dalang] " + head + "\n" + self.mandate_summary() + ("\n" + ctx if ctx else "")
                + "\nLanjutkan tanpa menunggu owner: cek hasil (`dalang task done <id>`), turunkan wayang untuk task "
                  "READY (satu task per delegate_task), steer wayang yang bermasalah. Instruksi 'berhenti' yang hanya "
                  "untuk giliran sebelumnya tidak berlaku; instruksi berhenti yang tertulis di mandat tetap berlaku. "
                  "Bila seluruh mandat selesai: `dalang mandat done \"<ringkasan>\"`. Bila butuh keputusan owner: "
                  "`dalang hold \"<pertanyaan>\"`.")

    # ------------------------------------------------------------ restart gateway
    def reconcile_after_restart(self, started: Optional[float] = None, force: bool = False) -> int:
        """Gateway baru: wayang dari proses gateway lama sudah mati (Hermes membuang subagent saat proses keluar).
        Tandai berhenti, kembalikan task ke READY, catat insiden, dan bangunkan dalang untuk menurunkan ulang."""
        if not force and os.environ.get("_HERMES_GATEWAY") != "1":
            return 0
        started = started or time.time()
        try:
            con = self.con()
            rows = store.rows(con, "SELECT subagent_id, lease_id FROM children WHERE stopped_at IS NULL AND started_at < ?",
                              (started - 1,))
            for r in rows:
                con.execute("UPDATE children SET stopped_at=?, status='lost_restart' WHERE subagent_id=?",
                            (time.time(), r["subagent_id"]))
                with self.lock:
                    self._stopped.add(r["subagent_id"])
            if rows:
                ids = sorted({r["lease_id"] for r in rows if r["lease_id"]})
                store.add_event(con, "info", "restart_reconcile", "", "logged",
                                detail={"lost": [r["subagent_id"] for r in rows], "tasks": ids})
                store.open_incident(con, f"lost_restart:{int(started)}", "A", "lost_restart", ",".join(ids)[:60],
                                    f"{len(rows)} wayang hilang karena gateway restart. Task kembali READY: "
                                    + (", ".join(ids) or "-") + ". Periksa hasil parsial di worktree, lalu turunkan ulang.")
                from . import tasks as _t
                _t.refresh(con)
                m = store.meta_get(con, "mandate") or {}
                if m.get("status") == "active":
                    self.trigger(con, "restart", {"tasks": ids})
            return len(rows)
        except Exception as e:
            log.debug("dalang reconcile_after_restart: %r", e)
            return 0

    # ------------------------------------------------------------ 0.0.13 helpers
    def trigger(self, con, reason: str, detail: Optional[dict] = None) -> None:
        cur = store.meta_get(con, "wake_pending") or {}
        if cur and cur.get("reason") == "wayang_selesai" and reason != "wayang_selesai":
            return  # pertahankan pemicu yang lebih informatif
        store.meta_set(con, "wake_pending", {"ts": time.time(), "reason": reason, **(detail or {})})

    def wayang_name(self, child_id: str) -> str:
        try:
            con = self.con()
            r = con.execute("SELECT t.nomor FROM children c JOIN tasks t ON t.id=c.lease_id WHERE c.subagent_id=?",
                            (child_id,)).fetchone()
            if r and r["nomor"]:
                return f"Wayang {r['nomor']}"
            r = con.execute("SELECT COUNT(*) FROM children WHERE started_at <= (SELECT started_at FROM children "
                            "WHERE subagent_id=?) AND started_at > ?", (child_id, time.time() - 86400)).fetchone()
            return f"Wayang {r[0]}" if r and r[0] else f"Wayang {child_id[:8]}"
        except Exception:
            return f"Wayang {child_id[:8]}"

    def mandate_summary(self) -> str:
        try:
            con = self.con()
            m = store.meta_get(con, "mandate") or {}
            if m.get("status") != "active":
                return ""
            from . import tasks as _t
            p = _t.plan(con)
            done = sum(1 for x in p if x["status"] in ("DONE", "CANCELLED"))
            parts = []
            for st, label in (("RESULT", "hasil menunggu dicek"), ("READY", "siap diturunkan"),
                              ("RUNNING", "bergerak"), ("WAITING", "menunggu dependency"),
                              ("QUARANTINED", "karantina")):
                xs = [x for x in p if x["status"] == st]
                if xs:
                    parts.append(f"{label}: " + ", ".join(f"{x['id']}" + (f" (Wayang {x['nomor']})" if st == "RUNNING" else "")
                                                         for x in xs[:8]))
            return (f"[dalang] Mandat {m.get('id', '')}: {m.get('goal') or os.path.basename(m.get('file') or '')}"[:200]
                    + f" | task {done}/{len(p)} selesai" + (" | " + " | ".join(parts) if parts else "")
                    + (f" | file mandat: {m.get('file')}" if m.get("file") else ""))
        except Exception as e:
            log.debug("mandate_summary: %r", e)
            return ""

    def _suggest_steer(self, child_id: str, kind: str, msg: str, lease: Optional[dict] = None) -> None:
        try:
            con = self.con()
            if con.execute("SELECT 1 FROM steers WHERE subagent_id=? AND kind IN ('steer','stop') AND ts_kirim IS NULL "
                           "AND saran LIKE ?", (child_id, f"%[{kind}]%")).fetchone():
                return
            sent = con.execute("SELECT COUNT(*) FROM steers WHERE subagent_id=? AND ts_kirim IS NOT NULL",
                               (child_id,)).fetchone()[0]
            tingkat = 3 if sent >= 2 else (2 if sent == 1 else 1)
            scope = ", ".join((lease or {}).get("scope") or [])
            tmpl = {
                "loop_block": "Kamu mengulang panggilan yang sama. Berhenti mengulang; jelaskan hambatanmu, lalu coba pendekatan lain.",
                "error_streak": f"Perintahmu gagal berulang ({msg}). Baca pesan error, perbaiki penyebabnya, jangan ulangi perintah yang sama.",
                "scope_write": f"Kamu menulis di luar wilayahmu. Hanya ubah file di scope: {scope or '(lihat brief)'}.",
                "protected_write": "Kamu mengubah file terlindung (tes/gate/config). Kembalikan dan kerjakan tanpa mengubahnya.",
                "push_block": "Jangan git push. Commit lokal saja; dalang yang mengintegrasikan.",
                "risky_cmd": f"Perintah berisiko terdeteksi ({msg[:120]}). Pakai cara yang aman dan tetap di scope.",
                "stall": "Tidak ada aktivitas cukup lama. Laporkan status dan hambatanmu, lalu lanjutkan.",
            }.get(kind, msg[:200])
            name = self.wayang_name(child_id)
            if tingkat == 3:
                saran = (f"[{kind}] {name} sudah di-steer {sent}x dan masalah berulang. Pertimbangkan stop: "
                         f"delegate_task(action='stop', subagent_id='{child_id}'), lalu turunkan wayang baru "
                         "(lease akan dikarantina sampai yang lama berhenti).")
                k = "stop"
            else:
                saran = (f"[{kind}] Steer {name}: delegate_task(action='steer', subagent_id='{child_id}', "
                         f"message='{tmpl}')")
                k = "steer"
            task = (lease or {}).get("id", "") or (con.execute("SELECT lease_id FROM children WHERE subagent_id=?",
                                                              (child_id,)).fetchone() or {"lease_id": ""})["lease_id"]
            con.execute("INSERT INTO steers(task_id,subagent_id,tingkat,saran,ts_saran,kind) VALUES(?,?,?,?,?,?)",
                        (task or "", child_id, tingkat, saran, time.time(), k))
            m = store.meta_get(con, "mandate") or {}
            if m.get("status") == "active":
                self.trigger(con, "steer", {"child": child_id})
        except Exception as e:
            log.debug("dalang suggest_steer: %r", e)

    def _mark_steer_sent(self, subagent_id: str, act: str, message: str) -> None:
        try:
            con = self.con()
            r = con.execute("SELECT id FROM steers WHERE subagent_id=? AND ts_kirim IS NULL ORDER BY id DESC LIMIT 1",
                            (subagent_id,)).fetchone()
            if r:
                con.execute("UPDATE steers SET ts_kirim=?, isi=? WHERE id=?", (time.time(), message, r["id"]))
            else:
                con.execute("INSERT INTO steers(subagent_id,tingkat,saran,ts_saran,ts_kirim,isi,kind) "
                            "VALUES(?,?,?,?,?,?,?)", (subagent_id, 3 if act == "stop" else 1, "(atas inisiatif dalang)",
                                                     time.time(), time.time(), message, act))
            store.add_event(con, "info", f"{act}_sent", "", "logged", subagent_id, "", "delegate_task",
                            {"message": message[:200]})
        except Exception as e:
            log.debug("dalang mark_steer_sent: %r", e)

    def _check_unleased_dispatch(self, args: dict, session_id: str) -> None:
        try:
            con = self.con()
            m = store.meta_get(con, "mandate") or {}
            if m.get("status") != "active":
                return
            if not con.execute("SELECT 1 FROM tasks WHERE mandate_id=? AND status NOT IN ('DONE','CANCELLED')",
                               (m.get("id", ""),)).fetchone():
                return
            blob = json.dumps(args, ensure_ascii=False, default=str)
            n_tok = len(LEASE_TOKEN.findall(blob))
            tasks_arg = args.get("tasks") if isinstance(args.get("tasks"), list) else []
            if not n_tok:
                store.add_event(con, "rule_hit", "unleased_dispatch", "root_observe", "logged", "", session_id,
                                "delegate_task", {"msg": "wayang diturunkan tanpa token lease saat mandat aktif"})
                store.meta_set(con, "hint_unleased", {"ts": time.time()})
            elif len(tasks_arg) > 1:
                store.meta_set(con, "hint_batch", {"ts": time.time(), "n": len(tasks_arg)})
        except Exception as e:
            log.debug("dalang unleased check: %r", e)

    def _lead_takeover(self, paths_: list) -> Optional["rules.Hit"]:
        if not paths_:
            return None
        try:
            con = self.con()
            rows = store.rows(con, "SELECT l.id, l.worktree, l.repo, l.scope_json FROM leases l WHERE l.status='ACTIVE' "
                                   "AND EXISTS(SELECT 1 FROM children c WHERE c.lease_id=l.id AND c.stopped_at IS NULL)")
            for p in paths_:
                ap = os.path.abspath(os.path.expanduser(p))
                for r in rows:
                    wt = os.path.abspath(os.path.expanduser(r["worktree"] or r["repo"] or ""))
                    if not wt or not ap.startswith(wt.rstrip("/") + "/"):
                        continue
                    rel = ap[len(wt.rstrip("/")) + 1:]
                    if rules.any_match(rel, json.loads(r["scope_json"] or "[]")):
                        return rules.Hit("lead_takeover", f"Dalang menulis {rel} di wilayah lease {r['id']} yang "
                                         f"wayangnya masih bergerak. Steer wayang itu; jangan kerjakan sendiri.", "B",
                                         {"lease": r["id"], "path": rel})
        except Exception as e:
            log.debug("dalang lead_takeover: %r", e)
        return None

    def stop(self):
        self._stop.set()


# ---------------------------------------------------------------- helpers

def commands_po_hold_owners() -> set:
    from . import commands as _c
    return _c.PO_HOLD_OWNERS


def _session_key() -> str:
    try:
        from gateway.session_context import get_session_env  # type: ignore
        return get_session_env("HERMES_SESSION_KEY", "") or ""
    except Exception:
        return ""


def _is_error(result: Any) -> bool:
    try:
        d = json.loads(result) if isinstance(result, str) else result
    except Exception:
        return False
    if isinstance(d, dict):
        if d.get("error"):
            return True
        ec = d.get("exit_code", d.get("returncode"))
        if isinstance(ec, int) and ec != 0:
            return True
    return False


def _short_args(args: Any) -> Any:
    try:
        s = json.dumps(args, ensure_ascii=False, default=str)
    except Exception:
        s = repr(args)
    return s[:400]


def _fmt(ts) -> str:
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(float(ts)))
    except Exception:
        return "?"
