#!/usr/bin/env python3
"""
test_delivery_recovery.py - Unit tests for delivery recovery, ledger resilience,
and fail-closed invariants in da_run.py.
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
import urllib.error

SCRIPTS_DIR = Path(__file__).parent.resolve()
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import da_run
import pending_checkin


class TestDeliveryRecovery(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.state_dir = Path(self.temp_dir.name)
        self.env_patcher = patch.dict(
            os.environ,
            {
                "DA_STATE_DIR": str(self.state_dir),
                "TELEGRAM_BOT_TOKEN": "mock-tg-token-12345",
                "NOTION_API_TOKEN": "mock-notion-token-12345",
                "DA_CHAT_ID": "-1004421355449",
                "DA_THREAD_MORNING": "6",
                "DA_THREAD_EVENING": "5",
                "DA_OWNER_USER_ID": "931592129",
            },
        )
        self.env_patcher.start()

    def tearDown(self):
        self.env_patcher.stop()
        self.temp_dir.cleanup()

    def test_corrupt_ledger_blocks_two_main_runs(self):
        """Corrupt ledger must block consecutive runs and remain uncorrupted/unwiped."""
        ledger_path = self.state_dir / da_run.LEDGER_FILE
        corrupt_content = "{ malformed json: not valid"
        with open(ledger_path, "w", encoding="utf-8") as f:
            f.write(corrupt_content)

        # Run 1: morning delivery
        with patch.object(sys, "argv", ["da_run.py", "morning", "--date", "2026-10-26"]):
            with patch("da_run.build_message", return_value=("Morning briefing text", ["t-1"])):
                with patch("da_run.send_telegram_message") as mock_send:
                    code1 = da_run.main()

        self.assertEqual(code1, 1, "First run should exit 1 on corrupt ledger")
        self.assertEqual(mock_send.call_count, 0, "No messages should be sent")

        # Verify corrupt file content was not overwritten or removed
        with open(ledger_path, "r", encoding="utf-8") as f:
            self.assertEqual(f.read(), corrupt_content, "Corrupt ledger content must be preserved")

        # Run 2: second run (evening delivery)
        with patch.object(sys, "argv", ["da_run.py", "evening", "--date", "2026-10-26"]):
            with patch("da_run.build_message", return_value=("Evening review text", ["t-1"])):
                with patch("da_run.send_telegram_message") as mock_send:
                    code2 = da_run.main()

        self.assertEqual(code2, 1, "Second run should also exit 1 on corrupt ledger")
        self.assertEqual(mock_send.call_count, 0, "Second run must not send messages")

        with open(ledger_path, "r", encoding="utf-8") as f:
            self.assertEqual(f.read(), corrupt_content, "Corrupt ledger content must still be intact")

    def test_partial_chunks_then_http400_returns_ambiguous_no_rerun(self):
        """Partial chunk delivery followed by HTTP 400 yields ambiguous and blocks rerun."""
        # 1. Test unit behavior of send_telegram_message directly
        long_text = "line\n" * 1500  # Will be chunked into multiple messages
        chunks = da_run.chunk_message(long_text)
        self.assertGreater(len(chunks), 1, "Should split into multiple chunks")

        call_count = 0

        def fake_urlopen(req, timeout=None):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                # First chunk succeeds
                resp = MagicMock()
                resp.read.return_value = json.dumps({
                    "ok": True,
                    "result": {
                        "message_id": 5551,
                        "message_thread_id": 6,
                    },
                }).encode("utf-8")
                resp.__enter__.return_value = resp
                return resp
            # Second chunk fails with HTTP 400
            fp = MagicMock()
            fp.read.return_value = b'{"ok":false,"error_code":400,"description":"Bad Request"}'
            raise urllib.error.HTTPError("https://api.telegram.org", 400, "Bad Request", {}, fp)

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            status, msg_ids = da_run.send_telegram_message(
                token="test-tok",
                chat_id="-1004421355449",
                thread_id=6,
                text=long_text,
                api_base="https://api.telegram.org",
            )

        self.assertEqual(status, "ambiguous", "Partial chunk success then 400 must return ambiguous")
        self.assertEqual(msg_ids, [5551], "Message IDs sent before failure must be preserved")

        # 2. Test integration via main(): initial run produces ambiguous ledger, rerun is blocked
        with patch.object(sys, "argv", ["da_run.py", "morning", "--date", "2026-10-26"]):
            with patch("da_run.build_message", return_value=(long_text, ["t-1", "t-2"])):
                with patch("da_run.send_telegram_message", return_value=("ambiguous", [5551])) as mock_send:
                    code1 = da_run.main()

        self.assertEqual(code1, 2, "Main should exit 2 on ambiguous delivery")
        self.assertEqual(mock_send.call_count, 1)

        # Verify ledger has recorded ambiguous status
        ledger_path = self.state_dir / da_run.LEDGER_FILE
        ledger = da_run.read_ledger(ledger_path)
        ledger_key = da_run.make_ledger_key("2026-10-26", "morning", "-1004421355449", 6)
        self.assertIn(ledger_key, ledger)
        self.assertEqual(ledger[ledger_key]["status"], "ambiguous")
        self.assertEqual(ledger[ledger_key]["message_ids"], [5551])

        # Rerun without --force must not send and must exit 2
        with patch.object(sys, "argv", ["da_run.py", "morning", "--date", "2026-10-26"]):
            with patch("da_run.build_message", return_value=(long_text, ["t-1", "t-2"])):
                with patch("da_run.send_telegram_message") as mock_send_rerun:
                    code2 = da_run.main()

        self.assertEqual(code2, 2, "Rerun on ambiguous status should exit 2")
        self.assertEqual(mock_send_rerun.call_count, 0, "Rerun must not attempt to send")

    def test_global_cross_mode_ledger_retains_both_keys(self):
        """Ledger must retain both morning and evening entries across executions."""
        date_str = "2026-10-26"

        # Morning run
        with patch.object(sys, "argv", ["da_run.py", "morning", "--date", date_str]):
            with patch("da_run.build_message", return_value=("Morning text", ["task-m1"])):
                with patch("da_run.send_telegram_message", return_value=("sent", [1001])):
                    code_morning = da_run.main()

        self.assertEqual(code_morning, 0, "Morning run should succeed")

        # Evening run
        with patch.object(sys, "argv", ["da_run.py", "evening", "--date", date_str]):
            with patch("da_run.build_message", return_value=("Evening text", ["task-e1"])):
                with patch("da_run.send_telegram_message", return_value=("sent", [1002])):
                    code_evening = da_run.main()

        self.assertEqual(code_evening, 0, "Evening run should succeed")

        # Verify both keys exist in ledger.json
        ledger_path = self.state_dir / da_run.LEDGER_FILE
        ledger = da_run.read_ledger(ledger_path)

        morning_key = da_run.make_ledger_key(date_str, "morning", "-1004421355449", 6)
        evening_key = da_run.make_ledger_key(date_str, "evening", "-1004421355449", 5)

        self.assertIn(morning_key, ledger, "Morning key must be retained in ledger")
        self.assertIn(evening_key, ledger, "Evening key must be retained in ledger")
        self.assertEqual(ledger[morning_key]["status"], "sent")
        self.assertEqual(ledger[evening_key]["status"], "sent")
        self.assertEqual(ledger[morning_key]["message_ids"], [1001])
        self.assertEqual(ledger[evening_key]["message_ids"], [1002])

    def test_writeahead_record_exists_during_send_callback(self):
        """Ledger must hold ambiguous writeahead record DURING send; exception leaves rerun blocked."""
        date_str = "2026-10-26"
        ledger_path = self.state_dir / da_run.LEDGER_FILE
        ledger_key = da_run.make_ledger_key(date_str, "morning", "-1004421355449", 6)

        inspected_state_during_send = {}

        def send_callback_simulate_kill(*args, **kwargs):
            # Check state of ledger while send is in progress
            current_ledger = da_run.read_ledger(ledger_path)
            if ledger_key in current_ledger:
                inspected_state_during_send.update(current_ledger[ledger_key])
            # Simulate sudden process crash / unhandled kill exception
            raise KeyboardInterrupt("Simulated SIGINT / SIGKILL during transmission")

        with patch.object(sys, "argv", ["da_run.py", "morning", "--date", date_str]):
            with patch("da_run.build_message", return_value=("Morning text", ["task-wa-1"])):
                with patch("da_run.send_telegram_message", side_effect=send_callback_simulate_kill):
                    with self.assertRaises(KeyboardInterrupt):
                        da_run.main()

        # Verify that writeahead state existed DURING send
        self.assertEqual(
            inspected_state_during_send.get("status"),
            "ambiguous",
            "Writeahead status in ledger must be 'ambiguous' during send call",
        )
        self.assertEqual(
            inspected_state_during_send.get("task_ids"),
            ["task-wa-1"],
            "Writeahead task_ids must be recorded during send call",
        )

        # Verify ledger on disk still has ambiguous status after the crash
        saved_ledger = da_run.read_ledger(ledger_path)
        self.assertIn(ledger_key, saved_ledger)
        self.assertEqual(saved_ledger[ledger_key]["status"], "ambiguous")

        # Verify subsequent rerun without --force is blocked with exit code 2
        with patch.object(sys, "argv", ["da_run.py", "morning", "--date", date_str]):
            with patch("da_run.build_message", return_value=("Morning text", ["task-wa-1"])):
                with patch("da_run.send_telegram_message") as mock_send_rerun:
                    rerun_code = da_run.main()

        self.assertEqual(rerun_code, 2, "Rerun after crash must be blocked by ambiguous writeahead")
        self.assertEqual(mock_send_rerun.call_count, 0, "No delivery attempted on rerun")

    def test_sent_evening_ledger_with_missing_pending_creates_pending_no_resend(self):
        """Evening ledger marked 'sent' but missing pending record repairs pending without resend."""
        date_str = "2026-10-26"
        ledger_path = self.state_dir / da_run.LEDGER_FILE
        evening_key = da_run.make_ledger_key(date_str, "evening", "-1004421355449", 5)

        # Pre-seed ledger with 'sent' evening delivery
        initial_ledger = {
            evening_key: {
                "status": "sent",
                "message_ids": [777],
                "attempts": 1,
                "task_ids": ["task-repair-1", "task-repair-2"],
                "updated_at": "2026-10-26T19:00:00+00:00",
            }
        }
        da_run.write_ledger_atomic(ledger_path, initial_ledger)

        # Ensure pending-checkin.json is empty / does not contain this item
        pending_items = pending_checkin.list_pending(status=None)
        self.assertEqual(len(pending_items), 0, "Pending items should be empty before run")

        # Invoke evening main()
        with patch.object(sys, "argv", ["da_run.py", "evening", "--date", date_str]):
            with patch("da_run.build_message") as mock_build:
                with patch("da_run.send_telegram_message") as mock_send:
                    code = da_run.main()

        self.assertEqual(code, 0, "Idempotent evening run with repair should exit 0")
        self.assertEqual(mock_send.call_count, 0, "Must not resend Telegram message")
        self.assertEqual(mock_build.call_count, 0, "Must not rebuild message from Notion")

        # Verify pending check-in item was created
        created_items = pending_checkin.list_pending(status=None)
        self.assertEqual(len(created_items), 1, "Exactly one pending item should be repaired")

        repaired = created_items[0]
        self.assertEqual(repaired["id"], f"{date_str}-evening-5")
        self.assertEqual(repaired["date"], date_str)
        self.assertEqual(repaired["status"], "open")
        self.assertEqual(str(repaired["thread_id"]), "5")
        self.assertEqual(str(repaired["chat_id"]), "-1004421355449")
        self.assertEqual(repaired["task_ids"], ["task-repair-1", "task-repair-2"])
        self.assertEqual(repaired["message_ids"], [777])


if __name__ == "__main__":
    unittest.main(verbosity=2)
