# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""State dalang di SQLite (WAL). Dipakai bersama oleh plugin (thread gateway),
tick (proses cron) dan dalang (CLI). Transaksi selalu pendek."""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Iterable, Optional

from . import paths

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT NOT NULL, updated_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS leases (
  id TEXT PRIMARY KEY,
  gen INTEGER NOT NULL DEFAULT 1,
  status TEXT NOT NULL DEFAULT 'ACTIVE',        -- ACTIVE | REVOKED | RELEASED
  repo TEXT NOT NULL DEFAULT '',
  worktree TEXT NOT NULL DEFAULT '',
  base_sha TEXT NOT NULL DEFAULT '',
  scope_json TEXT NOT NULL DEFAULT '[]',
  protected_json TEXT NOT NULL DEFAULT '[]',
  allow_push INTEGER NOT NULL DEFAULT 0,
  acceptance TEXT NOT NULL DEFAULT '',
  goal TEXT NOT NULL DEFAULT '',
  created_at REAL NOT NULL,
  updated_at REAL NOT NULL,
  note TEXT NOT NULL DEFAULT '',
  after_json TEXT NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS bindings (
  key TEXT PRIMARY KEY,                           -- subagent_id atau session_id worker
  lease_id TEXT NOT NULL,
  gen INTEGER NOT NULL,
  created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS children (
  subagent_id TEXT PRIMARY KEY,
  session_id TEXT NOT NULL DEFAULT '',
  parent_session_id TEXT NOT NULL DEFAULT '',
  role TEXT NOT NULL DEFAULT '',
  goal_head TEXT NOT NULL DEFAULT '',
  lease_id TEXT NOT NULL DEFAULT '',
  started_at REAL NOT NULL,
  stopped_at REAL,
  status TEXT NOT NULL DEFAULT 'running',
  last_activity REAL NOT NULL,
  tool_calls INTEGER NOT NULL DEFAULT 0,
  last_tool TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS children_session ON children(session_id);
CREATE TABLE IF NOT EXISTS roots (
  session_id TEXT PRIMARY KEY,
  session_key TEXT NOT NULL DEFAULT '',
  user_id TEXT NOT NULL DEFAULT '',
  platform TEXT NOT NULL DEFAULT '',
  chat_id TEXT NOT NULL DEFAULT '',
  thread_id TEXT NOT NULL DEFAULT '',
  via TEXT NOT NULL DEFAULT '',
  anomaly TEXT NOT NULL DEFAULT '',
  first_seen REAL NOT NULL,
  last_seen REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS roots_key ON roots(session_key);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts REAL NOT NULL,
  kind TEXT NOT NULL,                             -- rule_hit | incident_signal | info | error
  rule TEXT NOT NULL DEFAULT '',
  mode TEXT NOT NULL DEFAULT '',
  action TEXT NOT NULL DEFAULT '',                -- blocked | would_block | logged
  task_id TEXT NOT NULL DEFAULT '',
  session_id TEXT NOT NULL DEFAULT '',
  tool TEXT NOT NULL DEFAULT '',
  detail TEXT NOT NULL DEFAULT '',
  fp INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS events_ts ON events(ts);
CREATE INDEX IF NOT EXISTS events_rule ON events(rule, ts);
CREATE TABLE IF NOT EXISTS incidents (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  dedupe TEXT NOT NULL UNIQUE,
  ts REAL NOT NULL,
  updated_at REAL NOT NULL,
  klass TEXT NOT NULL,                            -- A (macet/lambat) | B (melanggar mandat) | S (keamanan/zombie)
  kind TEXT NOT NULL,
  subject TEXT NOT NULL DEFAULT '',
  detail TEXT NOT NULL DEFAULT '',
  count INTEGER NOT NULL DEFAULT 1,
  status TEXT NOT NULL DEFAULT 'open',            -- open | ack | closed
  told_orch REAL,
  told_owner REAL
);
CREATE TABLE IF NOT EXISTS evidence (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts REAL NOT NULL,
  lease_id TEXT NOT NULL,
  gen INTEGER NOT NULL,
  kind TEXT NOT NULL,                             -- verify | integrate_check
  ok INTEGER NOT NULL,
  exit_code INTEGER,
  output_sha256 TEXT NOT NULL DEFAULT '',
  output_tail TEXT NOT NULL DEFAULT '',
  detail TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS rule_state (
  rule TEXT PRIMARY KEY,
  mode_since REAL NOT NULL,
  calls_seen INTEGER NOT NULL DEFAULT 0,
  promoted_at REAL,
  demoted_at REAL
);
CREATE TABLE IF NOT EXISTS tasks (
  id TEXT PRIMARY KEY,                            -- = id lease
  mandate_id TEXT NOT NULL DEFAULT '',
  nomor INTEGER NOT NULL DEFAULT 0,
  title TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'WAITING',         -- WAITING | READY | RUNNING | RESULT | DONE | FAILED | QUARANTINED | CANCELLED
  created_at REAL NOT NULL,
  updated_at REAL NOT NULL,
  done_at REAL,
  note TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS steers (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  incident_id INTEGER,
  task_id TEXT NOT NULL DEFAULT '',
  subagent_id TEXT NOT NULL DEFAULT '',
  tingkat INTEGER NOT NULL DEFAULT 1,             -- 1 steer | 2 steer ulang | 3 stop
  saran TEXT NOT NULL DEFAULT '',
  ts_saran REAL NOT NULL,
  ts_kirim REAL,
  isi TEXT NOT NULL DEFAULT '',
  kind TEXT NOT NULL DEFAULT 'steer'               -- steer | stop
);
CREATE TABLE IF NOT EXISTS wakes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts REAL NOT NULL,
  mandate_id TEXT NOT NULL DEFAULT '',
  reason TEXT NOT NULL,
  idem TEXT NOT NULL UNIQUE,
  ok INTEGER NOT NULL DEFAULT 0,
  detail TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts REAL NOT NULL,
  dari TEXT NOT NULL,                             -- 'dalang' | id task pengirim | 'sistem'
  ke TEXT NOT NULL,                               -- 'dalang' | id task penerima
  conv TEXT NOT NULL DEFAULT '',
  mandate_id TEXT NOT NULL DEFAULT '',
  task_id TEXT NOT NULL DEFAULT '',
  jenis TEXT NOT NULL DEFAULT 'text',             -- text | HANDOFF | REVIEW_REQUEST | TASK_COMPLETED | BLOCKER_ALERT | plan_request | plan_reply | idle
  isi TEXT NOT NULL DEFAULT '',
  payload TEXT NOT NULL DEFAULT '',
  sha256 TEXT NOT NULL DEFAULT '',
  delivered_at REAL,
  read_at REAL,
  reply_to INTEGER
);
CREATE INDEX IF NOT EXISTS messages_ke ON messages(ke, delivered_at);
CREATE TABLE IF NOT EXISTS nudges (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts REAL NOT NULL,
  subagent_id TEXT NOT NULL,
  kind TEXT NOT NULL DEFAULT '',
  tingkat INTEGER NOT NULL DEFAULT 1,
  text TEXT NOT NULL,
  delivered_at REAL,
  via TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS nudges_sub ON nudges(subagent_id, delivered_at);
CREATE TABLE IF NOT EXISTS approvals (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts REAL NOT NULL,
  task_id TEXT NOT NULL,
  gen INTEGER NOT NULL DEFAULT 0,
  plan_sha256 TEXT NOT NULL DEFAULT '',
  plan TEXT NOT NULL DEFAULT '',
  keputusan TEXT NOT NULL DEFAULT 'pending',      -- pending | approved | rejected
  oleh TEXT NOT NULL DEFAULT '',
  catatan TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS attempts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  task_id TEXT NOT NULL,
  gen INTEGER NOT NULL DEFAULT 0,
  subagent_id TEXT NOT NULL DEFAULT '',
  mulai REAL NOT NULL,
  selesai REAL,
  hasil TEXT NOT NULL DEFAULT '',                 -- '' | verified | rejected | stopped | lost
  alasan TEXT NOT NULL DEFAULT '',
  catatan TEXT NOT NULL DEFAULT ''                -- catatan serah-terima dari wayang
);
CREATE INDEX IF NOT EXISTS attempts_task ON attempts(task_id);
CREATE TABLE IF NOT EXISTS harness_caps (cap TEXT PRIMARY KEY, ok INTEGER NOT NULL, detail TEXT NOT NULL DEFAULT '', ts REAL NOT NULL);
CREATE TABLE IF NOT EXISTS heartbeat (name TEXT PRIMARY KEY, ts REAL NOT NULL, info TEXT NOT NULL DEFAULT '');
"""

