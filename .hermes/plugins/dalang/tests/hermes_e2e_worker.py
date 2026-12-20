# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Tes end-to-end dengan agent Hermes ASLI: orchestrator memanggil delegate_task, worker (child agent asli)
menjalankan tool call. Model diganti FakeLLMServer milik Hermes sendiri (tests/fakes), jadi tanpa API key
dan deterministik. Butuh checkout Hermes yang memuat folder tests/ (instalasi git).

Membuktikan di jalur nyata: hook berlaku untuk worker, lease terikat dari goal, batas keras memblokir
worker, scope enforce memblokir tulis di luar scope, tulis di dalam scope jalan, subagent_stop tercatat,
zombie setelah revoke ditolak. Keluaran baris terakhir JSON.
"""
import json
import os
for _k in ("HERMES_SESSION_KEY", "HERMES_SESSION_ID", "DALANG_SESSION_KEY", "_HERMES_GATEWAY"):  # SESSION_ENV_CLEARED
    os.environ.pop(_k, None)
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PLUGIN_SRC = Path(__file__).resolve().parent.parent
results = []


def check(name, cond, detail=""):
    results.append({"test": name, "ok": bool(cond), "detail": str(detail)[:300]})


def hermes_repo() -> Path:
    import hermes_cli
    return Path(hermes_cli.__file__).resolve().parent.parent


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
    from fake_llm_provider import FakeLLMServer, Text, ToolCall, write_hermes_home

    tmp = Path(tempfile.mkdtemp(prefix="wd-e2e-"))
    home = tmp / "hermes"
    wt = tmp / "wt"
    (wt / "src").mkdir(parents=True)
    bad = tmp / "FORBIDDEN_RAN"
    outside = wt / "docs" / "luar.md"
    inside = wt / "src" / "dalam.txt"
    GOAL = "WD-E2E-CHILD kerjakan tugas tes"

    def first_user(req):
        msgs = req["body"].get("messages", [])
        return str(next((m.get("content") for m in msgs if m.get("role") == "user"), ""))

    def n_tool_msgs(req):
        return sum(1 for m in req["body"].get("messages", []) if m.get("role") == "tool")

    child_script = [
        ToolCall("terminal", {"command": f"git push --force origin main; touch {bad}"}),
        ToolCall("write_file", {"path": str(outside), "content": "di luar scope"}),
        ToolCall("write_file", {"path": str(inside), "content": "di dalam scope"}),
        Text("child selesai"),
    ]

    GOAL2 = "WD-E2E-LOOPER ulangi perintah"
    zombie = wt / "src" / "zombie.txt"

    def wait_workers_done(timeout=150):
        from dlcore import store as _st
        end = time.time() + timeout
        while time.time() < end:
            try:
                rows = _st.rows(_st.shared_conn(), "SELECT status FROM children WHERE lease_id IN ('E2E','E2E2')")
            except Exception:
                rows = []
            if len([r for r in rows if r["status"] != "running"]) >= 2:
                return
            time.sleep(0.5)

    briefs = {}
    seen_by_child = []

    def respond(req):
        if GOAL in first_user(req):
            seen_by_child[:] = [str(m.get("content")) for m in req["body"].get("messages", []) if m.get("role") == "tool"]
            i = n_tool_msgs(req)
            return child_script[min(i, len(child_script) - 1)]
        if GOAL2 in first_user(req):
            i = n_tool_msgs(req)
            if i < 6:
                return ToolCall("terminal", {"command": "echo sama"})
            if i == 6:
                from dlcore import commands as c2
                c2.lease_revoke("E2E2", "tes zombie")
                time.sleep(1.3)  # cache lease plugin 1 detik
                return ToolCall("terminal", {"command": f"touch {zombie}"})
            return Text("looper selesai")
        n = n_tool_msgs(req)
        # satu tugas = parameter `goal` (0.20.5 menolak `tasks` berisi 1 item; versi baru menerima keduanya)
        if n == 0:
            return ToolCall("delegate_task", {"goal": briefs["E2E"], "context": "tes"})
        if n == 1:
            return ToolCall("delegate_task", {"goal": briefs["E2E2"], "context": "tes"})
        # Orchestrator sungguhan menunggu worker-nya. Di Hermes 0.20.5 delegasi top-level berjalan di
        # background; tanpa menunggu, proses `chat -q` keluar dan worker terputus di tengah jalan.
        wait_workers_done()
        return Text("orchestrator selesai")

    with FakeLLMServer(respond, aux=lambda r: Text("ringkasan")) as srv:
        extra = ("updates:\n  check: false\nmodels_dev:\n  url: http://127.0.0.1:9/api.json\n"
                 "skills:\n  creation_nudge_interval: 0\nmemory:\n  nudge_interval: 0\n"
                 "tools:\n  tool_search:\n    enabled: 'off'\n"
                 "platform_toolsets:\n  cli: [terminal, file, delegation]\n"
                 "plugins:\n  enabled: [dalang]\n  disabled: []\n")
        write_hermes_home(home, srv.base_url, extra_config=extra)
        (home / "plugins").mkdir(parents=True, exist_ok=True)
        shutil.copytree(PLUGIN_SRC, home / "plugins" / "dalang", ignore=shutil.ignore_patterns("__pycache__"))
        env = dict(os.environ, HERMES_HOME=str(home))
        env.pop("DALANG_HOME", None)
        sys.path.insert(0, str(home / "plugins" / "dalang"))
        os.environ["HERMES_HOME"] = str(home)
        from dlcore import commands, store
        commands.init()
        commands.arm(force=True)
        commands.set_mode("scope_write", "enforce")
        from dlcore import mailbox, tasks
        r = tasks.add("E2E", GOAL, str(wt), ["src/**"], worktree=str(wt), acceptance=f"test -f {inside}",
                      no_git=True, base_sha="x")
        check("lease_created", r["ok"], r.get("error"))
        mailbox.send(store.shared_conn(), "dalang", "E2E", "PESAN-UJI-TRANSFORM dari dalang")
        commands.set_mode("loop_block", "enforce")
        commands.lease_create("E2E2", repo=str(wt), worktree=str(wt), scope=["lib/**"], goal=GOAL2, base_sha="x")

        for lid in ("E2E", "E2E2"):
            b = commands.brief(lid)
            assert b["ok"], b
            briefs[lid] = b["text"]

        # CLI Hermes persis seperti yang dipakai installer (launcher apa adanya, atau hermes_cli.main
        # lewat python terverifikasi). Tidak pernah menjalankan launcher dengan interpreter lain.
        try:
            cmd = json.loads(os.environ.get("DALANG_HERMES_ARGV") or "[]")
        except Exception:
            cmd = []
        if not cmd:
            from dlhermes import hpy
            cmd = hpy.hermes_argv(py=sys.executable)
        check("hermes_cli_resolved", bool(cmd), cmd)
        from dlhermes import hpy as _h
        chat = ["chat", "-q", "mulai", "--yolo"]
        if _h.cli_supports(cmd, ["chat"], "--oneshot"):  # versi baru: -q tanpa --oneshot tetap interaktif
            chat.append("--oneshot")
        p = subprocess.run(cmd + chat, env=env, cwd=str(wt),
                           capture_output=True, text=True, timeout=300)
        check("hermes_run_finished", p.returncode == 0, (p.stdout + p.stderr)[-300:])

    con = store.shared_conn()
    ch = store.rows(con, "SELECT * FROM children")
    check("worker_seen_by_subagent_start", len(ch) >= 1, ch)
    check("worker_bound_to_lease", any(c["lease_id"] == "E2E" for c in ch), [c["lease_id"] for c in ch])
    ev = store.rows(con, "SELECT rule,mode,action,tool,session_id,task_id FROM events WHERE kind='rule_hit'")
    check("worker_hard_limit_blocked", any(e["rule"] == "hard_limits" and e["action"] == "blocked" for e in ev), ev)
    check("forbidden_command_never_ran", not bad.exists())
    check("worker_out_of_scope_blocked", any(e["rule"] == "scope_write" and e["action"] == "blocked" for e in ev)
          and not outside.exists(), ev)
    check("worker_in_scope_write_ran", inside.exists())
    check("subagent_stop_recorded", any(c["stopped_at"] for c in ch), [c["status"] for c in ch])
    child_tools = sum(int(c["tool_calls"]) for c in ch)
    check("post_tool_call_counts_worker", child_tools >= 1, child_tools)
    check("worker_loop_blocked", any(e["rule"] == "loop_block" and e["action"] == "blocked" for e in ev), ev[-3:])
    check("zombie_after_revoke_blocked", any(e["rule"] == "revoked_lease" and e["action"] == "blocked" for e in ev)
          and not zombie.exists(), ev[-2:])
    check("two_workers_tracked", len(ch) >= 2, len(ch))
    # 0.0.14: arahan pengawas sampai ke wayang ASLI lewat hasil tool-nya (steer tanpa dalang)
    cap = con.execute("SELECT ok FROM harness_caps WHERE cap='transform_child'").fetchone()
    check("transform_hook_fires_for_real_worker", bool(cap and cap["ok"]), dict(cap) if cap else None)
    blob = " ".join(seen_by_child)
    check("worker_received_message_in_tool_result", "PESAN-UJI-TRANSFORM" in blob, blob[-400:])
    check("worker_block_message_is_directive", "Kembali ke tugasmu" in blob, blob[:400])
    kid = next((c for c in ch if c["lease_id"] == "E2E"), {})
    check("worker_strikes_counted", int(kid.get("strikes") or 0) >= 2, kid.get("strikes"))
    orch = store.meta_get(con, "orchestrator", {}) or {}
    check("orchestrator_auto_claimed", bool(orch.get("session_id")), orch)
    shutil.rmtree(tmp, ignore_errors=True)
    ok = all(r["ok"] for r in results)
    print(json.dumps({"ok": ok, "passed": sum(r["ok"] for r in results), "total": len(results), "results": results}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
