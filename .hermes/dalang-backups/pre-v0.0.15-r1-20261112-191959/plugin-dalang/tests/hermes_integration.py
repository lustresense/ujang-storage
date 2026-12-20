# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Tes integrasi dengan Hermes ASLI (bukan mock): plugin dimuat oleh PluginManager Hermes,
lalu tool call lewat jalur dispatch Hermes (model_tools.handle_function_call).

Dijalankan oleh `dalang acceptance` dengan interpreter Python milik Hermes, di HERMES_HOME
sementara (tidak menyentuh profil produksi). Keluaran: JSON baris terakhir {"ok":..., "results": [...]}.
"""
import json
import os
for _k in ("HERMES_SESSION_KEY", "HERMES_SESSION_ID", "DALANG_SESSION_KEY", "_HERMES_GATEWAY"):  # SESSION_ENV_CLEARED
    os.environ.pop(_k, None)
import shutil
import sys
import tempfile
import time
from pathlib import Path

PLUGIN_SRC = Path(__file__).resolve().parent.parent
results = []


def check(name, cond, detail=""):
    results.append({"test": name, "ok": bool(cond), "detail": str(detail)[:300]})


def main():
    tmp = Path(tempfile.mkdtemp(prefix="wd-hermes-it-"))
    home = tmp / "hermes"
    (home / "plugins").mkdir(parents=True)
    shutil.copytree(PLUGIN_SRC, home / "plugins" / "dalang", ignore=shutil.ignore_patterns("__pycache__"))
    (home / "config.yaml").write_text("plugins:\n  enabled:\n    - dalang\n  disabled: []\n"
                                      "  entries:\n    dalang:\n      allow_gateway_injection: true\n")
    os.environ["HERMES_HOME"] = str(home)
    os.environ.pop("DALANG_HOME", None)
    sys.path.insert(0, str(home / "plugins" / "dalang"))
    from dlcore import commands  # noqa
    commands.init()
    commands.arm(force=True)

    from hermes_cli import plugins as hp
    mgr = hp.get_plugin_manager()
    mgr.discover_and_load(force=True)
    loaded = [n for n in getattr(mgr, "_plugins", {})] if hasattr(mgr, "_plugins") else []
    hooks = getattr(mgr, "_hooks", {})
    check("plugin_loaded", any("dalang" in str(n) for n in loaded) or hooks, loaded)
    for h in ("pre_tool_call", "post_tool_call", "subagent_start", "subagent_stop", "pre_llm_call",
              "pre_gateway_dispatch"):
        cbs = hooks.get(h, []) if isinstance(hooks, dict) else []
        check(f"hook_registered:{h}", len(cbs) > 0, len(cbs))

    # 1. batas keras untuk WORKER lewat jalur dispatch Hermes yang sebenarnya; perintah TIDAK boleh jalan
    import model_tools
    hp.invoke_hook("subagent_start", parent_session_id="it-orch", parent_turn_id="t", parent_subagent_id=None,
                   child_session_id="it-hw-sess", child_subagent_id="it-hw", child_role="leaf", child_goal="tes")
    marker = tmp / "should_not_exist"
    t0 = time.perf_counter()
    out = model_tools.handle_function_call("terminal", {"command": f"pkill -f nothing_here; touch {marker}"},
                                           task_id="it-hw", session_id="it-hw-sess")
    dt = (time.perf_counter() - t0) * 1000
    check("hard_limit_blocked_via_dispatch", "dalang" in str(out) and not marker.exists(), str(out)[:200])
    # 1b. sesi root (chat PO) tidak diblokir dalang untuk perintah yang sama; hanya dicatat
    rm = tmp / "root_marker"
    out = model_tools.handle_function_call("terminal", {"command": f"printenv WD_NO_SUCH_VAR; touch {rm}"},
                                           task_id="it-orch", session_id="it-orch")
    check("root_not_blocked_by_dalang", "dalang:" not in str(out).lower(), str(out)[:200])
    check("hook_latency_ms<1000", dt < 1000, round(dt, 1))

    # 2. perintah aman tetap jalan
    ok_marker = tmp / "ok_marker"
    out = model_tools.handle_function_call("terminal", {"command": f"touch {ok_marker}"},
                                           task_id="it-orch", session_id="it-orch")
    check("safe_command_runs", ok_marker.exists(), str(out)[:200])

    # 3. siklus worker lewat hook Hermes: start -> bind lease -> revoke -> blok
    commands.lease_create("IT1", repo=str(tmp), scope=["src/**"], base_sha="x")
    hp.invoke_hook("subagent_start", parent_session_id="it-orch", parent_turn_id="t", parent_subagent_id=None,
                   child_session_id="it-child", child_subagent_id="it-sub", child_role="leaf",
                   child_goal="[dalang-lease:IT1 gen:1] tes")
    r = commands.lease_show("IT1")
    check("subagent_start_binds_lease", any(b["key"] in ("it-sub", "it-child") for b in r["lease"]["bindings"]),
          r["lease"]["bindings"])
    commands.lease_revoke("IT1", "integrasi")
    time.sleep(1.2)  # cache lease 1 detik
    z = tmp / "zombie_marker"
    out = model_tools.handle_function_call("terminal", {"command": f"touch {z}"}, task_id="it-sub",
                                           session_id="it-child")
    check("revoked_worker_blocked_via_dispatch", not z.exists() and "revoked_lease" in str(out), str(out)[:200])

    # 4. HOLD memblokir delegate_task lewat directive Hermes
    commands.hold("integrasi")
    time.sleep(2.1)
    msg, _ = hp._dispatch_pre_tool_call_hooks("delegate_task", {"goal": "x"}, task_id="it-orch",
                                              session_id="it-orch")
    check("hold_blocks_delegate", msg and "hold_dispatch" in msg, msg)
    commands.unhold()

    # 5. pre_llm_call menyuntikkan konteks hanya untuk orchestrator
    from dlcore import store
    store.open_incident(store.shared_conn(), "it:stall", "A", "stall", "it-sub", "worker macet (tes)")
    res = hp.invoke_hook("pre_llm_call", session_id="it-orch", user_message="halo", conversation_history=[],
                         is_first_turn=False, model="m", platform="telegram")
    txt = " ".join(str(x) for x in res if x)
    check("pre_llm_call_injects_orch", "worker macet" in txt, txt[:200])
    res = hp.invoke_hook("pre_llm_call", session_id="daily-assistant", user_message="halo", conversation_history=[],
                         is_first_turn=False, model="m", platform="telegram")
    check("pre_llm_call_silent_other_sessions", not any(res), res)

    # 6. slash command /dalang terdaftar
    handler = hp.get_plugin_command_handler("dalang")
    check("slash_wd_registered", handler is not None)

    # 6b. registri root dari event gateway ASLI (MessageEvent/SessionSource Hermes) + gerbang PO /dalang unhold
    try:
        from gateway.platforms.base import MessageEvent
        from gateway.session import SessionSource
        from gateway.config import Platform

        class _GW:
            def _session_key_for_source(self, src):
                return f"agent:main:telegram:group:{src.chat_id}:{src.thread_id}"

        class _SS:
            def lookup_by_session_key(self, k):
                return type("E", (), {"session_id": "it-root"})()

        src = SessionSource(platform=Platform.TELEGRAM, chat_id="-100", user_id="111", thread_id="8")
        from dlcore import scope as _sc
        it_conv = _sc.conv_id("agent:main:telegram:group:-100:8")
        commands.hold("integrasi root", conv=it_conv)
        out_fake = handler("unhold") if handler else ""
        check("wd_unhold_rejected_without_po_message", "Ditolak" in str(out_fake), str(out_fake)[:120])
        hp.invoke_hook("pre_gateway_dispatch", event=MessageEvent(text="/dalang unhold", source=src), gateway=_GW(),
                       session_store=_SS())
        out_po = handler("unhold") if handler else ""
        from dlcore import store as _st
        is_root = _st.shared_conn().execute("SELECT 1 FROM roots WHERE session_id='it-root'").fetchone() is not None
        check("wd_unhold_from_po_registers_root", "1 HOLD dilepas" in str(out_po) and is_root
              and not _sc.holds_for(_st.shared_conn(), it_conv), str(out_po)[:120])
        # 0.0.14: HOLD milik percakapan lain tidak dilepas dari percakapan ini, dan tidak memblokir sesi lain
        other = _sc.conv_id("agent:main:telegram:group:-100:99")
        commands.hold("thread lain", by="po", conv=other)
        hp.invoke_hook("pre_gateway_dispatch", event=MessageEvent(text="/dalang unhold", source=src), gateway=_GW(),
                       session_store=_SS())
        out_x = handler("unhold") if handler else ""
        check("hold_scoped_per_conversation", "0 HOLD dilepas" in str(out_x) and bool(_sc.holds_for(_st.shared_conn(), other)),
              str(out_x)[:120])
        free, _ = hp._dispatch_pre_tool_call_hooks("delegate_task", {"goal": "x"}, task_id="it-orch", session_id="it-orch")
        check("other_conversation_hold_does_not_block", not free, free)
        commands.unhold(by="po", conv=other)
    except Exception as e:
        check("wd_unhold_from_po_registers_root", False, repr(e)[:200])

    # 6d. dependensi lease ditegakkan di jalur dispatch Hermes asli (delegate_task dari root)
    try:
        commands.unhold(by="po")
        commands.lease_create("DEP-A", repo=str(tmp / "depwt"), scope=["api/**"], base_sha="x")
        commands.lease_create("DEP-B", repo=str(tmp / "depwt"), scope=["tests/**"], base_sha="x", after=["DEP-A"])
        ovl = commands.lease_create("DEP-X", repo=str(tmp / "depwt"), scope=["api/v2/**"], base_sha="x")
        check("overlap_lease_rejected", not ovl["ok"] and "bertumpuk" in ovl.get("error", ""), ovl.get("error", "")[:120])
        # fungsi yang sama yang dipanggil agent loop Hermes sebelum menjalankan delegate_task
        out = hp.get_pre_tool_call_block_message("delegate_task", {"goal": "[dalang-lease:DEP-B gen:1] tes"},
                                                 task_id="it-orch", session_id="it-orch")
        ok_a = hp.get_pre_tool_call_block_message("delegate_task", {"goal": "[dalang-lease:DEP-A gen:1] api"},
                                                  task_id="it-orch", session_id="it-orch")
        check("dispatch_blocked_until_dependency", "lease_deps" in str(out) and "DEP-A" in str(out) and not ok_a,
              f"B={str(out)[:120]} A={str(ok_a)[:80]}")
        commands.lease_release("DEP-A", "selesai")
        out2 = hp.get_pre_tool_call_block_message("delegate_task", {"goal": "[dalang-lease:DEP-B gen:1] tes"},
                                                  task_id="it-orch", session_id="it-orch")
        check("dispatch_allowed_after_dependency_released", not out2, str(out2)[:120])
    except Exception as e:
        check("dispatch_blocked_until_dependency", False, repr(e)[:200])

    # 6c. mandat: pengemudi dalang membangunkan sesi lewat API injeksi gateway Hermes yang asli
    try:
        from hermes_cli.plugins import get_plugin_manager
        got = []

        def _inj(**kw):
            got.append(kw)
            return True

        owner = object()
        get_plugin_manager().set_gateway_message_injector(owner, _inj)
        eng = next(m.ENGINE for m in list(sys.modules.values())
                   if getattr(m, "ENGINE", None) is not None and hasattr(m.ENGINE, "wake_once"))
        from dlcore import store as _st
        con = _st.shared_conn()
        commands.unhold(by="po")
        con.execute("UPDATE children SET stopped_at=? WHERE stopped_at IS NULL", (time.time(),))
        key = "agent:main:telegram:group:-100:8"
        _st.meta_set(con, "orchestrator", {"session_id": "it-root", "session_key": key, "last_seen": 0})
        mf = tmp / "MANDAT.md"
        mf.write_text("# mandat integrasi\n1. langkah\n")
        _st.meta_set(con, "mandate_session_pending", {"key": key, "sid": "it-root", "ts": time.time()})
        commands.mandate_start(str(mf), goal="integrasi")
        con.execute("UPDATE incidents SET told_orch=?", (time.time(),))
        act = eng.wake_once(now=time.time() + 10000)
        ok = act == "mandate" and got and got[-1].get("session_key") == key and "MANDAT.md" in got[-1].get("content", "")
        check("mandate_wake_via_hermes_injector", bool(ok), f"act={act} got={str(got)[:160]}")
        get_plugin_manager().clear_gateway_message_injector(owner)
        commands.mandate_stop("po")
    except Exception as e:
        check("mandate_wake_via_hermes_injector", False, repr(e)[:200])
    if handler:
        try:
            out = handler("status")
        except TypeError:
            out = handler("status", session_id="it-orch")
        check("slash_wd_status", "dalang" in str(out), str(out)[:200])

    # 6e. 0.0.14: arahan otomatis lewat hook transform_tool_result di jalur dispatch Hermes asli
    try:
        from dlcore import tasks as _tk
        (tmp / "twt" / "src").mkdir(parents=True, exist_ok=True)
        r = _tk.add("IT-T", "tugas transform", str(tmp / "twt"), ["src/**"], worktree=str(tmp / "twt"),
                    acceptance=f"test -f {tmp / 'twt' / 'src' / 'ok'}", no_git=True, base_sha="x")
        hp.invoke_hook("subagent_start", parent_session_id="it-orch", parent_turn_id="t", parent_subagent_id=None,
                       child_session_id="it-child-t", child_subagent_id="it-sub-t", child_role="leaf",
                       child_goal="[dalang-lease:IT-T gen:1] tes")
        out1 = model_tools.handle_function_call("write_file", {"path": str(tmp / "twt" / "docs" / "luar.md"), "content": "x"},
                                                task_id="it-sub-t", session_id="it-child-t")   # shadow: lolos, tapi diarahkan
        check("auto_steer_in_tool_result", r.get("ok") and "di luar wilayahmu" in str(out1), str(out1)[-260:])
        out2 = model_tools.handle_function_call("write_file", {"path": str(tmp / "twt" / "src" / "ok"), "content": "x"},
                                                task_id="it-sub-t", session_id="it-child-t")
        check("auto_steer_not_repeated", "di luar wilayahmu" not in str(out2), str(out2)[-200:])
        out3 = model_tools.handle_function_call("terminal", {"command": "true"}, task_id="it-orch", session_id="it-orch")
        check("root_result_untouched", "[dalang]" not in str(out3) and "_dalang" not in str(out3), str(out3)[-200:])
    except Exception as e:
        check("auto_steer_in_tool_result", False, repr(e)[:300])

    # 7. skill terdaftar
    skills = getattr(mgr, "_plugin_skills", {})
    check("skill_registered", "dalang:mandat" in skills, list(skills)[:5])

    # 8. kill switch: DISABLED -> diam total
    commands.disarm("tes")
    m2 = tmp / "disabled_marker"
    out = model_tools.handle_function_call("terminal", {"command": f"printenv WD_NO_SUCH_VAR; touch {m2}"},
                                           task_id="it-hw", session_id="it-hw-sess")
    # fail-open = dalang tidak memblokir (approval bawaan Hermes boleh menahan perintah; itu bukan dalang)
    check("disabled_is_fail_open", m2.exists() or "dalang" not in str(out).lower(), str(out)[:200])
    # kontrol: saat aktif, perintah yang sama HARUS diblokir dalang
    commands.arm(force=True)
    m3 = tmp / "armed_marker"
    out = model_tools.handle_function_call("terminal", {"command": f"printenv WD_NO_SUCH_VAR; touch {m3}"},
                                           task_id="it-hw", session_id="it-hw-sess")
    check("armed_blocks_same_command", not m3.exists() and "dalang" in str(out).lower(), str(out)[:200])
    commands.disarm("tes")
    commands.arm(force=True)

    shutil.rmtree(tmp, ignore_errors=True)
    ok = all(r["ok"] for r in results)
    print(json.dumps({"ok": ok, "passed": sum(r["ok"] for r in results), "total": len(results), "results": results}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
