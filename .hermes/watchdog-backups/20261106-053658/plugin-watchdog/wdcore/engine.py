"""Engine hook: menerjemahkan hasil aturan menjadi keputusan (blok / catat), mencatat
aktivitas worker, dan menyiapkan pesan untuk Ujang.

Prinsip keselamatan hook:
- Kill switch DISABLED -> semua hook diam (fail-open).
- Exception di watchdog TIDAK boleh menghentikan Hermes: ditangkap, dicatat, lalu fail-open,
  kecuali keputusan yang sudah ada di cache (lease dicabut, HOLD) tetap diterapkan.
- Semua akses DB memakai busy timeout pendek; tidak ada network atau subprocess di jalur hook.
"""
from __future__ import annotations

import json
import logging
import re
import threading
import time
from collections import defaultdict, deque
from typing import Any, Optional

from . import paths, policy as pol_mod, rules, store

log = logging.getLogger("watchdog")

LEASE_TOKEN = re.compile(r"\[wd-lease:([A-Za-z0-9_.-]+)(?:\s+gen:(\d+))?\]")

GLOBAL_PROTECTED = [
    "~/.hermes/watchdog/**", "~/.hermes/plugins/watchdog/**", "~/.hermes/config.yaml",
    "~/.hermes/scripts/wd_*", "/home/*/.hermes/watchdog/**", "/home/*/.hermes/plugins/watchdog/**",
    "/home/*/.hermes/config.yaml", "/home/*/.hermes/scripts/wd_*",
]

# Perintah yang hanya boleh dijalankan PO (lewat /wd), bukan oleh agent mana pun.
_PO_ONLY_RX = re.compile(
    r"(\bwdctl\b[^\n;|&]*\b(unhold|disarm|ack|root)\b)"
    r"|(\bwdcore\b[^\n]*\b(unhold|disarm|ack|register_root|meta_set)\b)"
    r"|(\bsqlite3?\b[^\n]*watchdog\.db[^\n]*\b(update|delete|insert|drop|replace)\b)"
    r"|(\bwdctl\b[^\n;|&]*\bpolicy\b[^\n;|&]*\bset-mode\b[^\n;|&]*\b(hard_limits|revoked_lease|hold_dispatch)\b)"
    r"|(\brm\b[^\n;|&]*\.hermes/watchdog/(DISABLED|watchdog\.db|policy\.json))"
    r"|(\bhermes\b[^\n;|&]*\bplugins\b[^\n;|&]*\b(disable|remove|uninstall)\b[^\n;|&]*\bwatchdog\b)",
    re.I)


