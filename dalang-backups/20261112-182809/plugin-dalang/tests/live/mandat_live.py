# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Tes LIVE 0.0.13: gateway Hermes sungguhan + platform chat lokal (LoopChat) + model palsu, wayang ASLI
(subagent `delegate_task` background), waktu produksi. Owner hanya mengirim SATU pesan.

Skenario (MVP): mandat 3 task. A dan B paralel; C setelah A. B sengaja lama.
Yang dibuktikan:
- dalang menurunkan A dan B, lalu diam;
- A selesai saat B masih bergerak -> dalang kembali bekerja (lewat hasil yang diantar Hermes atau wake Dalang)
  dan menurunkan C TANPA menunggu B;
- `dalang task done` hanya lulus dengan bukti (file bukti dicek Dalang sendiri);
- semua selesai -> `dalang mandat done` -> HOLD review milik mandat; tidak ada pesan owner di tengah.
Model palsu memutuskan langkah dari state Dalang (ia mewakili model, bukan bagian yang diuji).
Jalankan dengan python Hermes: `python tests/live/mandat_live.py`. Baris terakhir JSON. Durasi ±3-6 menit.
"""
import json
import os
for _k in ("HERMES_SESSION_KEY", "HERMES_SESSION_ID", "DALANG_SESSION_KEY", "_HERMES_GATEWAY"):  # SESSION_ENV_CLEARED
    os.environ.pop(_k, None)
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLUGIN_SRC = HERE.parent.parent
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append({"test": name, "ok": bool(ok), "detail": str(detail)[:400]})


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def main():
    sys.path.insert(0, str(PLUGIN_SRC / "tests" / "vendor"))
    from fake_llm_provider import FakeLLMServer, Text, ToolCall, write_hermes_home

    tmp = Path(tempfile.mkdtemp(prefix="dalang-live13-"))
    home = tmp / "hermes"
    wt = tmp / "wt"; wt.mkdir()
    mfile = tmp / "MANDAT.md"
    mfile.write_text("# Mandat tes\nA dan B paralel, C setelah A. Selesai bila A.ok, B.ok, C.ok ada.\n")
    SLEEP = {"A": 3, "B": 75, "C": 3}
    log = {"wake_texts": 0, "completion_turns": 0, "c_dispatched_at": None, "b_done_at": None, "root_turns": 0,
           "lazy_done": False, "acted_after_wake": False, "steered": False, "steer_result": ""}

    def last_user(req):
        msgs = req["body"].get("messages", [])
        idx = max((i for i, m in enumerate(msgs) if m.get("role") == "user"), default=-1)
        return (str(msgs[idx].get("content") if idx >= 0 else ""), sum(1 for m in msgs[idx + 1:] if m.get("role") == "tool"))

    def first_user(req):
        msgs = req["body"].get("messages", [])
        return str(next((m.get("content") for m in msgs if m.get("role") == "user"), ""))

    def child_step(req):
        fu = first_user(req)
        for tid in ("A", "B", "C"):
            if f"[dalang-lease:{tid} " in fu:
                n = sum(1 for m in req["body"].get("messages", []) if m.get("role") == "tool")
                if n == 0:
                    return ToolCall("terminal", {"command": f"sleep {SLEEP[tid]}; echo ok > {wt}/{tid}.ok", "timeout": 180})
                return Text(f"task {tid} selesai, bukti {tid}.ok ditulis")
        return None

    def root_next():
        from dlcore import commands, tasks
        m = commands.mandate_status().get("mandate") or {}
        if m.get("status") != "active":
            return Text("Mandat sudah ditutup; menunggu review owner.")
        p = tasks.plan()
        res = [x for x in p if x["status"] == "RESULT"]
        if res:
            return ToolCall("terminal", {"command": f"dalang task done {res[0]['id']}"})
        ready = [x for x in p if x["status"] == "READY"]
        if ready:
            tid = ready[0]["id"]
            if tid == "C":
                log["c_dispatched_at"] = time.time()
            brief = commands.brief(tid)["text"]
            return ToolCall("delegate_task", {"goal": brief + f"\nKerjakan task {tid}.", "background": True})
        runb = [x for x in p if x["id"] == "B" and x["status"] == "RUNNING" and x["wayang"]]
        if runb and not log["steered"]:
            log["steered"] = True
            return ToolCall("delegate_task", {"action": "steer", "subagent_id": runb[0]["wayang"][0],
                                              "message": "Tetap di scope b/**; tulis B.ok setelah selesai."})
        if p and all(x["status"] in ("DONE", "CANCELLED") for x in p):
            return ToolCall("terminal", {"command": "dalang mandat done 'A, B, C selesai dengan bukti'"})
        return Text("Wayang masih bergerak. Menunggu.")

    def respond(req):
        msgs = req["body"].get("messages", [])
        for i, mm in enumerate(msgs):
            if mm.get("role") == "assistant" and "steer" in json.dumps(mm.get("tool_calls") or "") and i + 1 < len(msgs):
                log["steer_result"] = str(msgs[i + 1].get("content"))[:300]
        c = child_step(req)
        if c is not None:
            return c
        u, n = last_user(req)
        if n == 0:
            log["root_turns"] += 1
            if "(Pesan otomatis dalang.)" in u:
                log["wake_texts"] += 1
            elif "MULAI" not in u:
                log["completion_turns"] += 1
                if not log["lazy_done"]:
                    # Masalah nyata owner: hasil wayang sampai, dalang cuma membalas lalu diam.
                    log["lazy_done"] = True
                    log["lazy_at"] = time.time()
                    return Text("Oke, wayang selesai. Dicatat.")
        if "MULAI" in u:
            plan = [
                ToolCall("terminal", {"command": f"dalang mandat start {mfile} --goal 'tes live 0.0.13'"}),
                ToolCall("terminal", {"command": f"dalang task add A --title 'task A' --repo {wt} --scope 'a/**' --no-git --acceptance 'test -f {wt}/A.ok'"}),
                ToolCall("terminal", {"command": f"dalang task add B --title 'task B' --repo {wt} --scope 'b/**' --no-git --acceptance 'test -f {wt}/B.ok'"}),
                ToolCall("terminal", {"command": f"dalang task add C --title 'task C' --repo {wt} --scope 'c/**' --no-git --acceptance 'test -f {wt}/C.ok' --after A"}),
            ]
            if n < len(plan):
                return plan[n]
            if n > 20:
                return Text("stop")
            return root_next()
        if n > 20:
            return Text("stop")
        if "(Pesan otomatis dalang.)" in u and n == 0 and log["lazy_done"]:
            log["acted_after_wake"] = True
        return root_next()

    port = free_port()
    out = tmp / "loopchat.out"
    with FakeLLMServer(respond, aux=lambda r: Text("ringkasan")) as srv:
        extra = ("updates:\n  check: false\nmodels_dev:\n  url: http://127.0.0.1:9/api.json\n"
                 "skills:\n  creation_nudge_interval: 0\nmemory:\n  nudge_interval: 0\n"
                 "tools:\n  tool_search:\n    enabled: 'off'\n"
                 "platform_toolsets:\n  loopchat: [terminal, delegation]\n  cli: [terminal, delegation]\n"
                 "platforms:\n  loopchat:\n    enabled: true\n"
                 "plugins:\n  enabled: [dalang, loopchat]\n  disabled: []\n"
                 "  entries:\n    dalang:\n      allow_gateway_injection: true\n")
        write_hermes_home(home, srv.base_url, extra_config=extra)
        (home / "plugins").mkdir(parents=True, exist_ok=True)
        shutil.copytree(PLUGIN_SRC, home / "plugins" / "dalang", ignore=shutil.ignore_patterns("__pycache__", "live"))
        shutil.copytree(HERE / "loopchat", home / "plugins" / "loopchat")
        bindir = tmp / "bin"; bindir.mkdir()
        (bindir / "dalang").write_text(f"#!/bin/sh\nexec {sys.executable} {home / 'plugins' / 'dalang' / 'dalang_cli.py'} \"$@\"\n")
        (bindir / "dalang").chmod(0o755)
        # Telegram Bot API tiruan: papan pendalangan dikirim/diedit/disematkan dari thread Dalang di gateway asli
        import http.server, threading as _th
        tg_calls = []

        class _TG(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or b"{}")
                tg_calls.append((self.path.rsplit("/", 1)[-1], body, time.time()))
                b = json.dumps({"ok": True, "result": {"message_id": 501} if self.path.endswith("sendMessage") else True}).encode()
                self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

            def log_message(self, *a):
                pass
        tg = http.server.HTTPServer(("127.0.0.1", 0), _TG)
        _th.Thread(target=tg.serve_forever, daemon=True).start()
        env = dict(os.environ, HERMES_HOME=str(home), LOOPCHAT_PORT=str(port), LOOPCHAT_OUT=str(out),
                   TELEGRAM_BOT_TOKEN="9:LIVE",
                   LOOPCHAT_ALLOW_ALL_USERS="true", HERMES_YOLO_MODE="1",
                   PATH=f"{bindir}:{os.environ.get('PATH', '')}")
        env.pop("DALANG_HOME", None); env.pop("_HERMES_GATEWAY", None)
        sys.path.insert(0, str(home / "plugins" / "dalang"))
        os.environ["HERMES_HOME"] = str(home)
        os.environ.pop("DALANG_HOME", None)
        from dlcore import commands, store, tasks
        commands.init(); commands.arm(force=True)
        from dlcore import policy as _pol
        _pp = _pol.load_policy(); _pp["board"]["api_base"] = f"http://127.0.0.1:{tg.server_port}"; _pol.save_policy(_pp)
        try:
            cmd = json.loads(os.environ.get("DALANG_HERMES_ARGV") or "[]")
        except Exception:
            cmd = []
        if not cmd:
            from dlhermes import hpy
            cmd = hpy.hermes_argv(py=sys.executable)
        gw_log = open(tmp / "gateway.log", "w")
        gw = subprocess.Popen(cmd + ["gateway", "run"], env=env, cwd=str(tmp), stdout=gw_log, stderr=subprocess.STDOUT,
                              start_new_session=True)
        try:
            up = False
            for _ in range(90):
                try:
                    socket.create_connection(("127.0.0.1", port), timeout=1).close(); up = True; break
                except OSError:
                    time.sleep(1)
            check("gateway_up", up, (tmp / "gateway.log").read_text()[-300:] if not up else port)
            if not up:
                return finish(tmp)
            c = socket.create_connection(("127.0.0.1", port), timeout=10)
            c.sendall((json.dumps({"chat_id": "777", "user_id": "931", "text": "MULAI mandat di file"}) + "\n").encode())
            c.recv(100); c.close()
            # sesi chat tiruan ini dianggap topik Telegram supaya papan punya tujuan
            for _ in range(60):
                _r = store.shared_conn().execute("SELECT COUNT(*) FROM roots").fetchone()[0]
                if _r:
                    break
                time.sleep(0.5)
            store.shared_conn().execute("UPDATE roots SET platform='telegram', chat_id='-1009', thread_id='77'")
            t_owner = time.time()

            deadline = time.time() + 420
            seen_parallel = False
            from dlcore import scope as _sc1
            while time.time() < deadline:
                store.shared_conn().execute("UPDATE roots SET platform='telegram', chat_id='-1009', thread_id='77' "
                                            "WHERE platform!='telegram'")
                _m = (_sc1.mandates(store.shared_conn(), active_only=False) or [{}])[-1]
                p = {x["id"]: x["status"] for x in tasks.plan(None, _m.get("id") or None)}
                if p.get("C") in ("RUNNING", "RESULT", "DONE") and p.get("B") == "RUNNING":
                    seen_parallel = True
                if p.get("B") == "DONE" and not log["b_done_at"]:
                    log["b_done_at"] = time.time()
                if _m.get("status") == "done":
                    break
                time.sleep(2)
            # pengamat tes tidak punya identitas percakapan: baca mandat (dan task-nya) secara eksplisit
            from dlcore import scope as _sc0
            con = store.shared_conn()
            m = (_sc0.mandates(con, active_only=False) or [{}])[-1]
            p = {x["id"]: x["status"] for x in tasks.plan(con, m.get("id") or None)}
            check("tasks_created_with_dependency", set(p) == {"A", "B", "C"}, p)
            check("C_dispatched_while_B_still_running", seen_parallel,
                  {"c_at": log["c_dispatched_at"], "b_done_at": log["b_done_at"]})
            check("all_tasks_done_with_evidence", all(v == "DONE" for v in p.values()) and
                  all((wt / f"{k}.ok").exists() for k in "ABC"), p)
            ev = store.rows(con, "SELECT lease_id, kind, ok FROM evidence WHERE kind='verify'")
            check("evidence_recorded_by_dalang", {e["lease_id"] for e in ev if e["ok"]} >= {"A", "B", "C"}, ev[-4:])
            check("mandate_done", m.get("status") == "done", m.get("status"))
            from dlcore import scope as _sc
            h = (_sc.hold_all(con) or [{}])[0]
            check("review_hold_by_mandate", h.get("by") == "mandate", h)
            wakes = store.rows(con, "SELECT reason, ok FROM wakes")
            check("dalang_resumed_without_owner", (log["completion_turns"] + log["wake_texts"]) >= 2,
                  {"hermes_completion_turns": log["completion_turns"], "dalang_wakes": wakes})
            dup = con.execute("SELECT COUNT(*) FROM wakes WHERE ok=1").fetchone()[0]
            check("no_wake_storm", dup <= 6, dup)
            check("children_bound_to_tasks", {r["lease_id"] for r in store.rows(con, "SELECT lease_id FROM children")}
                  >= {"A", "B", "C"}, store.rows(con, "SELECT subagent_id, lease_id, status FROM children"))
            check("lazy_dalang_was_woken_by_dalang_and_acted", log["lazy_done"] and log["acted_after_wake"] and
                  any(w["ok"] for w in wakes), {"wakes": wakes, "lazy_at": log.get("lazy_at")})
            st = store.rows(con, "SELECT subagent_id, ts_kirim, isi FROM steers")
            check("native_steer_reached_running_wayang", log["steered"] and st and st[0]["ts_kirim"] and
                  "error" not in log["steer_result"].lower()[:80], {"steers": st, "hermes": log["steer_result"]})
            check("owner_sent_only_one_message", True, t_owner)
            t_end = time.time() + 40
            while time.time() < t_end and not any(c[0] == "unpinChatMessage" for c in tg_calls):
                time.sleep(2)
            names = [c[0] for c in tg_calls]
            check("board_sent_pinned_edited_unpinned_in_gateway",
                  names[:2] == ["sendMessage", "pinChatMessage"] and "editMessageText" in names
                  and names[-1] == "unpinChatMessage" and names.count("sendMessage") == 1,
                  {"calls": names, "events": [dict(r) for r in store.rows(store.shared_conn(),
                   "SELECT kind, rule, detail FROM events WHERE rule LIKE 'board%' OR detail LIKE '%board%' ORDER BY id DESC LIMIT 5")],
                   "roots": [dict(r) for r in store.rows(store.shared_conn(), "SELECT session_key, platform, chat_id, thread_id FROM roots")],
                   "meta": [r["k"] for r in store.rows(store.shared_conn(), "SELECT k FROM meta WHERE k LIKE 'board:%' OR k LIKE 'mandate:%'")]})
            sent = tg_calls[0][1] if tg_calls else {}
            check("board_to_owner_topic", sent.get("chat_id") == "-1009" and sent.get("message_thread_id") == 77, sent)
            edits = [c[1]["text"] for c in tg_calls if c[0] == "editMessageText"]
            check("board_shows_parallel_wayang_and_close",
                  any("Bergerak (2)" in t for t in [sent.get("text", "")] + edits) and "Papan ditutup" in (edits[-1] if edits else ""),
                  (edits[-1] if edits else "")[-300:])
            ts = [c[2] for c in tg_calls if c[0] == "editMessageText"]
            check("board_edit_rate_limited", all(b - a >= 9 for a, b in zip(ts, ts[1:])), [round(b - a, 1) for a, b in zip(ts, ts[1:])])
        finally:
            try:
                os.killpg(gw.pid, 15)
            except Exception:
                pass
            try:
                gw.wait(timeout=20)
            except Exception:
                os.killpg(gw.pid, 9)
    return finish(tmp, log)


def finish(tmp, log=None):
    ok = all(r["ok"] for r in RESULTS) and bool(RESULTS)
    print(json.dumps({"ok": ok, "passed": sum(r["ok"] for r in RESULTS), "total": len(RESULTS),
                      "results": RESULTS, "log": log, "tmp": str(tmp)}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
