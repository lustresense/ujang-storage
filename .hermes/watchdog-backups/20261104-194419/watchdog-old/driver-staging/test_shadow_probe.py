"""Unit tests for shadow_probe.py (isolated sandbox)."""

import os
import sqlite3
import tempfile
import time
import unittest

from shadow_probe import (
    evaluate_probe_health,
    get_recent_probes,
    parse_probe_output,
    record_probe_shadow,
)


class TestShadowProbe(unittest.TestCase):

    def test_parse_probe_output_valid(self):
        raw = '{"ok": 1, "procs": 2, "cpu_ticks": 12040, "newest_mtime": 1700000100.5, "diff_hash": "abc1234", "index_lock": 0, "progress_hash": "prog55"}'
        parsed = parse_probe_output(raw)
        self.assertEqual(parsed["ok"], 1)
        self.assertEqual(parsed["procs"], 2)
        self.assertEqual(parsed["cpu_ticks"], 12040)
        self.assertAlmostEqual(parsed["newest_mtime"], 1700000100.5)
        self.assertEqual(parsed["diff_hash"], "abc1234")
        self.assertEqual(parsed["index_lock"], 0)
        self.assertEqual(parsed["progress_hash"], "prog55")

    def test_parse_probe_output_empty(self):
        parsed = parse_probe_output("   ")
        self.assertEqual(parsed["ok"], 0)
        self.assertEqual(parsed["err"], "empty_output")
        self.assertEqual(parsed["procs"], 0)

    def test_parse_probe_output_corrupt(self):
        parsed = parse_probe_output("{not valid json")
        self.assertEqual(parsed["ok"], 0)
        self.assertTrue("json_decode_error" in parsed["err"])

    def test_record_and_get_probes(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tf:
            db_path = tf.name

        try:
            with sqlite3.connect(db_path) as conn:
                conn.execute(
                    """
                    CREATE TABLE probes(
                      id INTEGER PRIMARY KEY, ts REAL NOT NULL, lease_id TEXT NOT NULL, ok INTEGER NOT NULL, err TEXT,
                      procs INTEGER, cpu_ticks INTEGER, newest_mtime REAL, diff_hash TEXT, index_lock INTEGER, progress_hash TEXT
                    )
                    """
                )
            
            p1 = {"ok": 1, "procs": 1, "cpu_ticks": 100, "newest_mtime": 10.0, "diff_hash": "d1", "index_lock": 0, "progress_hash": "p1"}
            p2 = {"ok": 1, "procs": 1, "cpu_ticks": 150, "newest_mtime": 15.0, "diff_hash": "d2", "index_lock": 0, "progress_hash": "p2"}
            p3 = {"ok": 1, "procs": 1, "cpu_ticks": 200, "newest_mtime": 20.0, "diff_hash": "d3", "index_lock": 0, "progress_hash": "p3"}

            record_probe_shadow(db_path, "lease-01", p1, ts=1000.0)
            record_probe_shadow(db_path, "lease-01", p2, ts=1010.0)
            record_probe_shadow(db_path, "lease-01", p3, ts=1020.0)
            record_probe_shadow(db_path, "lease-other", p1, ts=1030.0)

            recents = get_recent_probes(db_path, "lease-01", limit=2)
            self.assertEqual(len(recents), 2)
            self.assertEqual(recents[0]["cpu_ticks"], 150)
            self.assertEqual(recents[1]["cpu_ticks"], 200)

        finally:
            if os.path.exists(db_path):
                os.remove(db_path)

    def test_evaluate_health_dependency_failure(self):
        probes = [
            {"ok": 1, "procs": 1, "cpu_ticks": 100, "newest_mtime": 10.0},
            {"ok": 0, "err": "ssh_connection_refused", "procs": 0, "cpu_ticks": 0},
        ]
        res = evaluate_probe_health(probes, lease_created_at=0.0, now=500.0)
        self.assertEqual(res["verdict"], "CLASS_S")
        self.assertEqual(res["status"], "DEPENDENCY_FAILURE")
        self.assertTrue("ssh_connection_refused" in res["reason"])

    def test_evaluate_health_startup_grace(self):
        probes = [
            {"ok": 1, "procs": 1, "cpu_ticks": 10, "newest_mtime": 1.0},
        ]
        # lease created 20s ago, startup grace is 60s
        res = evaluate_probe_health(probes, lease_created_at=100.0, now=120.0, startup_grace_sec=60.0)
        self.assertEqual(res["verdict"], "HEALTHY")
        self.assertEqual(res["status"], "GRACE_STARTUP")

    def test_evaluate_health_idle(self):
        probes = [
            {"ok": 1, "procs": 0, "cpu_ticks": 100, "newest_mtime": 10.0},
        ]
        res = evaluate_probe_health(probes, lease_created_at=100.0, now=500.0)
        self.assertEqual(res["verdict"], "IDLE")

    def test_evaluate_health_advancing_cpu(self):
        probes = [
            {"ok": 1, "procs": 1, "cpu_ticks": 100, "newest_mtime": 10.0},
            {"ok": 1, "procs": 1, "cpu_ticks": 100, "newest_mtime": 10.0},
            {"ok": 1, "procs": 1, "cpu_ticks": 150, "newest_mtime": 10.0},
        ]
        res = evaluate_probe_health(probes, lease_created_at=0.0, now=500.0)
        self.assertEqual(res["verdict"], "HEALTHY")
        self.assertEqual(res["status"], "ACTIVE_HEALTHY")

    def test_evaluate_health_advancing_mtime(self):
        probes = [
            {"ok": 1, "procs": 1, "cpu_ticks": 100, "newest_mtime": 10.0},
            {"ok": 1, "procs": 1, "cpu_ticks": 100, "newest_mtime": 10.0},
            {"ok": 1, "procs": 1, "cpu_ticks": 100, "newest_mtime": 15.0},
        ]
        res = evaluate_probe_health(probes, lease_created_at=0.0, now=500.0)
        self.assertEqual(res["verdict"], "HEALTHY")
        self.assertEqual(res["status"], "ACTIVE_HEALTHY")

    def test_evaluate_health_class_a_hang(self):
        # 3 consecutive probes with flat CPU and flat mtime
        probes = [
            {"ok": 1, "procs": 1, "cpu_ticks": 100, "newest_mtime": 10.0},
            {"ok": 1, "procs": 1, "cpu_ticks": 100, "newest_mtime": 10.0},
            {"ok": 1, "procs": 1, "cpu_ticks": 100, "newest_mtime": 10.0},
        ]
        res = evaluate_probe_health(probes, lease_created_at=0.0, now=500.0, consecutive_ticks=3)
        self.assertEqual(res["verdict"], "CLASS_A_HANG")
        self.assertEqual(res["status"], "PROCESS_HANG")
        self.assertEqual(res["consecutive_hangs"], 3)


if __name__ == "__main__":
    unittest.main()
