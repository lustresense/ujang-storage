# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Tes 0.0.13: task + dependency, wayang paralel, wake berbasis kejadian, bukti, steer dulu stop terakhir,
karantina, lead_takeover, dedupe wake, restart gateway (state dari DB). Tanpa Hermes (ctx palsu)."""
import os
import sqlite3
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

from dlcore import commands, engine as eng_mod, scope, store, tasks  # noqa: E402
from test_dalang import Base, hold_now, mandate_now, pending_now  # noqa: E402

KEY = "agent:main:telegram:dm:931"


class _Ctx:
    def __init__(self):
        self.sent = []

    def inject_message(self, text, role="user", session_key=""):
        self.sent.append((session_key, text))
        return True


class MandatBase(Base):
    def setUp(self):
        super().setUp()
        self.ctx = _Ctx()
        self.e.ctx = self.ctx
        self.orig = eng_mod._session_key
        eng_mod._session_key = lambda: KEY
        # Tes 0.0.13 menguji alur manual (dalang menjalankan `task done`, dalang yang men-steer). Bukti otomatis dan
        # arahan otomatis 0.0.14 diuji di test_v0014.py.
        from dlcore import policy as _pol
        pol = _pol.load_policy(); pol["mandate"]["auto_verify"] = False; pol["drift"]["enabled"] = False
        _pol.save_policy(pol); self.e._pol = None
        self.wt = os.path.join(self.tmp, "wt")
        os.makedirs(self.wt)
        self.f = os.path.join(self.tmp, "MANDAT.md")
        open(self.f, "w").write("# mandat\nbangun A, B paralel, lalu C setelah A\n")
        self.e.pre_tool_call(tool_name="terminal", args={"command": f"dalang mandat start {self.f}"},
                             task_id="", session_id="root1")
        r = commands.mandate_start(self.f, goal="tes")
        self.assertTrue(r["ok"], r)
        self.mid = r["mandate"]["id"]

    def tearDown(self):
        eng_mod._session_key = self.orig
        super().tearDown()

    def add(self, tid, scope, after=None, acc=None):
        r = tasks.add(tid, f"task {tid}", self.wt, [scope], worktree=self.wt,
                      acceptance=acc or f"test -f {self.wt}/{tid}.ok", after=after, no_git=True, base_sha="x")
        self.assertTrue(r["ok"], r)
        return r

    def status(self, tid):
        return tasks.get(tid)["status"]

    def idle(self, seconds_ago):
        self.e._root_seen[KEY] = time.time() - seconds_ago


class TestTaskModel(MandatBase):
    def test_trivial_acceptance_rejected(self):
        for acc in ("true", "echo ok", ":", "pytest || true", "exit 0", ""):
            r = tasks.add("T" + str(abs(hash(acc)) % 999), "x", self.wt, ["a/**"], acceptance=acc, no_git=True)
            self.assertFalse(r["ok"], acc)
        self.assertFalse(commands.mandate_start(self.f, acceptance="echo selesai")["ok"])

    def test_dependency_and_overlap(self):
        self.add("A", "src/a/**")
        self.add("B", "src/b/**")
        self.add("C", "src/a/**", after=["A"])          # berurutan: boleh menyentuh wilayah A
        r = tasks.add("D", "d", self.wt, ["src/**"], worktree=self.wt, acceptance="test -f x", no_git=True)
        self.assertFalse(r["ok"])                       # paralel dan bertumpuk dengan A/B: ditolak
        self.assertEqual(self.status("A"), "READY")
        self.assertEqual(self.status("B"), "READY")
        self.assertEqual(self.status("C"), "WAITING")

    def test_task_done_requires_machine_evidence_and_unlocks_dependents(self):
        self.add("A", "src/a/**")
        self.add("C", "src/c/**", after=["A"])
        r = tasks.done("A")
        self.assertFalse(r["ok"])                       # file bukti belum ada: ditolak
        self.assertEqual(self.status("A"), "RESULT")
        self.assertTrue(any(i["kind"] == "task_reject" for i in commands.incidents()))
        open(os.path.join(self.wt, "A.ok"), "w").write("ok")
        r = tasks.done("A")
        self.assertTrue(r["ok"], r)
        self.assertEqual(self.status("A"), "DONE")
        self.assertIn("C", r["ready_now"])
        self.assertEqual(int(mandate_now()["progress"]), 1)

    def test_forged_completion_rejected(self):
        self.add("A", "src/a/**")
        self.assertFalse(commands.mandate_progress("sudah selesai kok")["ok"])
        r = commands.mandate_done("semua beres")
        self.assertFalse(r["ok"])
        self.assertIn("A", r["error"])
        self.assertIsNone(hold_now())
        open(os.path.join(self.wt, "A.ok"), "w").write("ok")
        self.assertTrue(tasks.done("A")["ok"])
        self.assertFalse(commands.mandate_done("A selesai")["ok"])
        review = commands.mandate_review("Lead memeriksa hasil A", "test -f " + os.path.join(self.wt, "A.ok"))
        self.assertTrue(review["ok"], review)
        self.assertTrue(commands.mandate_done("A selesai")["ok"])
        self.assertEqual(hold_now()["by"], "mandate")

    def test_mandate_acceptance_checked_at_done(self):
        con = store.shared_conn()
        m = mandate_now(); m["acceptance"] = f"test -f {self.wt}/FINAL"; scope.mandate_set(con, m)
        self.add("A", "src/a/**"); open(os.path.join(self.wt, "A.ok"), "w").write("ok"); tasks.done("A")
        self.assertFalse(commands.mandate_done("x")["ok"])
        open(os.path.join(self.wt, "FINAL"), "w").write("ok")
        self.assertFalse(commands.mandate_done("x")["ok"])
        review = commands.mandate_review("Lead memeriksa seluruh task", "test -f " + os.path.join(self.wt, "FINAL"))
        self.assertTrue(review["ok"], review)
        self.assertTrue(commands.mandate_done("x")["ok"])

    def test_hold_warning_at_start(self):
        # 0.0.14: satu mandat aktif per percakapan; HOLD owner menolak mandat baru (tidak bisa dilompati)
        r = commands.mandate_start(self.f)
        self.assertFalse(r["ok"]); self.assertIn("mandat aktif", r["error"])
        conv = mandate_now()["conv"]
        commands.mandate_stop("po", conv)
        commands.hold("tes", by="po", conv=conv)
        r = commands.mandate_start(self.f, conv=conv)
        self.assertFalse(r["ok"])
        self.assertIn("HOLD", r["error"])
        self.assertIn("/dalang unhold", r["error"])
        commands.unhold(by="po", conv=conv)
        commands.hold("jeda", by="orchestrator", conv=conv)
        r = commands.mandate_start(self.f, conv=conv)
        self.assertTrue(r["ok"], r)
        self.assertIn("HOLD", r["note"])


class TestEventWake(MandatBase):
    def setUp(self):
        super().setUp()
        self.add("A", "src/a/**")
        self.add("B", "src/b/**")
        self.add("C", "src/c/**", after=["A"])
        self.spawn(sid="wA", sess="sA", parent="root1", goal="[dalang-lease:A gen:1] kerjakan A")
        self.spawn(sid="wB", sess="sB", parent="root1", goal="[dalang-lease:B gen:1] kerjakan B")
        self.idle(5)

    def test_wake_when_one_wayang_finishes_while_other_still_running(self):
        """Bug 0.0.12: wake mandat diblok selama ada wayang lain yang jalan."""
        self.assertEqual(self.status("A"), "RUNNING")
        self.assertEqual(self.e.wake_once(), "")        # dua wayang bergerak, tidak ada yang perlu: diam
        self.e.subagent_stop(child_session_id="sA", child_status="completed", child_summary="A beres")
        self.assertEqual(self.status("A"), "RESULT")
        self.assertEqual(self.status("B"), "RUNNING")
        self.assertEqual(self.e.wake_once(), "")        # tunggu giliran dalang tenang (quiet 15 dtk)
        r = self.e.wake_once(now=time.time() + 20)
        self.assertEqual(r, "trigger", self.ctx.sent)
        k, text = self.ctx.sent[-1]
        self.assertEqual(k, KEY)
        self.assertIn("Wayang 1", text)
        self.assertIn("task A", text)
        self.assertIn("dalang task done", text)
        self.assertIn("B (Wayang 2)", text)             # ringkasan: B masih bergerak

    def test_no_duplicate_wake_after_hermes_delivered_result_and_dalang_acted(self):
        self.e.subagent_stop(child_session_id="sA", child_status="completed")
        open(os.path.join(self.wt, "A.ok"), "w").write("ok")
        self.e._root_seen[KEY] = time.time() + 1    # Hermes mengantar hasil, dalang mengambil giliran...
        self.assertTrue(tasks.done("A")["ok"])     # ...dan menutup task A; lalu menurunkan C
        self.spawn(sid="wC", sess="sC", parent="root1", goal="[dalang-lease:C gen:1]")
        n = len(self.ctx.sent)
        self.assertEqual(self.e.wake_once(now=time.time() + 30), "")
        self.assertEqual(len(self.ctx.sent), n)

    def test_wake_if_result_never_reached_dalang(self):
        """Hipotesis bug rute #131578: hasil wayang tidak sampai ke chat dalang -> Dalang tetap membangunkan."""
        self.idle(60)
        self.e.subagent_stop(child_session_id="sA", child_status="completed")
        r = self.e.wake_once(now=time.time() + 20)
        self.assertEqual(r, "trigger")
        self.assertIn("mungkin belum sampai", self.ctx.sent[-1][1])

    def test_trigger_survives_gateway_restart(self):
        self.idle(60)
        self.e.subagent_stop(child_session_id="sA", child_status="completed")
        e2 = eng_mod.Engine(self.ctx)                # proses baru, state dari DB
        self.assertEqual(e2.wake_once(now=time.time() + 20), "trigger")

    def test_gateway_restart_reconciles_lost_wayang(self):
        self.idle(60)
        e2 = eng_mod.Engine(self.ctx)
        n = e2.reconcile_after_restart(started=time.time() + 5, force=True)
        self.assertEqual(n, 2)
        self.assertEqual(self.status("A"), "READY")
        self.assertEqual(self.status("B"), "READY")
        self.assertTrue(any(i["kind"] == "lost_restart" for i in commands.incidents()))
        self.assertEqual(e2.wake_once(now=time.time() + 20), "trigger")
        self.assertIn("Gateway baru saja restart", self.ctx.sent[-1][1])

    def test_wake_is_deduplicated(self):
        self.idle(60)
        self.e.subagent_stop(child_session_id="sA", child_status="completed")
        self.assertEqual(self.e.wake_once(now=time.time() + 20), "trigger")
        n = len(self.ctx.sent)
        self.assertEqual(self.e.wake_once(now=time.time() + 25), "")
        self.assertEqual(len(self.ctx.sent), n)

    def test_hold_blocks_wake_and_unhold_triggers(self):
        commands.hold("tunggu", by="po")
        self.e.subagent_stop(child_session_id="sA", child_status="completed")
        self.assertEqual(self.e.wake_once(now=time.time() + 60), "")
        commands.unhold(by="po")
        self.idle(60)
        self.assertEqual(self.e.wake_once(now=time.time() + 20), "trigger")
        self.assertIn("Owner melepas HOLD", self.ctx.sent[-1][1])

    def test_mandate_summary_injected_every_turn(self):
        out = self.e.pre_llm_call(session_id="root1")
        self.assertIn(f"Mandat {self.mid}", out)
        self.assertIn("bergerak", out)
        self.assertIn("menunggu dependency: C", out)

    def test_pre_verify_keeps_dalang_going_when_ready_tasks(self):
        self.e.subagent_stop(child_session_id="sA", child_status="completed")
        r = self.e.pre_verify(session_id="root1", attempt=0)
        self.assertEqual(r["action"], "continue")
        self.assertIn("A", r["message"])
        self.assertIsNone(self.e.pre_verify(session_id="sB", attempt=0))   # wayang: tidak


