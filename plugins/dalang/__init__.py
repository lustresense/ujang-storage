# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Hermes plugin `dalang`: supervisi worker untuk orchestrator.

Hook: pre_tool_call (kebijakan), post_tool_call (aktivitas), subagent_start/stop (siklus worker),
pre_llm_call (sampaikan insiden ke orchestrator), on_session_finalize/reset (lepas klaim orchestrator).
Perintah slash: /dalang (untuk PO). Skill: dalang:mandat.
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import dlhermes  # noqa: E402,F401  (mendaftarkan adapter Hermes)
from dlcore import VERSION, commands, store  # noqa: E402
from dlcore.engine import Engine  # noqa: E402

log = logging.getLogger("dalang")
ENGINE: Engine | None = None


def _safe(fn):
    def wrapper(*a, **kw):
        try:
            return fn(*a, **kw)
        except Exception:  # hook dalang tidak pernah boleh menjatuhkan Hermes
            log.exception("dalang hook failed")
            return None
    wrapper.__name__ = getattr(fn, "__name__", "dl_hook")
    return wrapper


def register(ctx):
    global ENGINE
    try:
        import os
        con = store.init()
        commands.seed_rules(con)
        argv = " ".join(sys.argv)[:160]
        store.heartbeat(con, "plugin_loaded", f"pid={os.getpid()} version={VERSION} argv={argv}")
        # catatan pemuatan per proses; postcheck mencocokkannya dengan rantai proses induk cron
        # (gateway yang benar-benar hidup), bukan menebak dari argv
        store.heartbeat(con, f"load:{os.getpid()}", f"version={VERSION} argv={argv}")
        for (name,) in con.execute("SELECT name FROM heartbeat WHERE name LIKE 'load:%'").fetchall():
            try:
                os.kill(int(name.split(":", 1)[1]), 0)
            except ProcessLookupError:
                con.execute("DELETE FROM heartbeat WHERE name=?", (name,))
            except Exception:
                pass
    except Exception:
        log.exception("dalang: init DB gagal; hook tetap dipasang dan fail-open")
    eng = Engine(ctx)
    ENGINE = eng

    ctx.register_hook("pre_tool_call", eng.pre_tool_call)  # sudah menangkap exception sendiri
    ctx.register_hook("post_tool_call", _safe(eng.post_tool_call))
    ctx.register_hook("subagent_start", _safe(eng.subagent_start))
    ctx.register_hook("subagent_stop", _safe(eng.subagent_stop))
    ctx.register_hook("pre_llm_call", _safe(eng.pre_llm_call))
    ctx.register_hook("on_session_finalize", _safe(eng.on_session_finalize))
    ctx.register_hook("on_session_reset", _safe(eng.on_session_reset))
    try:
        ctx.register_hook("pre_verify", _safe(eng.pre_verify))
    except Exception:
        log.info("dalang: hook pre_verify tidak tersedia di Hermes ini")
    try:
        ctx.register_hook("transform_tool_result", _safe(eng.transform_tool_result))
        eng.transform_available = True
    except Exception:
        log.info("dalang: hook transform_tool_result tidak tersedia (arahan otomatis memakai jalur blokir)")
    try:
        ctx.register_hook("pre_gateway_dispatch", _safe(eng.pre_gateway_dispatch))
    except Exception:
        log.exception("dalang: hook pre_gateway_dispatch tidak tersedia (registri root hanya lewat pre_llm_call)")

    def dalang_command(raw_args: str = "", session_id: str = "", **kw):
        try:
            ok, sid, conv = eng.po_gate(raw_args or "")
            return commands.slash(raw_args or "", session_id=session_id or sid or "", engine=eng, po_verified=ok,
                                  conv=conv)
        except Exception as e:
            return f"dalang error: {e!r}"

    try:
        ctx.register_command("dalang", dalang_command, description="Dalang: status | mandat [stop] | task | hold | unhold | izinkan <kode> | plan | arm | "
                             "disarm | incidents | ack | claim | roots", args_hint="<subcommand>")
    except Exception:
        log.exception("dalang: register_command gagal")

    skill = _HERE / "skills" / "mandat" / "SKILL.md"
    try:
        if skill.exists() and hasattr(ctx, "register_skill"):
            ctx.register_skill("mandat", skill,
                               description="Runbook dalang: menjalankan mandat sampai selesai dengan wayang paralel, "
                                           "task + dependency, bukti, steer dulu stop terakhir, wewenang owner")
    except Exception:
        log.exception("dalang: register_skill gagal")

    try:
        eng.reconcile_after_restart()
    except Exception:
        log.exception("dalang: rekonsiliasi restart gagal")
    try:
        eng.start_wake_thread()
    except Exception:
        log.exception("dalang: wake thread gagal start")
    log.info("dalang %s loaded", VERSION)
