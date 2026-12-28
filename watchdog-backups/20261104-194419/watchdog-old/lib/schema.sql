CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT NOT NULL);            -- schema_version, epoch, verify.V-xx
CREATE TABLE tasks(
  task_id TEXT PRIMARY KEY, contract_json TEXT NOT NULL, novelty_key TEXT NOT NULL,
  state TEXT NOT NULL, created_at REAL NOT NULL, updated_at REAL NOT NULL);
CREATE TABLE task_deps(task_id TEXT NOT NULL, depends_on TEXT NOT NULL, PRIMARY KEY(task_id,depends_on));
CREATE TABLE leases(
  lease_id TEXT PRIMARY KEY, task_id TEXT NOT NULL, generation INTEGER NOT NULL,
  state TEXT NOT NULL,                       -- PLANNED|ACTIVE|REVOKING|QUIESCED|RELEASED|QUARANTINED
  repo TEXT NOT NULL, worktree TEXT NOT NULL, branch TEXT NOT NULL, base_sha TEXT NOT NULL,
  globs_json TEXT NOT NULL, readonly_json TEXT NOT NULL, mandate_json TEXT NOT NULL,
  subagent_id TEXT, child_session_id TEXT,
  created_at REAL NOT NULL, revoked_at REAL, quiesced_at REAL,
  UNIQUE(task_id, generation));
CREATE TABLE child_map(child_session_id TEXT PRIMARY KEY, lease_id TEXT, subagent_id TEXT, task_id_hint TEXT, started_at REAL, stopped_at REAL, status TEXT);
CREATE TABLE events(                          -- ditulis plugin; append-only
  id INTEGER PRIMARY KEY, ts REAL NOT NULL, lease_id TEXT, session_id TEXT, task_id TEXT,
  kind TEXT NOT NULL,                         -- tool|tool_blocked|approval_req|approval_resp|llm|child_start|child_stop|hook_error
  tool TEXT, sig TEXT, ok INTEGER, dur_ms INTEGER, detail_json TEXT);
CREATE INDEX ev_lease_ts ON events(lease_id, ts);
CREATE TABLE probes(                          -- ditulis wd_tick
  id INTEGER PRIMARY KEY, ts REAL NOT NULL, lease_id TEXT NOT NULL, ok INTEGER NOT NULL, err TEXT,
  procs INTEGER, cpu_ticks INTEGER, newest_mtime REAL, diff_hash TEXT, index_lock INTEGER, progress_hash TEXT);
CREATE TABLE incidents(
  incident_key TEXT PRIMARY KEY, lease_id TEXT, class TEXT NOT NULL,   -- A|B|S
  rule TEXT NOT NULL, state TEXT NOT NULL,                              -- OPEN|STEERED|ESCALATED|RESOLVED|ACKED
  first_seen REAL, last_seen REAL, count INTEGER DEFAULT 1, packet_json TEXT,
  notified_at REAL, injected_at REAL, inject_ok INTEGER, acked_at REAL);
-- Sumber read-only milik Hermes (JANGAN ditulis): ~/.hermes/state.db, tabel async_delegations (S7).
-- Buka dengan URI 'file:...state.db?mode=ro' dan PRAGMA query_only=1.
CREATE TABLE journal(                         -- intent→confirm; append-only
  id INTEGER PRIMARY KEY, ts REAL NOT NULL, epoch INTEGER NOT NULL, actor TEXT NOT NULL,
  key TEXT NOT NULL, phase TEXT NOT NULL CHECK(phase IN('intent','confirm','abort')),
  type TEXT NOT NULL, lease_id TEXT, payload_json TEXT, UNIQUE(key, phase));
CREATE TABLE approvals(id INTEGER PRIMARY KEY, ts REAL, lease_id TEXT, req_hash TEXT, state TEXT, delivered_at REAL, answered_at REAL, resolution TEXT);
CREATE TABLE outbox(id INTEGER PRIMARY KEY, kind TEXT, dedupe_key TEXT UNIQUE, payload_json TEXT, attempts INTEGER DEFAULT 0, next_at REAL, status TEXT, last_error TEXT);
CREATE TABLE health(name TEXT PRIMARY KEY, ok INTEGER, detail TEXT, ts REAL);   -- satu penulis per entri
