import argparse
import json
import tempfile
import unittest
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))
from unittest.mock import patch
from zoneinfo import ZoneInfo

import task_reminders as reminders

TZ = ZoneInfo("Asia/Jakarta")


def page(task_id, timeline, deadline, status="To-do"):
    return {"id": task_id, "properties": {
        "Name": {"title": [{"plain_text": task_id}]},
        "Status": {"status": {"name": status}},
        "Timeline": {"date": {"start": timeline} if timeline else {}},
        "Deadline": {"date": {"start": deadline} if deadline else {}},
    }}


class ReminderTests(unittest.TestCase):
    def test_routes_and_field_distinctness(self):
        rows = reminders.candidates([page("a", "2026-11-02T20:00:00", "2026-11-02T20:00:00")], datetime(2026, 11, 2, 20, 1, tzinfo=TZ))
        self.assertEqual([x["field"] for x in rows], ["Timeline", "Deadline"])
        with patch.object(reminders.da_run, "send_telegram_message", return_value=("sent", [1])) as send:
            reminders.deliver(rows[0], "mock-token", "http://mock")
        args = send.call_args.args
        self.assertEqual(args[1:3], ("-1004421355449", 7))

    def test_date_only_is_not_alarm(self):
        self.assertEqual(reminders.candidates([page("a", "2026-11-02", "2026-11-02")], datetime(2026, 11, 3, tzinfo=TZ)), [])

    def test_due_now_and_overdue(self):
        rows = reminders.candidates([page("a", "2026-11-02T20:00:00", None)], datetime(2026, 11, 2, 20, 0, tzinfo=TZ))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["field"], "Timeline")

    def test_done_excluded(self):
        self.assertEqual(reminders.candidates([page("a", "2026-11-02T20:00:00", None, "Done")], datetime(2026, 11, 2, 20, 0, tzinfo=TZ)), [])

    def test_dry_run_neither_sends_nor_writes_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = argparse.Namespace(now="2026-11-02T20:01:00", fixture=None, dry_run=True, state_dir=Path(tmp), token=None, telegram_api_base="http://mock")
            with patch.object(reminders, "load_pages", return_value=[page("a", "2026-11-02T20:00:00", None)]), patch.object(reminders, "deliver") as send:
                self.assertEqual(reminders.run(args), 0)
            send.assert_not_called()
            self.assertFalse((Path(tmp) / "task-reminders-ledger.json").exists())

    def test_repeated_poll_dedupes_without_hourly_repeats(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = argparse.Namespace(now="2026-11-02T20:01:00", fixture=None, dry_run=False, state_dir=Path(tmp), token="mock-token", telegram_api_base="http://mock")
            with patch.object(reminders, "load_pages", return_value=[page("a", "2026-11-02T20:00:00", None)]), patch.object(reminders, "deliver", return_value=("sent", [9])) as send:
                self.assertEqual(reminders.run(args), 0)
                args.now = "2026-11-02T21:01:00"
                self.assertEqual(reminders.run(args), 0)
            self.assertEqual(send.call_count, 1)

    def test_safe_ledger_ambiguous_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "task-reminders-ledger.json"
            path.write_text("bad")
            with self.assertRaises(RuntimeError):
                reminders.read_ledger(path)


if __name__ == "__main__":
    unittest.main()