class TestSteer(MandatBase):
    def setUp(self):
        super().setUp()
        self.add("A", "src/a/**")
        self.spawn(sid="wA", sess="sA", parent="root1", goal="[dalang-lease:A gen:1]")

    def loop(self):
        for _ in range(8):
            self.call("terminal", {"command": "cat same.txt"}, task_id="wA", session_id="sA")

    def test_steer_first_then_stop(self):
        self.loop()
        con = store.shared_conn()
        s = store.rows(con, "SELECT * FROM steers WHERE subagent_id='wA'")
        self.assertEqual(len(s), 1)
        self.assertEqual(s[0]["tingkat"], 1)
        self.assertIn("action='steer'", s[0]["saran"])
        ctx = self.e.pending_context(mark=False)
        self.assertIn("steer dulu, stop terakhir", ctx)
        self.assertIn("subagent_id='wA'", ctx)
        # dalang benar-benar men-steer -> tercatat terkirim
        self.call("delegate_task", {"action": "steer", "subagent_id": "wA", "message": "ganti cara"}, session_id="root1")
        self.assertIsNotNone(store.rows(con, "SELECT ts_kirim FROM steers WHERE subagent_id='wA'")[0]["ts_kirim"])
        self.e.history.clear(); self.loop()
        self.call("delegate_task", {"action": "steer", "subagent_id": "wA", "message": "ganti cara lagi"}, session_id="root1")
        self.e.history.clear(); self.loop()
        last = store.rows(con, "SELECT * FROM steers WHERE subagent_id='wA' ORDER BY id DESC LIMIT 1")[0]
        # Quality loops steer first and must not auto-stop the worker.
        self.assertEqual(last["tingkat"], 2)
        self.assertNotEqual(last["kind"], "stop")
        self.assertNotIn("action='stop'", last["saran"])

    def test_lead_takeover_logged_not_blocked(self):
        p = os.path.join(self.wt, "src", "a", "x.py")
        r = self.call("write_file", {"path": p, "content": "x"}, session_id="root1")
        self.assertIsNone(r)                           # dalang tidak diblokir
        self.assertTrue(any(i["kind"] == "lead_takeover" for i in commands.incidents()))
        r = self.call("write_file", {"path": os.path.join(self.wt, "INTEGRASI.md"), "content": "x"}, session_id="root1")
        self.assertEqual(sum(1 for i in commands.incidents() if i["kind"] == "lead_takeover"), 1)

    def test_unleased_dispatch_hint(self):
        self.call("delegate_task", {"goal": "kerjakan sesuatu tanpa brief"}, session_id="root1")
        self.assertIn("tanpa token lease", self.e.pending_context(mark=True))
        self.assertNotIn("tanpa token lease", self.e.pending_context(mark=True))