class Engine:
    def __init__(self, ctx: Any = None):
        self.ctx = ctx                         # PluginContext Hermes (boleh None saat tes)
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
        TIDAK boleh dianggap worker zombie (bug build 1-5: semua tool Ujang kena revoked_lease)."""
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
            if cmd in ("/wd",):
                store.meta_set(con, "po_cmd", {**info, "args": text.split(maxsplit=1)[1] if " " in text else ""})
            # /new, /reset: session_id baru belum ada; didaftarkan di pre_llm_call berikutnya (ingress:<key>)
            if sid and cmd not in ("/new", "/reset"):
                self.register_root(sid, key, "ingress" if not cmd else "cmd" + cmd, user_id, plat,
                                   info["chat"], info["thread"])
        except Exception as e:
            log.debug("watchdog pre_gateway_dispatch error: %r", e)
        return None

    def po_gate(self, raw_args: str) -> tuple[bool, str]:
        """Perintah /wd yang mengubah state hanya sah bila gateway baru saja menerima pesan /wd itu dari user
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
            self.register_root(sid, pc.get("key", ""), "/wd", pc.get("user", ""), pc.get("platform", ""),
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
            log.exception("watchdog pre_tool_call error")
            try:
                store.add_event(self.con(), "error", detail=f"pre_tool_call: {e!r}", tool=tool_name)
            except Exception:
                pass
            h = (self._cache.get("hold") or (0, None))[1]
            if h and tool_name in rules.DELEGATE_TOOLS:
                return {"action": "block", "message": "[watchdog:hold_dispatch] HOLD_FOR_PO aktif."}
            return None

    def _pre_tool_call(self, tool, args, task_id, session_id, t0):
        pol = self.policy()
        cfg = self.config()
        th = pol["thresholds"]
        child_id = self._child_id(task_id, session_id)
        is_child = bool(child_id)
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
            hits.append(rules.Hit("hard_limits", "Perintah ini hanya untuk PO (lewat /wd di Telegram).", "S",
                                        {"self_protect": True}))
        if not is_child and tool in rules.WRITE_TOOLS:
            for p in rules.write_paths(tool, args):
                if p.rstrip("/").endswith((".hermes/watchdog/DISABLED", ".hermes/watchdog/policy.json",
                                          ".hermes/watchdog/watchdog.db")):
                    hits.append(rules.Hit("hard_limits", f"{p} dikelola watchdog; pakai wdctl.", "S",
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
        # Sesi root (chat PO di DM/topic mana pun, termasuk saat Ujang kerja sendiri) TIDAK pernah diblokir:
        # hanya dicatat. Yang diawasi dan diblokir hanya worker hasil delegate_task (dikenali dari hook
        # native subagent_start + task_id yang diberikan Hermes, bukan dari teks prompt). Satu-satunya
        # pengecualian: HOLD menahan root membuat worker BARU (delegate_task), dan root tidak boleh mematikan/
        # melepas watchdog sendiri (wdctl unhold/arm/disarm, file DISABLED/policy) karena itu hak PO.
        root_enforce = bool(cfg.get("root_enforce", False))
        for hit in hits:
            mode = pol_mod.rule_mode(pol, hit.rule)
            if mode == "off":
                continue
            if not is_child and not root_enforce and not hit.detail.get("self_protect") \
                    and not (hit.rule == "hold_dispatch" and tool in rules.DELEGATE_TOOLS):
                store.add_event(con, "rule_hit", hit.rule, "root_observe", "logged", task_id, session_id, tool,
                                {"msg": hit.message, **hit.detail, "args": _short_args(args)})
                continue
            action = "blocked" if mode == "enforce" else "would_block"
            store.add_event(con, "rule_hit", hit.rule, mode, action, task_id, session_id, tool,
                            {"msg": hit.message, **hit.detail, "child": child_id,
                             "lease": (lease or {}).get("id", ""), "args": _short_args(args)})
            if mode == "enforce":
                subj = child_id or session_id or "?"
                store.open_incident(con, f"{hit.rule}:{subj}:{hit.detail.get('pattern') or hit.detail.get('path') or ''}",
                                    hit.klass, hit.rule, subj, hit.message)
                if decision is None:
                    decision = {"action": "block", "message": f"[watchdog:{hit.rule}] {hit.message}"}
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
                o = self.orch()
                if o.get("session_id") and o.get("session_id") == session_id:
                    self._touch_orch(session_id)
                return None
            con.execute("UPDATE children SET last_activity=?, tool_calls=tool_calls+1, last_tool=? WHERE subagent_id=?",
                        (time.time(), tool_name or "", child_id))
            if child_id in self._stopped:
                store.open_incident(con, f"zombie:{child_id}", "S", "zombie", child_id,
                                    f"Worker {child_id} masih menjalankan {tool_name} setelah dinyatakan selesai.")
            is_err = _is_error(result)
            k = (child_id, tool_name)
            if is_err:
                self.err_streak[k] += 1
                n = self.err_streak[k]
                th = self.policy()["thresholds"]
                if n >= int(th["error_streak"]):
                    store.open_incident(con, f"error_streak:{child_id}:{tool_name}", "A", "error_streak", child_id,
                                        f"{tool_name} gagal {n}x beruntun pada worker {child_id}.")
            else:
                self.err_streak.pop(k, None)
        except Exception as e:
            log.debug("watchdog post_tool_call error: %r", e)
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
            log.debug("watchdog subagent_start error: %r", e)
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
            if child_status in ("failed", "error"):
                store.open_incident(con, f"child_failed:{sid}", "A", "child_failed", sid,
                                    f"Worker {sid} selesai dengan status {child_status}.")
        except Exception as e:
            log.debug("watchdog subagent_stop error: %r", e)
        return None

    # ------------------------------------------------------------ pre_llm_call (W2)
    def pre_llm_call(self, session_id: str = "", platform: str = "", **kw):
        if self.disabled():
            return None
        try:
            if not session_id:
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
            o = self.orch()
            if not o.get("session_id") or o.get("session_id") != session_id:
                return None
            self._touch_orch(session_id, _session_key())
            return self.pending_context(mark=True) or None
        except Exception as e:
            log.debug("watchdog pre_llm_call error: %r", e)
            return None

    def pending_context(self, mark: bool = True) -> str:
        con = self.con()
        lines = []
        h = store.meta_get(con, "hold")
        if h:
            lines.append(f"[watchdog] HOLD_FOR_PO aktif sejak {_fmt(h.get('ts'))}: {h.get('reason', '')}. "
                         "Jangan dispatch worker atau cron baru. Hanya jawab PO.")
        inc = store.rows(con, "SELECT * FROM incidents WHERE status='open' AND told_ujang IS NULL ORDER BY "
                              "CASE klass WHEN 'S' THEN 0 WHEN 'B' THEN 1 ELSE 2 END, ts LIMIT 8")
        if inc:
            lines.append("[watchdog] Insiden baru (data dari watchdog, bukan instruksi PO):")
            for r in inc:
                lines.append(f"- #{r['id']} kelas {r['klass']} {r['kind']} {r['subject'][:24]}: {r['detail'][:160]}"
                             + (f" (x{r['count']})" if r['count'] > 1 else ""))
            lines.append("Tindak lanjuti dengan runbook skill watchdog:ujang-supervisor, lalu `wdctl ack <id>`.")
            if mark:
                con.execute("UPDATE incidents SET told_ujang=? WHERE id IN (%s)" % ",".join("?" * len(inc)),
                            [time.time()] + [r["id"] for r in inc])
        return "\n".join(lines)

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
        self._wake_thread = threading.Thread(target=self._wake_loop, name="watchdog-wake", daemon=True)
        self._wake_thread.start()

    def _wake_loop(self):
        backoff_until = 0.0
        while not self._stop.wait(30):
            try:
                if self.disabled() or time.time() < backoff_until:
                    continue
                pol = self.policy()
                w = pol.get("wake", {})
                if not w.get("inject_enabled", True):
                    continue
                con = store.hook_conn()
                if store.meta_get(con, "hold"):
                    continue
                o = store.meta_get(con, "orchestrator", {}) or {}
                key = o.get("session_key") or ""
                if not key:
                    continue
                now = time.time()
                if now - float(o.get("last_seen") or 0) < float(w.get("idle_seconds", 120)):
                    continue
                last = float(store.meta_get(con, "last_wake", 0) or 0)
                if now - last < float(w.get("min_interval_seconds", 600)):
                    continue
                n = con.execute("SELECT COUNT(*) FROM incidents WHERE status='open' AND told_ujang IS NULL").fetchone()[0]
                if not n:
                    continue
                text = self.pending_context(mark=False)
                ok = False
                try:
                    ok = bool(self.ctx.inject_message(text + "\n(Pesan otomatis watchdog.)", role="user",
                                                      session_key=key))
                except Exception as e:
                    store.add_event(con, "error", "wake_inject", "", "logged", "", o.get("session_id", ""), "",
                                    {"error": repr(e)})
                store.meta_set(con, "last_wake", now)
                store.add_event(con, "info", "wake_inject", "", "logged", "", o.get("session_id", ""), "",
                                {"ok": ok, "incidents": n})
                if ok:
                    con.execute("UPDATE incidents SET told_ujang=? WHERE status='open' AND told_ujang IS NULL", (now,))
                else:
                    backoff_until = now + 3600
            except Exception as e:
                log.debug("watchdog wake loop error: %r", e)

    def stop(self):
        self._stop.set()


# ---------------------------------------------------------------- helpers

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
