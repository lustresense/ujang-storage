#!/usr/bin/env python3
"""Tests for pending_checkin.py"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
PENDING_SCRIPT = SCRIPT_DIR / "pending_checkin.py"


def run_cmd(args: list[str], env: dict[str, str] | None = None, cwd: Path | None = None) -> tuple[int, str, str]:
    """Run command and return (exit_code, stdout, stderr)."""
    test_env = os.environ.copy()
    if env:
        test_env.update(env)
    result = subprocess.run(
        [sys.executable, str(PENDING_SCRIPT)] + args,
        capture_output=True,
        text=True,
        env=test_env,
        cwd=cwd or SCRIPT_DIR,
    )
    return result.returncode, result.stdout.strip(), result.stderr.strip()


class TestPendingCheckin(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="da_test_")
        self.env = {"DA_STATE_DIR": self.temp_dir}

    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_01_create_list_roundtrip(self):
        """Test create and list roundtrip."""
        # Create
        code, out, err = run_cmd([
            "create", "--date", "2026-10-26", "--chat-id", "chat1",
            "--thread-id", "thread1", "--owner-user-id", "user1",
            "--task-ids", "task1,task2", "--question", "How was your day?",
            "--message-ids", "100,101"
        ], env=self.env)
        self.assertEqual(code, 0)
        result = json.loads(out)
        self.assertEqual(result["action"], "created")
        item = result["item"]
        self.assertEqual(item["id"], "2026-10-26-evening-thread1")
        self.assertEqual(item["date"], "2026-10-26")
        self.assertEqual(item["chat_id"], "chat1")
        self.assertEqual(item["thread_id"], "thread1")
        self.assertEqual(item["owner_user_id"], "user1")
        self.assertEqual(item["status"], "open")
        self.assertEqual(item["task_ids"], ["task1", "task2"])
        self.assertEqual(item["question"], "How was your day?")
        self.assertEqual(item["message_ids"], [100, 101])
        self.assertIsNone(item["resolution"])
        self.assertIsNone(item["status_reason"])
        self.assertEqual(item["kind"], "evening")

        # List
        code, out, err = run_cmd(["list"], env=self.env)
        self.assertEqual(code, 0)
        result = json.loads(out)
        self.assertEqual(len(result["items"]), 1)
        self.assertEqual(result["items"][0]["id"], "2026-10-26-evening-thread1")

    def test_02_idempotent_create(self):
        """Test idempotent create returns existing item."""
        # First create
        run_cmd([
            "create", "--date", "2026-10-26", "--chat-id", "chat1",
            "--thread-id", "thread1", "--owner-user-id", "user1",
            "--question", "First"
        ], env=self.env)

        # Second create with same params
        code, out, err = run_cmd([
            "create", "--date", "2026-10-26", "--chat-id", "chat1",
            "--thread-id", "thread1", "--owner-user-id", "user1",
            "--question", "Second"
        ], env=self.env)
        self.assertEqual(code, 0)
        result = json.loads(out)
        self.assertEqual(result["action"], "exists")
        self.assertEqual(result["item"]["question"], "First")  # unchanged

        # List should show only one
        code, out, err = run_cmd(["list"], env=self.env)
        self.assertEqual(code, 0)
        result = json.loads(out)
        self.assertEqual(len(result["items"]), 1)

    def test_03_restart_simulation(self):
        """Test create in one subprocess, read in separate fresh subprocess."""
        # Create in first process
        run_cmd([
            "create", "--date", "2026-10-26", "--chat-id", "chat1",
            "--thread-id", "thread1", "--owner-user-id", "user1",
            "--task-ids", "task1", "--question", "Test"
        ], env=self.env)

        # Read in completely separate process (simulating restart)
        code, out, err = run_cmd(["list"], env=self.env)
        self.assertEqual(code, 0)
        result = json.loads(out)
        self.assertEqual(len(result["items"]), 1)
        self.assertEqual(result["items"][0]["task_ids"], ["task1"])
        self.assertEqual(result["items"][0]["question"], "Test")

    def test_04_concurrent_creates(self):
        """Test 20 concurrent creates with different IDs all succeed."""
        results = []
        errors = []

        def create_item(i):
            try:
                # Use different months to avoid invalid dates
                month = 10 + (i // 20)  # stay in October for 0-19
                day = 1 + i  # 1-20
                code, out, err = run_cmd([
                    "create", "--date", f"2026-{month:02d}-{day:02d}", "--chat-id", f"chat{i}",
                    "--thread-id", f"thread{i}", "--owner-user-id", f"user{i}",
                    "--question", f"Question {i}"
                ], env=self.env)
                results.append((code, out, err))
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=create_item, args=(i,)) for i in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(len(errors), 0)
        for code, out, err in results:
            self.assertEqual(code, 0)
            result = json.loads(out)
            self.assertEqual(result["action"], "created")

        # Verify all 20 present
        code, out, err = run_cmd(["list"], env=self.env)
        self.assertEqual(code, 0)
        result = json.loads(out)
        self.assertEqual(len(result["items"]), 20)

        # Verify JSON is valid by reading raw file
        state_file = Path(self.temp_dir) / "pending-checkin.json"
        with open(state_file) as f:
            data = json.load(f)
        self.assertEqual(data["version"], 1)
        self.assertEqual(len(data["items"]), 20)

    def test_05_newer_date_supersedes_older(self):
        """Test newer date supersedes older open item for same chat."""
        # Create first check-in
        run_cmd([
            "create", "--date", "2026-10-25", "--chat-id", "chat1",
            "--thread-id", "thread1", "--owner-user-id", "user1",
            "--question", "Old"
        ], env=self.env)

        # Create second check-in with newer date, same chat
        run_cmd([
            "create", "--date", "2026-10-26", "--chat-id", "chat1",
            "--thread-id", "thread2", "--owner-user-id", "user1",
            "--question", "New"
        ], env=self.env)

        code, out, err = run_cmd(["list", "--status", ""], env=self.env)
        self.assertEqual(code, 0)
        result = json.loads(out)
        items = result["items"]
        self.assertEqual(len(items), 2)

        # Find items by date
        old_item = next(i for i in items if i["date"] == "2026-10-25")
        new_item = next(i for i in items if i["date"] == "2026-10-26")

        self.assertEqual(old_item["status"], "superseded")
        self.assertEqual(old_item["status_reason"], "newer check-in created")
        self.assertEqual(new_item["status"], "open")

        # Old record retained
        self.assertEqual(old_item["question"], "Old")

    def test_06_ambiguous_resolve_context(self):
        """Test resolve-context returns ambiguous for multiple open items."""
        # Create two open items for different chats
        run_cmd([
            "create", "--date", "2026-10-26", "--chat-id", "chat1",
            "--thread-id", "thread1", "--owner-user-id", "user1",
            "--question", "Q1"
        ], env=self.env)
        run_cmd([
            "create", "--date", "2026-10-26", "--chat-id", "chat2",
            "--thread-id", "thread2", "--owner-user-id", "user1",
            "--question", "Q2"
        ], env=self.env)

        # Resolve without thread filter - ambiguous
        code, out, err = run_cmd(["resolve-context"], env=self.env)
        self.assertEqual(code, 2)
        result = json.loads(out)
        self.assertEqual(result["state"], "ambiguous")
        self.assertEqual(len(result["candidates"]), 2)

        # Resolve with thread filter - single
        code, out, err = run_cmd(["resolve-context", "--thread-id", "thread1"], env=self.env)
        self.assertEqual(code, 0)
        result = json.loads(out)
        self.assertEqual(result["state"], "single")
        self.assertEqual(result["pending"]["thread_id"], "thread1")

    def test_07_expiry_after_48h(self):
        """Test expiry after 48 hours using --now."""
        # Create item
        run_cmd([
            "create", "--date", "2026-10-24", "--chat-id", "chat1",
            "--thread-id", "thread1", "--owner-user-id", "user1",
            "--question", "Old"
        ], env=self.env)

        # Manually backdate created_at to simulate item created 49 hours ago
        state_file = Path(self.temp_dir) / "pending-checkin.json"
        with open(state_file) as f:
            data = json.load(f)
        data["items"][0]["created_at"] = "2026-10-24T09:00:00+07:00"
        with open(state_file, "w") as f:
            json.dump(data, f)

        # Expire with --now set to 49 hours later
        code, out, err = run_cmd([
            "expire", "--now", "2026-10-26T10:00:00+07:00"
        ], env=self.env)
        self.assertEqual(code, 0)
        result = json.loads(out)
        self.assertEqual(len(result["changed"]), 1)

        # Verify item expired but retained
        code, out, err = run_cmd(["list", "--status", "expired"], env=self.env)
        self.assertEqual(code, 0)
        result = json.loads(out)
        self.assertEqual(len(result["items"]), 1)
        self.assertEqual(result["items"][0]["status"], "expired")
        self.assertEqual(result["items"][0]["status_reason"], "no reply within 48h")
        self.assertEqual(result["items"][0]["question"], "Old")

    def test_08_resolve_only_from_open(self):
        """Test resolve only allowed from open status."""
        # Create and resolve to answered
        run_cmd([
            "create", "--date", "2026-10-26", "--chat-id", "chat1",
            "--thread-id", "thread1", "--owner-user-id", "user1",
            "--question", "Test"
        ], env=self.env)

        code, out, err = run_cmd([
            "resolve", "2026-10-26-evening-thread1", "--status", "answered",
            "--resolution", "All good"
        ], env=self.env)
        self.assertEqual(code, 0)

        # Try to resolve again - should fail
        code, out, err = run_cmd([
            "resolve", "2026-10-26-evening-thread1", "--status", "cancelled"
        ], env=self.env)
        self.assertEqual(code, 1)
        result = json.loads(err)
        self.assertIn("only from open", result["error"])

    def test_09_corrupt_file_handled(self):
        """Test corrupt JSON file is renamed and empty state started."""
        state_file = Path(self.temp_dir) / "pending-checkin.json"
        # Write corrupt JSON
        state_file.write_text("{ invalid json }")

        # Run list - should handle corruption gracefully
        code, out, err = run_cmd(["list"], env=self.env)
        self.assertEqual(code, 0)
        result = json.loads(out)
        self.assertEqual(result["items"], [])

        # Verify corrupt file was renamed
        corrupt_files = list(Path(self.temp_dir).glob("pending-checkin.json.corrupt-*"))
        self.assertEqual(len(corrupt_files), 1)

    def test_10_file_permissions(self):
        """Test file mode 600 and dir mode 700."""
        run_cmd([
            "create", "--date", "2026-10-26", "--chat-id", "chat1",
            "--thread-id", "thread1", "--owner-user-id", "user1"
        ], env=self.env)

        state_file = Path(self.temp_dir) / "pending-checkin.json"
        lock_file = Path(self.temp_dir) / "pending-checkin.lock"

        # Check file permissions (stat returns mode with file type bits)
        file_mode = state_file.stat().st_mode & 0o777
        self.assertEqual(file_mode, 0o600)

        dir_mode = Path(self.temp_dir).stat().st_mode & 0o777
        self.assertEqual(dir_mode, 0o700)

    def test_11_no_task_text_stored(self):
        """Test only Notion page IDs stored, no task text."""
        run_cmd([
            "create", "--date", "2026-10-26", "--chat-id", "chat1",
            "--thread-id", "thread1", "--owner-user-id", "user1",
            "--task-ids", "notion-page-id-1,notion-page-id-2"
        ], env=self.env)

        code, out, err = run_cmd(["list"], env=self.env)
        self.assertEqual(code, 0)
        result = json.loads(out)
        item = result["items"][0]

        # Verify schema keys exactly match allowed set
        allowed_keys = {
            "id", "date", "chat_id", "thread_id", "owner_user_id", "status",
            "created_at", "updated_at", "task_ids", "question", "message_ids",
            "resolution", "status_reason", "kind"
        }
        self.assertEqual(set(item.keys()), allowed_keys)
        self.assertEqual(item["task_ids"], ["notion-page-id-1", "notion-page-id-2"])

    def test_importable_functions(self):
        """Test that functions can be imported and used directly."""
        sys.path.insert(0, str(SCRIPT_DIR))
        import pending_checkin as pc

        # Point import to test temp dir
        old_env = os.environ.get("DA_STATE_DIR")
        os.environ["DA_STATE_DIR"] = self.temp_dir
        try:
            # Test create_pending
            result = pc.create_pending(
                date="2026-10-26",
                chat_id="chat1",
                thread_id="thread1",
                owner_user_id="user1",
                task_ids=["task1"],
                question="Test",
            )
            self.assertEqual(result["action"], "created")

            # Test list_pending
            items = pc.list_pending()
            self.assertEqual(len(items), 1)

            # Test resolve_context
            ctx = pc.resolve_context(thread_id="thread1")
            self.assertEqual(ctx["state"], "single")

            # Test mark_resolved
            item = pc.mark_resolved("2026-10-26-evening-thread1", "answered", "Done")
            self.assertEqual(item["status"], "answered")

            # Test expire_pending
            changed = pc.expire_pending()
            self.assertEqual(changed, [])
        finally:
            if old_env is not None:
                os.environ["DA_STATE_DIR"] = old_env
            else:
                os.environ.pop("DA_STATE_DIR", None)


if __name__ == "__main__":
    unittest.main(verbosity=2)