class TestMigration013(Base):
    def test_old_db_columns_migrated(self):
        db = Path(os.environ["DALANG_HOME"]) / "old.db"
        c = sqlite3.connect(db)
        c.executescript("CREATE TABLE incidents (id INTEGER PRIMARY KEY, dedupe TEXT UNIQUE, ts REAL, updated_at REAL, "
                        "klass TEXT, kind TEXT, subject TEXT DEFAULT '', detail TEXT DEFAULT '', count INTEGER DEFAULT 1, "
                        "status TEXT DEFAULT 'open', told_ujang REAL, told_po REAL);"
                        "INSERT INTO incidents(dedupe,ts,updated_at,klass,kind,told_po) VALUES('x',1,1,'A','k',5);")
        c.commit(); c.close()
        con = store.init(db)
        cols = {r[1] for r in con.execute("PRAGMA table_info(incidents)")}
        self.assertIn("told_owner", cols); self.assertIn("told_orch", cols)
        self.assertEqual(con.execute("SELECT told_owner FROM incidents").fetchone()[0], 5)
        for t in ("tasks", "steers", "wakes"):
            self.assertTrue(con.execute("SELECT 1 FROM sqlite_master WHERE name=?", (t,)).fetchone(), t)


if __name__ == "__main__":
    unittest.main()


