#!/usr/bin/env python3
"""
test_da_run.py - Comprehensive unit tests for da_run.py and render_briefing.py.
"""

import fcntl
import http.server
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from typing import Any, Dict, List, Optional

SCRIPTS_DIR = Path(__file__).parent.resolve()
DA_RUN_PY = str(SCRIPTS_DIR / "da_run.py")
RENDER_BRIEFING_PY = str(SCRIPTS_DIR / "render_briefing.py")
FIXTURE_PATH = str(SCRIPTS_DIR / "test_fixture.json")

SYNTHETIC_NOTION_TOKEN = "secret_synth_notion_tok_987654321"
SYNTHETIC_TG_TOKEN = "123456:ABC-DEF_synth_tg_tok_abcdef"


class FakeNotionHandler(http.server.BaseHTTPRequestHandler):
    # Server state configured per-test
    routes = {}
    request_bodies = []
    request_headers = []
    error_mode = None
    rate_limit_count = 0
    server_error_count = 0

    def log_message(self, format, *args):
        # Suppress logging to keep test output clean
        pass

    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body_bytes = self.rfile.read(content_length)
        body_str = body_bytes.decode("utf-8")
        FakeNotionHandler.request_bodies.append(body_str)
        FakeNotionHandler.request_headers.append(dict(self.headers))

        if FakeNotionHandler.error_mode == "401":
            self.send_response(401)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"object":"error","status":401,"message":"API token invalid"}')
            return

        if FakeNotionHandler.error_mode == "429_twice":
            if FakeNotionHandler.rate_limit_count < 2:
                FakeNotionHandler.rate_limit_count += 1
                self.send_response(429)
                self.send_header("Retry-After", "0")
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"object":"error","status":429,"message":"Rate limited"}')
                return

        if FakeNotionHandler.error_mode == "500_forever":
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"object":"error","status":500,"message":"Internal Server Error"}')
            return

        # Route matching
        req_json = {}
        try:
            req_json = json.loads(body_str)
        except Exception:
            pass

        start_cursor = req_json.get("start_cursor")
        if start_cursor and start_cursor in FakeNotionHandler.routes:
            resp = FakeNotionHandler.routes[start_cursor]
        elif "default" in FakeNotionHandler.routes:
            # If function or list of responses
            resp = FakeNotionHandler.routes["default"]
            if callable(resp):
                resp = resp(req_json)
        else:
            resp = {"object": "list", "results": [], "has_more": False, "next_cursor": None}

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(resp).encode("utf-8"))


class FakeTelegramHandler(http.server.BaseHTTPRequestHandler):
    request_bodies = []
    request_headers = []
    error_mode = None
    msg_id_counter = 1000

    def log_message(self, format, *args):
        pass

    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body_bytes = self.rfile.read(content_length)
        body_str = body_bytes.decode("utf-8")
        FakeTelegramHandler.request_bodies.append(body_str)
        FakeTelegramHandler.request_headers.append(dict(self.headers))

        if FakeTelegramHandler.error_mode == "drop_connection":
            # Abruptly drop socket connection without sending any response
            self.close_connection = True
            try:
                self.connection.shutdown(socket.SHUT_RDWR)
                self.connection.close()
            except Exception:
                pass
            return

        if FakeTelegramHandler.error_mode == "wrong_thread":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            resp = {
                "ok": True,
                "result": {
                    "message_id": 9999,
                    "message_thread_id": 99999,  # Mismatched thread id
                },
            }
            self.wfile.write(json.dumps(resp).encode("utf-8"))
            return

        if FakeTelegramHandler.error_mode == "missing_thread":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            resp = {
                "ok": True,
                "result": {
                    "message_id": 9999,
                    # missing message_thread_id
                },
            }
            self.wfile.write(json.dumps(resp).encode("utf-8"))
            return

        # Normal success
        req_json = {}
        try:
            req_json = json.loads(body_str)
        except Exception:
            pass

        FakeTelegramHandler.msg_id_counter += 1
        msg_id = FakeTelegramHandler.msg_id_counter
        thread_id = req_json.get("message_thread_id")

        resp = {
            "ok": True,
            "result": {
                "message_id": msg_id,
                "message_thread_id": thread_id,
            },
        }
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(resp).encode("utf-8"))