_local = threading.local()


def connect(db: Optional[Path] = None, busy_ms: int = 2000) -> sqlite3.Connection:
    db = Path(db or paths.db_path())
    db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(db), timeout=busy_ms / 1000.0, isolation_level=None, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute(f"PRAGMA busy_timeout={int(busy_ms)}")
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=NORMAL")
    return con


def init(db: Optional[Path] = None) -> sqlite3.Connection:
    con = connect(db)
    con.executescript(SCHEMA)
    _migrate(con)
    return con


def _migrate(con: sqlite3.Connection) -> None:
    """Tambah kolom baru ke DB lama tanpa menghapus data."""
    try:
        cols = {r[1] for r in con.execute("PRAGMA table_info(leases)")}
        if "after_json" not in cols:
            con.execute("ALTER TABLE leases ADD COLUMN after_json TEXT NOT NULL DEFAULT '[]'")
    except sqlite3.OperationalError:
        pass
    try:  # 0.0.13: status karantina lease dicatat di kolom note; kolom told_owner untuk insiden
        cols = {r[1] for r in con.execute("PRAGMA table_info(incidents)")}
        if "told_owner" not in cols and "told_po" in cols:
            con.execute("ALTER TABLE incidents RENAME COLUMN told_po TO told_owner")
    except sqlite3.OperationalError:
        pass
    for table, col, ddl in (                      # 0.0.14: kepemilikan (scope) dan anti-ngawur
            ("leases", "mandate_id", "TEXT NOT NULL DEFAULT ''"),
            ("children", "conv", "TEXT NOT NULL DEFAULT ''"),
            ("children", "strikes", "INTEGER NOT NULL DEFAULT 0"),
            ("children", "frozen", "INTEGER NOT NULL DEFAULT 0"),
            ("children", "summary", "TEXT NOT NULL DEFAULT ''"),
            ("incidents", "conv", "TEXT NOT NULL DEFAULT ''"),
            ("tasks", "description", "TEXT NOT NULL DEFAULT ''"),
            ("tasks", "peran", "TEXT NOT NULL DEFAULT ''"),
            ("tasks", "plan_approval", "INTEGER NOT NULL DEFAULT 0"),
            ("tasks", "budget_calls", "INTEGER NOT NULL DEFAULT 0"),
            ("tasks", "budget_minutes", "INTEGER NOT NULL DEFAULT 0"),
            ("tasks", "verify_state", "TEXT NOT NULL DEFAULT ''"),
            ("tasks", "blocker", "TEXT NOT NULL DEFAULT ''"),
            ("steers", "conv", "TEXT NOT NULL DEFAULT ''")):
        try:
            cols = {r[1] for r in con.execute(f"PRAGMA table_info({table})")}
            if col not in cols:
                con.execute(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")
        except sqlite3.OperationalError:
            pass
    try:
        from . import scope as _scope
        _scope.migrate_legacy(con)
    except Exception:
        pass
    try:  # nama kolom lama dari versi berlabel orchestrator tertentu -> netral
        cols = {r[1] for r in con.execute("PRAGMA table_info(incidents)")}
        if "told_ujang" in cols and "told_orch" not in cols:
            con.execute("ALTER TABLE incidents RENAME COLUMN told_ujang TO told_orch")
    except sqlite3.OperationalError:
        pass


def shared_conn() -> sqlite3.Connection:
    """Koneksi per-thread untuk CLI/tick/slash (busy timeout 2 detik), dipakai ulang."""
    key = "cli:" + str(paths.db_path())
    cache = getattr(_local, "cons", None)
    if cache is None:
        cache = _local.cons = {}
    con = cache.get(key)
    if con is None:
        con = init(paths.db_path())
        cache[key] = con
    return con


def hook_conn() -> sqlite3.Connection:
    """Koneksi per-thread untuk hook (busy timeout pendek)."""
    key = str(paths.db_path())
    cache = getattr(_local, "cons", None)
    if cache is None:
        cache = _local.cons = {}
    con = cache.get(key)
    if con is None:
        con = init(paths.db_path())
        con.execute("PRAGMA busy_timeout=150")
        cache[key] = con
    return con


def now() -> float:
    return time.time()


# ---------- meta ----------

def meta_get(con, k: str, default: Any = None) -> Any:
    row = con.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
    if not row:
        return default
    try:
        return json.loads(row["v"])
    except Exception:
        return row["v"]


def meta_set(con, k: str, v: Any) -> None:
    con.execute("INSERT INTO meta(k,v,updated_at) VALUES(?,?,?) "
                "ON CONFLICT(k) DO UPDATE SET v=excluded.v, updated_at=excluded.updated_at",
                (k, json.dumps(v), now()))


def meta_del(con, k: str) -> None:
    con.execute("DELETE FROM meta WHERE k=?", (k,))


# ---------- events / incidents ----------

def add_event(con, kind: str, rule: str = "", mode: str = "", action: str = "", task_id: str = "",
              session_id: str = "", tool: str = "", detail: Any = "") -> int:
    if not isinstance(detail, str):
        detail = json.dumps(detail, ensure_ascii=False, default=str)
    cur = con.execute(
        "INSERT INTO events(ts,kind,rule,mode,action,task_id,session_id,tool,detail) VALUES(?,?,?,?,?,?,?,?,?)",
        (now(), kind, rule, mode, action, task_id or "", session_id or "", tool or "", detail[:4000]))
    return int(cur.lastrowid)


def open_incident(con, dedupe: str, klass: str, kind: str, subject: str, detail: str, conv: str = "") -> int:
    """Buka insiden atau tambah hitungan insiden terbuka yang sama (dedupe). `conv` = percakapan pemilik
    (kosong = berlaku umum); konteks insiden hanya disuntik ke percakapan pemiliknya."""
    iid = _open_incident(con, dedupe, klass, kind, subject, detail)
    if conv:
        con.execute("UPDATE incidents SET conv=? WHERE id=? AND conv=''", (conv, iid))
    return iid


def _open_incident(con, dedupe: str, klass: str, kind: str, subject: str, detail: str) -> int:
    t = now()
    row = con.execute("SELECT id,status FROM incidents WHERE dedupe=?", (dedupe,)).fetchone()
    if row and row["status"] == "open":
        con.execute("UPDATE incidents SET count=count+1, updated_at=?, detail=? WHERE id=?",
                    (t, detail[:2000], row["id"]))
        return int(row["id"])
    if row:  # pernah ditutup/ack -> buka ulang sebagai baru
        con.execute("UPDATE incidents SET status='open', count=1, ts=?, updated_at=?, detail=?, klass=?, kind=?, "
                    "subject=?, told_orch=NULL, told_owner=NULL WHERE id=?",
                    (t, t, detail[:2000], klass, kind, subject, row["id"]))
        return int(row["id"])
    cur = con.execute("INSERT INTO incidents(dedupe,ts,updated_at,klass,kind,subject,detail) VALUES(?,?,?,?,?,?,?)",
                      (dedupe, t, t, klass, kind, subject, detail[:2000]))
    return int(cur.lastrowid)


def rows(con, sql: str, args: Iterable = ()) -> list[dict]:
    return [dict(r) for r in con.execute(sql, tuple(args)).fetchall()]


def heartbeat(con, name: str, info: str = "") -> None:
    con.execute("INSERT INTO heartbeat(name,ts,info) VALUES(?,?,?) "
                "ON CONFLICT(name) DO UPDATE SET ts=excluded.ts, info=excluded.info", (name, now(), info))