class TestChildNotRoot(MandatBase):
    def test_background_wayang_inheriting_session_key_is_not_registered_root(self):
        """Regresi tes live 0.0.13: wayang background mewarisi session key gateway; pre_llm_call-nya mendaftarkan
        wayang sebagai root -> tidak dipagari dan subagent_stop diabaikan."""
        con = store.shared_conn()
        store.meta_set(con, "ingress:" + KEY, {"key": KEY, "sid": "root1", "user": "931", "ts": time.time()})
        self.add("A", "src/a/**")
        self.spawn(sid="wA", sess="sA", parent="root1", goal="[dalang-lease:A gen:1]")
        self.e.pre_llm_call(session_id="sA", parent_session_id="root1")
        self.assertFalse(self.e.is_root("sA"))
        self.e.pre_llm_call(session_id="sA")          # tanpa parent_session_id pun tetap dikenali wayang
        self.assertFalse(self.e.is_root("sA"))
        self.e.subagent_stop(child_session_id="sA", child_status="completed")
        self.assertEqual(self.status("A"), "RESULT")


class TestSshScopeGate(MandatBase):
    """Repo owner ada di WSL lewat SSH: tulisan wayang lewat `ssh ...` tidak terbaca sebagai path oleh hook.
    Gerbang `dalang task done` membaca `git diff` DI MESIN REPO lewat runner SSH, jadi file di luar scope tetap
    ketahuan, apa pun cara menulisnya. Di sini 'SSH' = `sh -c` (runner memakai prefix config remote.ssh)."""

    def git(self, *a):
        import subprocess
        subprocess.run(["git", "-C", self.repo, *a], check=True, capture_output=True)

    def setUp(self):
        super().setUp()
        from dlcore import policy
        cfg = policy.load_config(); cfg.setdefault("remote", {})["ssh"] = ["sh", "-c"]; policy.save_config(cfg)
        self.repo = os.path.join(self.tmp, "repo")
        os.makedirs(os.path.join(self.repo, "src"))
        self.git("init", "-q"); self.git("config", "user.email", "t@t"); self.git("config", "user.name", "t")
        open(os.path.join(self.repo, "src", "a.py"), "w").write("a\n")
        self.git("add", "-A"); self.git("commit", "-qm", "base")
        r = tasks.add("S1", "fitur", self.repo, ["src/**"], acceptance=f"test -f {self.repo}/src/a.py")
        self.assertTrue(r["ok"], r)
        self.gen = tasks.get("S1") and commands._lease(store.shared_conn(), "S1")["gen"]

    def commit(self, path, text):
        full = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, "w").write(text)
        self.git("add", "-A"); self.git("commit", "-qm", f"ubah {path}\n\nWD-Lease: S1/{self.gen}")

    def test_out_of_scope_write_via_any_channel_is_rejected(self):
        self.commit("src/a.py", "b\n")
        self.commit("docs/luar.md", "ditulis lewat ssh, tidak terlihat hook\n")
        r = tasks.done("S1")
        self.assertFalse(r["ok"])
        self.assertTrue(any("di luar scope: docs/luar.md" in x for x in r["reasons"]), r)
        self.assertEqual(tasks.get("S1")["status"], "RESULT")

    def test_in_scope_commit_passes(self):
        self.commit("src/a.py", "b\n")
        r = tasks.done("S1")
        self.assertTrue(r["ok"], r)


class TestRemoteProcessMatch(unittest.TestCase):
    """Regresi install di VM owner: `pgrep -f /wt` menangkap thread kernel `[napi/wt0-0]` -> karantina palsu."""

    def test_only_whole_path_matches(self):
        import subprocess
        ps = [subprocess.Popen(["bash", "-c", f'exec -a "{n}" sleep 20']) for n in
              ("[napi/wt0-0]", "x/wt0-0", "/wtx/y")]
        real = subprocess.Popen(["bash", "-c", 'exec -a "worker /wt/src/a.py" sleep 20'])
        try:
            time.sleep(0.5)
            found = tasks.remote_processes("/wt")
            self.assertTrue(any(str(real.pid) == f.split()[0] for f in found), found)
            for p in ps:
                self.assertFalse(any(str(p.pid) == f.split()[0] for f in found), found)
        finally:
            for p in ps + [real]:
                p.kill()