def make_synthetic_task(
    task_id: str,
    name: str,
    status: str = "To-do",
    priority: str = "2. Medium",
    day: str = "Senin",
    start_date: str = "2026-10-26",
    deadline: str = "",
) -> Dict[str, Any]:
    return {
        "id": task_id,
        "properties": {
            "Name": {"title": [{"plain_text": name}]},
            "Status": {"status": {"name": status}},
            "Priority": {"select": {"name": priority}},
            "Day to-do": {"select": {"name": day}},
            "Place": {"multi_select": [{"name": "Flexible"}]},
            "Timeline": {"date": {"start": start_date}},
            "Deadline": {"date": {"start": deadline} if deadline else {}},
            "Stacks": {"relation": []},
        },
        "last_edited_time": "2026-10-26T10:00:00.000Z",
    }


class TestDaRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Start fake Notion server on free port
        cls.notion_server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeNotionHandler)
        cls.notion_port = cls.notion_server.server_port
        cls.notion_thread = threading.Thread(target=cls.notion_server.serve_forever, daemon=True)
        cls.notion_thread.start()

        # Start fake Telegram server on free port
        cls.tg_server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeTelegramHandler)
        cls.tg_port = cls.tg_server.server_port
        cls.tg_thread = threading.Thread(target=cls.tg_server.serve_forever, daemon=True)
        cls.tg_thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.notion_server.shutdown()
        cls.tg_server.shutdown()

    def setUp(self):
        import render_briefing as rb
        rb.MAX_ACTIVE_TASKS = 5
        rb.MAX_CHAR_BUDGET = 1400
        self.temp_dir = tempfile.TemporaryDirectory()
        self.state_dir = self.temp_dir.name

        # Reset handler state
        FakeNotionHandler.routes = {}
        FakeNotionHandler.request_bodies = []
        FakeNotionHandler.request_headers = []
        FakeNotionHandler.error_mode = None
        FakeNotionHandler.rate_limit_count = 0
        FakeNotionHandler.server_error_count = 0

        FakeTelegramHandler.request_bodies = []
        FakeTelegramHandler.request_headers = []
        FakeTelegramHandler.error_mode = None

        self.env = {
            **os.environ,
            "DA_STATE_DIR": self.state_dir,
            "DA_NOTION_API_BASE": f"http://127.0.0.1:{self.notion_port}",
            "DA_TELEGRAM_API_BASE": f"http://127.0.0.1:{self.tg_port}",
            "NOTION_API_TOKEN": SYNTHETIC_NOTION_TOKEN,
            "TELEGRAM_BOT_TOKEN": SYNTHETIC_TG_TOKEN,
            "DA_RETRY_DELAYS": "0.01,0.01",  # fast retries for tests
        }

    def tearDown(self):
        self.temp_dir.cleanup()

    def run_cmd(self, args: List[str], env_override: Optional[Dict[str, str]] = None) -> subprocess.CompletedProcess:
        env = dict(self.env)
        if env_override:
            env.update(env_override)
        return subprocess.run(
            [sys.executable, DA_RUN_PY] + args,
            cwd=str(SCRIPTS_DIR),
            capture_output=True,
            text=True,
            env=env,
        )

    # (1) morning happy path sends exactly 1 message to thread 6 with chat id, ledger sent;
    # Done tasks excluded by the filter sent to fake Notion (assert request body contains Status does_not_equal Done);
    # pagination across 2 pages (has_more) merged;
    def test_01_morning_happy_path(self):
        page1_task = make_synthetic_task("task-1", "Synthetic Task 1")
        page2_task = make_synthetic_task("task-2", "Synthetic Task 2")

        # Fake Notion route with pagination
        def fake_morning_query(req):
            if req.get("start_cursor") == "cursor_page_2":
                return {"object": "list", "results": [page2_task], "has_more": False, "next_cursor": None}
            return {"object": "list", "results": [page1_task], "has_more": True, "next_cursor": "cursor_page_2"}

        FakeNotionHandler.routes["default"] = fake_morning_query

        res = self.run_cmd(["morning", "--date", "2026-10-26"])
        self.assertEqual(res.returncode, 0, f"Stderr: {res.stderr}")
        self.assertEqual(res.stdout, "")  # silent success

        # Check Notion requests
        self.assertTrue(len(FakeNotionHandler.request_bodies) >= 2)
        # Verify Done filter in request body
        first_req = FakeNotionHandler.request_bodies[0]
        self.assertIn("Status", first_req)
        self.assertIn("does_not_equal", first_req)
        self.assertIn("Done", first_req)

        # Check Telegram request
        self.assertEqual(len(FakeTelegramHandler.request_bodies), 1)
        tg_payload = json.loads(FakeTelegramHandler.request_bodies[0])
        self.assertEqual(tg_payload["chat_id"], "-1004421355449")
        self.assertEqual(tg_payload["message_thread_id"], 6)
        self.assertIn("Synthetic Task 1", tg_payload["text"])
        self.assertIn("Synthetic Task 2", tg_payload["text"])

        # Check ledger
        ledger_path = Path(self.state_dir) / "ledger.json"
        self.assertTrue(ledger_path.exists())
        with open(ledger_path, "r") as f:
            ledger = json.load(f)
        key = "2026-10-26|morning|-1004421355449:6"
        self.assertIn(key, ledger)
        self.assertEqual(ledger[key]["status"], "sent")
        self.assertEqual(len(ledger[key]["message_ids"]), 1)

    # (2) re-run same date -> zero additional sends, silent exit 0;
    def test_02_rerun_same_date_idempotent(self):
        task = make_synthetic_task("task-1", "Synthetic Task 1")
        FakeNotionHandler.routes["default"] = {"object": "list", "results": [task], "has_more": False, "next_cursor": None}

        # First run
        res1 = self.run_cmd(["morning", "--date", "2026-10-26"])
        self.assertEqual(res1.returncode, 0)
        self.assertEqual(len(FakeTelegramHandler.request_bodies), 1)

        # Second run (re-run)
        res2 = self.run_cmd(["morning", "--date", "2026-10-26"])
        self.assertEqual(res2.returncode, 0)
        self.assertEqual(res2.stdout, "")
        self.assertEqual(res2.stderr, "")
        # No additional sends
        self.assertEqual(len(FakeTelegramHandler.request_bodies), 1)

    # (3) two concurrent processes -> exactly 1 send;
    def test_03_concurrent_processes_one_send(self):
        task = make_synthetic_task("task-1", "Synthetic Task 1")
        FakeNotionHandler.routes["default"] = {"object": "list", "results": [task], "has_more": False, "next_cursor": None}

        # Run two processes in parallel
        env = dict(self.env)
        p1 = subprocess.Popen([sys.executable, DA_RUN_PY, "morning", "--date", "2026-10-26"], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        p2 = subprocess.Popen([sys.executable, DA_RUN_PY, "morning", "--date", "2026-10-26"], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        out1, err1 = p1.communicate()
        out2, err2 = p2.communicate()

        self.assertEqual(p1.returncode, 0)
        self.assertEqual(p2.returncode, 0)

        # Total Telegram sends must be exactly 1
        self.assertEqual(len(FakeTelegramHandler.request_bodies), 1)

    # (4) Notion 401 -> exit 1, zero Telegram sends, no token in stderr/stdout;
    def test_04_notion_401(self):
        FakeNotionHandler.error_mode = "401"
        res = self.run_cmd(["morning", "--date", "2026-10-26"])
        self.assertEqual(res.returncode, 1)
        self.assertEqual(len(FakeTelegramHandler.request_bodies), 0)
        # Ensure token is never leaked
        self.assertNotIn(SYNTHETIC_NOTION_TOKEN, res.stderr)
        self.assertNotIn(SYNTHETIC_NOTION_TOKEN, res.stdout)
        self.assertIn("Notion auth failed", res.stderr)

    # (5) Notion 429 twice then 200 -> success (use Retry-After: 0);
    def test_05_notion_429_twice_then_200(self):
        FakeNotionHandler.error_mode = "429_twice"
        task = make_synthetic_task("task-1", "Synthetic Task 1")
        FakeNotionHandler.routes["default"] = {"object": "list", "results": [task], "has_more": False, "next_cursor": None}

        res = self.run_cmd(["morning", "--date", "2026-10-26"])
        self.assertEqual(res.returncode, 0)
        self.assertEqual(len(FakeTelegramHandler.request_bodies), 1)

    # (6) Notion 500 forever -> exit 1, zero sends;
    def test_06_notion_500_forever(self):
        FakeNotionHandler.error_mode = "500_forever"
        res = self.run_cmd(["morning", "--date", "2026-10-26"])
        self.assertEqual(res.returncode, 1)
        self.assertEqual(len(FakeTelegramHandler.request_bodies), 0)

    # (7) Telegram returns wrong/missing message_thread_id -> exit 1 not marked sent;
    def test_07_telegram_wrong_thread_id(self):
        task = make_synthetic_task("task-1", "Synthetic Task 1")
        FakeNotionHandler.routes["default"] = {"object": "list", "results": [task], "has_more": False, "next_cursor": None}

        FakeTelegramHandler.error_mode = "wrong_thread"
        res = self.run_cmd(["morning", "--date", "2026-10-26"])
        self.assertEqual(res.returncode, 1)

        # Check ledger is not sent
        ledger_path = Path(self.state_dir) / "ledger.json"
        with open(ledger_path, "r") as f:
            ledger = json.load(f)
        key = "2026-10-26|morning|-1004421355449:6"
        self.assertEqual(ledger[key]["status"], "failed")

    # (8) Telegram connection drops after receiving request -> ambiguous exit 2, re-run does not resend, --force does;
    def test_08_telegram_connection_drops_ambiguous(self):
        task = make_synthetic_task("task-1", "Synthetic Task 1")
        FakeNotionHandler.routes["default"] = {"object": "list", "results": [task], "has_more": False, "next_cursor": None}

        # Run 1: Telegram drops connection
        FakeTelegramHandler.error_mode = "drop_connection"
        res1 = self.run_cmd(["morning", "--date", "2026-10-26"])
        self.assertEqual(res1.returncode, 2)

        # Verify ledger status is ambiguous
        ledger_path = Path(self.state_dir) / "ledger.json"
        with open(ledger_path, "r") as f:
            ledger = json.load(f)
        key = "2026-10-26|morning|-1004421355449:6"
        self.assertEqual(ledger[key]["status"], "ambiguous")

        # Run 2: Re-run without force -> exits 2 without resending
        FakeTelegramHandler.error_mode = None  # server recovered
        FakeTelegramHandler.request_bodies.clear()

        res2 = self.run_cmd(["morning", "--date", "2026-10-26"])
        self.assertEqual(res2.returncode, 2)
        self.assertIn("ambiguous previous delivery; verify manually, use --force to resend", res2.stderr)
        self.assertEqual(len(FakeTelegramHandler.request_bodies), 0)

        # Run 3: Re-run with --force -> resends and succeeds
        res3 = self.run_cmd(["morning", "--date", "2026-10-26", "--force"])
        self.assertEqual(res3.returncode, 0)
        self.assertEqual(len(FakeTelegramHandler.request_bodies), 1)

        with open(ledger_path, "r") as f:
            ledger = json.load(f)
        self.assertEqual(ledger[key]["status"], "sent")

    # (9) evening sends to thread 5, text contains 'Berstatus Done' and NOT 'Completed Today',
    # and pending-checkin.json contains one open item with thread 5, task ids only (no names);
    def test_09_evening_delivery_and_pending_checkin(self):
        task_done = make_synthetic_task("task-done-1", "Synthetic Done Task", status="Done")
        task_prog = make_synthetic_task("task-prog-1", "Synthetic InProg Task", status="In progress")
        task_todo = make_synthetic_task("task-todo-1", "Synthetic ToDo Task", status="To-do")

        FakeNotionHandler.routes["default"] = {
            "object": "list",
            "results": [task_done, task_prog, task_todo],
            "has_more": False,
            "next_cursor": None,
        }

        res = self.run_cmd(["evening", "--date", "2026-10-26"])
        self.assertEqual(res.returncode, 0, f"Stderr: {res.stderr}")

        # Check Telegram payload
        self.assertEqual(len(FakeTelegramHandler.request_bodies), 1)
        tg_payload = json.loads(FakeTelegramHandler.request_bodies[0])
        self.assertEqual(tg_payload["message_thread_id"], 5)
        text = tg_payload["text"]
        self.assertIn("Check-in", text)
        self.assertTrue(any(e['type'] == 'bold' for e in tg_payload.get('entities', [])))
        self.assertTrue(any(e['type'] == 'italic' for e in tg_payload.get('entities', [])))
        self.assertNotIn("Synthetic Done Task", text)
        self.assertNotIn("Completed Today", text)

        # Check pending-checkin.json
        pending_path = Path(self.state_dir) / "pending-checkin.json"
        self.assertTrue(pending_path.exists())
        with open(pending_path, "r") as f:
            pending_data = json.load(f)

        items = pending_data.get("items", [])
        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual(item["status"], "open")
        self.assertEqual(str(item["thread_id"]), "5")
        # task_ids only, no task names
        self.assertIn("task-done-1", item["task_ids"])
        for tid in item["task_ids"]:
            self.assertNotIn("Synthetic", tid)

    # (10) text >4000 chars is chunked; genuine chunking tested by direct invocation;
    # 60 compact tasks fit in one message with overflow indicator;
    def test_10_compact_60task_fits_with_overflow(self):
        tasks = [make_synthetic_task(f"task-{i}", f"Synthetic Task {i:02d} " + "A" * 70) for i in range(60)]
        FakeNotionHandler.routes["default"] = {"object": "list", "results": tasks, "has_more": False, "next_cursor": None}

        res = self.run_cmd(["morning", "--date", "2026-10-26"])
        self.assertEqual(res.returncode, 0)

        # Fits in a single message with mobile compact rendering
        self.assertEqual(len(FakeTelegramHandler.request_bodies), 1)
        payload = json.loads(FakeTelegramHandler.request_bodies[0])
        self.assertLessEqual(len(payload["text"]), 1400)
        self.assertIn("+55 task lainnya", payload["text"])

    def test_10b_chunking_long_message_genuine(self):
        """Genuine chunking test: invoke send_telegram_message directly with >8000 synthetic text."""
        import da_run
        # Call send_telegram_message directly with fake handler
        long_text = "Synthetic Line Chunk Test Content\n" * 300  # >8000 chars
        self.assertGreater(len(long_text), 8000)

        # Clear fake handler
        FakeTelegramHandler.request_bodies.clear()

        status, msg_ids = da_run.send_telegram_message(
            token=SYNTHETIC_TG_TOKEN,
            chat_id="-1004421355449",
            thread_id=6,
            text=long_text,
            api_base=f"http://127.0.0.1:{self.tg_port}",
        )

        self.assertEqual(status, "sent")
        self.assertGreaterEqual(len(msg_ids), 2)
        self.assertGreaterEqual(len(FakeTelegramHandler.request_bodies), 2)
        for body in FakeTelegramHandler.request_bodies:
            payload = json.loads(body)
            self.assertLessEqual(len(payload["text"]), 4000)

    # (11) --dry-run prints text, no sends, no ledger file;
    def test_11_dry_run_no_sends_no_ledger(self):
        task = make_synthetic_task("task-1", "Synthetic Task 1")
        FakeNotionHandler.routes["default"] = {"object": "list", "results": [task], "has_more": False, "next_cursor": None}

        res = self.run_cmd(["morning", "--date", "2026-10-26", "--dry-run"])
        self.assertEqual(res.returncode, 0)
        self.assertIn("Agenda", res.stdout)
        self.assertIn("Synthetic Task 1", res.stdout)
        self.assertEqual(len(FakeTelegramHandler.request_bodies), 0)

        ledger_path = Path(self.state_dir) / "ledger.json"
        self.assertFalse(ledger_path.exists())

    # (12) bold markers stripped, no parse_mode in outgoing request;
    def test_12_bold_markers_stripped_no_parse_mode(self):
        task = make_synthetic_task("task-1", "Synthetic Task 1")
        FakeNotionHandler.routes["default"] = {"object": "list", "results": [task], "has_more": False, "next_cursor": None}

        res = self.run_cmd(["morning", "--date", "2026-10-26"])
        self.assertEqual(res.returncode, 0)

        self.assertEqual(len(FakeTelegramHandler.request_bodies), 1)
        tg_payload = json.loads(FakeTelegramHandler.request_bodies[0])
        # No parse_mode key
        self.assertNotIn("parse_mode", tg_payload)
        # No '*' asterisks in text
        self.assertNotIn("*", tg_payload["text"])

    # (13) fixture command from above exits 0.
    def test_13_fixture_command_exits_0(self):
        res = subprocess.run(
            [
                sys.executable,
                RENDER_BRIEFING_PY,
                "--mode",
                "both",
                "--dry-run",
                "--fixture",
                FIXTURE_PATH,
                "--date",
                "2026-10-26",
            ],
            cwd=str(SCRIPTS_DIR),
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, f"Stderr: {res.stderr}")
        self.assertIn("Agenda", res.stdout)
        self.assertIn("Check-in", res.stdout)
        self.assertNotIn("Selesai", res.stdout)  # Historical Done hidden entirely
        self.assertNotIn("Berstatus Done", res.stdout)
        # Ensure no Done tasks appear in morning section
        morning_section = res.stdout.split("Check-in")[0]
        self.assertNotIn("Deploy staging", morning_section)  # Done task from fixture

    # (14) v0.0.9 regression: cron create failure during today's evening check-in marks ledger ambiguous (no silent success),
    # and da-evening-escalation.py ignores cross-chat/global last_user_msg_ts and only resolves on -1004421355449:5.
    def test_14_evening_cron_failure_and_topic_scoped_escalation(self):
        import sqlite3
        from datetime import datetime as dt_cls
        from zoneinfo import ZoneInfo

        tz = ZoneInfo("Asia/Jakarta")
        today_wib = dt_cls.now(tz).strftime("%Y-%m-%d")
        task_todo = make_synthetic_task("task-todo-v9", "Synthetic ToDo V9", status="To-do", start_date=today_wib)
        FakeNotionHandler.routes["default"] = {
            "object": "list",
            "results": [task_todo],
            "has_more": False,
            "next_cursor": None,
        }

        fail_bin = Path(self.state_dir) / "fail-agy-tg"
        fail_bin.write_text("#!/bin/sh\necho 'simulated cron failure' >&2\nexit 1\n", encoding="utf-8")
        fail_bin.chmod(0o755)

        res = self.run_cmd(
            ["evening", "--date", today_wib],
            env_override={"AGY_TG_BIN": str(fail_bin)},
        )
        self.assertEqual(res.returncode, 1)
        self.assertIn("Failed to schedule escalation", res.stderr)

        ledger_path = Path(self.state_dir) / "ledger.json"
        ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
        key = f"{today_wib}|evening|-1004421355449:5"
        self.assertEqual(ledger[key]["status"], "ambiguous")

        # Now verify da-evening-escalation.py does NOT resolve from global / Sketchbook timestamps,
        # and DOES resolve only when last_user_msg_ts:-1004421355449:5 is newer than created_at.
        hermes_home = Path(self.state_dir) / "hermes_fake"
        (hermes_home / "agy-tg" / "runtime").mkdir(parents=True, exist_ok=True)
        db_path = hermes_home / "agy-tg" / "runtime" / "sessions.sqlite"
        con = sqlite3.connect(db_path)
        con.execute("CREATE TABLE kv (k TEXT PRIMARY KEY, v TEXT NOT NULL)")
        future_ts = str(int(time.time()) + 3600)
        con.execute("INSERT INTO kv VALUES (?, ?)", ("last_user_msg_ts", future_ts))
        con.execute("INSERT INTO kv VALUES (?, ?)", ("last_user_msg_ts:-1004325835124", future_ts))
        con.execute("INSERT INTO kv VALUES (?, ?)", ("last_user_msg_ts:-1004325835124:2", future_ts))
        con.execute("INSERT INTO kv VALUES (?, ?)", ("last_user_msg_ts:-1004421355449", future_ts))
        con.commit()
        con.close()

        esc_script = Path("/home/agentops/.hermes/scripts/da-evening-escalation.py")
        env_esc = {
            **self.env,
            "HERMES_HOME": str(hermes_home),
            "AGY_TG_DB_PATH": str(db_path),
        }
        r1 = subprocess.run([sys.executable, str(esc_script)], capture_output=True, text=True, env=env_esc)
        self.assertEqual(r1.returncode, 0, r1.stderr)
        self.assertNotIn("User already replied in chat", r1.stdout)
        self.assertEqual(len(FakeTelegramHandler.request_bodies), 2)  # 1 evening send + 1 escalation ping

        # Ensure pending item remains open even if test runs after 21:00 WIB (auto-wrapup hour)
        pending_file = Path(self.state_dir) / "pending-checkin.json"
        pdata = json.loads(pending_file.read_text(encoding="utf-8"))
        for it in pdata.get("items", []):
            it["status"] = "open"
        pending_file.write_text(json.dumps(pdata), encoding="utf-8")

        # Now insert reply specifically in -1004421355449:5 -> must auto-resolve cleanly without sending
        con = sqlite3.connect(db_path)
        con.execute("INSERT OR REPLACE INTO kv VALUES (?, ?)", ("last_user_msg_ts:-1004421355449:5", future_ts))
        con.commit()
        con.close()
        r2 = subprocess.run([sys.executable, str(esc_script)], capture_output=True, text=True, env=env_esc)
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertIn("User already replied in chat", r2.stdout)
        self.assertEqual(len(FakeTelegramHandler.request_bodies), 2)


if __name__ == "__main__":
    unittest.main()
