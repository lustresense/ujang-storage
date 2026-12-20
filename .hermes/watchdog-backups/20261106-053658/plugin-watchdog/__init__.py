"""Hermes plugin `watchdog`: supervisi worker untuk orchestrator Ujang.

Hook: pre_tool_call (kebijakan), post_tool_call (aktivitas), subagent_start/stop (siklus worker),
pre_llm_call (sampaikan insiden ke Ujang), on_session_finalize/reset (lepas klaim orchestrator).
Perintah slash: /wd (untuk PO). Skill: watchdog:ujang-supervisor.
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from wdcore import VERSION, commands, store  # noqa: E402
from wdcore.engine import Engine  # noqa: E402

log = logging.getLogger("watchdog")
ENGINE: Engine | None = None


def _safe(fn):
    def wrapper(*a, **kw):
        try:
            return fn(*a, **kw)
        except Exception:  # hook watchdog tidak pernah boleh menjatuhkan Hermes
            log.exception("watchdog hook failed")
            return None
    wrapper.__name__ = getattr(fn, "__name__", "wd_hook")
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
        log.exception("watchdog: init DB gagal; hook tetap dipasang dan fail-open")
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
        ctx.register_hook("pre_gateway_dispatch", _safe(eng.pre_gateway_dispatch))
    except Exception:
        log.exception("watchdog: hook pre_gateway_dispatch tidak tersedia (registri root hanya lewat pre_llm_call)")

    def wd_command(raw_args: str = "", session_id: str = "", **kw):
        try:
            ok, sid = eng.po_gate(raw_args or "")
            return commands.slash(raw_args or "", session_id=session_id or sid or "", engine=eng, po_verified=ok)
        except Exception as e:
            return f"watchdog error: {e!r}"

    try:
        ctx.register_command("wd", wd_command, description="Watchdog Ujang: status | roots | hold | unhold | arm | disarm | "
                             "incidents | ack | claim", args_hint="<subcommand>")
    except Exception:
        log.exception("watchdog: register_command gagal")

    skill = _HERE / "skills" / "ujang-supervisor" / "SKILL.md"
    try:
        if skill.exists() and hasattr(ctx, "register_skill"):
            ctx.register_skill("ujang-supervisor", skill,
                               description="Runbook Ujang untuk lease, insiden, HOLD, dan integrasi worker via watchdog")
    except Exception:
        log.exception("watchdog: register_skill gagal")

    try:
        eng.start_wake_thread()
    except Exception:
        log.exception("watchdog: wake thread gagal start")
    log.info("watchdog %s loaded", VERSION)
