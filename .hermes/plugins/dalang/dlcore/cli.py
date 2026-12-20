# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""dalang: CLI dalang. Keluaran selalu JSON (mudah dibaca agent)."""
from __future__ import annotations

import argparse
import json
import sys

from . import VERSION, commands, scope, store, tick


def _p(obj) -> int:
    print(json.dumps(obj, indent=2, ensure_ascii=False, default=str))
    if isinstance(obj, dict) and obj.get("ok") is False:
        return 3
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="dalang", description=f"Dalang {VERSION}")
    ap.add_argument("--version", action="version", version=f"dalang {VERSION}")
    sp = ap.add_subparsers(dest="cmd", required=True)

    sp.add_parser("init")
    sp.add_parser("status")
    sp.add_parser("doctor")
    sp.add_parser("selftest")
    sp.add_parser("acceptance")
    sp.add_parser("postcheck")
    a = sp.add_parser("arm"); a.add_argument("--force", action="store_true")
    a = sp.add_parser("disarm"); a.add_argument("reason", nargs="?", default="")
    a = sp.add_parser("hold"); a.add_argument("reason", nargs="?", default="")
    sp.add_parser("unhold")
    sp.add_parser("team")
    mg = sp.add_parser("msg").add_subparsers(dest="gcmd", required=True)
    a = mg.add_parser("send"); a.add_argument("ke"); a.add_argument("isi", nargs="?", default="")
    a.add_argument("--task", default=""); a.add_argument("--action", default="text",
                                                         help="text | HANDOFF | REVIEW_REQUEST | TASK_COMPLETED | BLOCKER_ALERT")
    a.add_argument("--summary", default=""); a.add_argument("--evidence-cmd", default="")
    a.add_argument("--evidence-out", default=""); a.add_argument("--artifact", action="append", default=[])
    a = mg.add_parser("inbox"); a.add_argument("--all", action="store_true"); a.add_argument("--json", action="store_true")
    a = mg.add_parser("reply"); a.add_argument("id", type=int); a.add_argument("isi")
    pl = sp.add_parser("plan").add_subparsers(dest="plcmd", required=True)
    a = pl.add_parser("submit"); a.add_argument("id"); a.add_argument("text", nargs="?", default="")
    a.add_argument("--file", default="")
    a = pl.add_parser("approve"); a.add_argument("id"); a.add_argument("--note", default="")
    a = pl.add_parser("reject"); a.add_argument("id"); a.add_argument("--note", default="")
    wy = sp.add_parser("wayang").add_subparsers(dest="wcmd", required=True)
    a = wy.add_parser("note"); a.add_argument("id"); a.add_argument("text")
    rp = sp.add_parser("report").add_subparsers(dest="rcmd", required=True)
    a = rp.add_parser("drift"); a.add_argument("--days", type=int, default=7)
    for nm in ("mandat", "mandate"):
        mp = sp.add_parser(nm).add_subparsers(dest="mcmd", required=True)
        a = mp.add_parser("start"); a.add_argument("file"); a.add_argument("--goal", default="")
        a.add_argument("--acceptance", default="", help="perintah bukti akhir mandat (exit 0 = lulus)")
        a = mp.add_parser("progress"); a.add_argument("note")
        a.add_argument("--evidence", default="", help="perintah bukti yang dijalankan Dalang")
        a.add_argument("--cwd", default="")
        a = mp.add_parser("done"); a.add_argument("summary")
        a = mp.add_parser("review"); a.add_argument("summary")
        a.add_argument("--evidence", required=True); a.add_argument("--cwd", default="")
        mp.add_parser("status")
        mp.add_parser("show")
    tp = sp.add_parser("task").add_subparsers(dest="tcmd", required=True)
    a = tp.add_parser("distill")
    a.add_argument("file", help="JSON: {tasks:[{id,title,repo,scope,acceptance,context,steps,allow,forbid,report,...}]}")
    a.add_argument("--apply", action="store_true", help="buat semua task secara terkontrol setelah validasi")
    a = tp.add_parser("add")
    a.add_argument("id"); a.add_argument("--title", default=""); a.add_argument("--repo", required=True)
    a.add_argument("--worktree", default=""); a.add_argument("--scope", action="append", default=[])
    a.add_argument("--protected", action="append", default=[]); a.add_argument("--allow-push", action="store_true")
    a.add_argument("--acceptance", required=True); a.add_argument("--after", action="append", default=[])
    a.add_argument("--no-git", action="store_true"); a.add_argument("--base-sha", default="")
    a.add_argument("--desc", default="", help="rincian tugas untuk wayang")
    a.add_argument("--peran", default="", help="nama peran (berkas <DALANG_HOME>/peran/<nama>.md)")
    a.add_argument("--plan-approval", action="store_true", help="wayang wajib mengirim rencana dulu")
    a.add_argument("--budget-calls", type=int, default=0); a.add_argument("--budget-minutes", type=int, default=0)
    a.add_argument("--force-big", action="store_true", help="lewati batas ukuran task")
    tp.add_parser("plan")
    a = tp.add_parser("status"); a.add_argument("id")
    a = tp.add_parser("propose"); a.add_argument("title"); a.add_argument("--detail", default="")
    a = tp.add_parser("show"); a.add_argument("id")
    a = tp.add_parser("done"); a.add_argument("id")
    a = tp.add_parser("cancel"); a.add_argument("id"); a.add_argument("--reason", default="")
    a = sp.add_parser("claim"); a.add_argument("session_id"); a.add_argument("--session-key", default="")

    lp = sp.add_parser("lease").add_subparsers(dest="lcmd", required=True)
    a = lp.add_parser("create")
    a.add_argument("id"); a.add_argument("--repo", required=True); a.add_argument("--worktree", default="")
    a.add_argument("--scope", action="append", default=[], help="glob relatif repo, bisa diulang")
    a.add_argument("--protected", action="append", default=[])
    a.add_argument("--allow-push", action="store_true")
    a.add_argument("--acceptance", default="", help="perintah verifikasi; selesai = exit 0")
    a.add_argument("--goal", default=""); a.add_argument("--base-sha", default="")
    a.add_argument("--after", action="append", default=[], help="lease yang harus selesai dulu (bisa diulang)")
    a = lp.add_parser("list"); a.add_argument("--all", action="store_true")
    lp.add_parser("plan")
    a = lp.add_parser("show"); a.add_argument("id")
    for n in ("revoke", "release", "reissue", "reconcile"):
        a = lp.add_parser(n); a.add_argument("id"); a.add_argument("--reason", default="")
    a = lp.add_parser("bind"); a.add_argument("id"); a.add_argument("key")

    a = sp.add_parser("brief"); a.add_argument("id")
    a = sp.add_parser("integrate-check"); a.add_argument("id"); a.add_argument("--ref", default="HEAD")
    a = sp.add_parser("verify"); a.add_argument("id")

    a = sp.add_parser("incidents"); a.add_argument("--all", action="store_true")
    a = sp.add_parser("ack"); a.add_argument("which"); a.add_argument("--close", action="store_true")
    a = sp.add_parser("events"); a.add_argument("--limit", type=int, default=30); a.add_argument("--rule", default="")
    a = sp.add_parser("fp"); a.add_argument("event_id", type=int); a.add_argument("--reason", default="")

    pp = sp.add_parser("policy").add_subparsers(dest="pcmd", required=True)
    pp.add_parser("show")
    a = pp.add_parser("set-mode"); a.add_argument("rule"); a.add_argument("mode"); a.add_argument("--reason", default="")
    a = pp.add_parser("promote-check"); a.add_argument("--apply", action="store_true")

    sp.add_parser("tick")
    sp.add_parser("context")

    ns = ap.parse_args(argv)
    c = ns.cmd
    try:        # siapa yang menjalankan perintah ini (dicatat hook dari identitas harness)
        import sys as _sys
        scope.CALLER.clear()
        scope.CALLER.update(scope.caller_resolve(store.shared_conn(), list(argv) if argv is not None else _sys.argv[1:]))
    except Exception:
        pass
    who = scope.CALLER.get("lease") if scope.CALLER.get("child") else "dalang"
    if c == "init":
        return _p(commands.init())
    if c == "status":
        return _p(commands.status())
    if c == "doctor":
        d = commands.doctor()
        _p(d)
        return 0 if d["ok"] else 3
    if c == "selftest":
        return _p(commands.selftest())
    if c == "acceptance":
        return _p(commands.acceptance())
    if c == "postcheck":
        txt, ok = commands.postcheck()
        print(txt)
        return 0 if ok else 3
    if c == "arm":
        return _p(commands.arm(ns.force))
    if c == "disarm":
        return _p(commands.disarm(ns.reason))
    if c == "hold":
        return _p(commands.hold(ns.reason))
    if c == "unhold":
        r = commands.unhold(by="orchestrator")
        _p(r)
        return 0 if r["ok"] else 4
    if c == "task":
        from . import tasks as _t
        tc = ns.tcmd
        if tc == "distill":
            from . import delegation as _dg
            try:
                with open(ns.file, encoding="utf-8") as src:
                    proposal = json.load(src)
            except (OSError, ValueError) as ex:
                return _p({"ok": False, "error": str(ex)})
            return _p(_dg.apply_plan(proposal) if ns.apply else _dg.validate_plan(proposal))
        if tc == "add":
            return _p(_t.add(ns.id, ns.title, ns.repo, ns.scope, worktree=ns.worktree, acceptance=ns.acceptance,
                             after=ns.after, protected=ns.protected, allow_push=ns.allow_push, no_git=ns.no_git,
                             base_sha=ns.base_sha, description=ns.desc, peran=ns.peran,
                             plan_approval=ns.plan_approval, budget_calls=ns.budget_calls,
                             budget_minutes=ns.budget_minutes, force_big=ns.force_big))
        if tc == "plan":
            return _p({"ok": True, "tasks": _t.plan(), "why_idle": commands.why_idle()})
        if tc == "status":
            from . import status as _st
            return _p(_st.worker_status(ns.id))
        if tc == "propose":
            return _p(_t.propose(ns.title, ns.detail))
        if tc == "show":
            r = _t.get(ns.id)
            return _p({"ok": bool(r), "task": r} if r else {"ok": False, "error": "tidak ada"})
        if tc == "done":
            return _p(_t.done(ns.id))
        if tc == "cancel":
            return _p(_t.cancel(ns.id, ns.reason))
    if c == "team":
        from . import status as _st
        con = store.shared_conn()
        m = scope.mandate_get(con, scope.current_conv(con)) or {}
        return _p({"ok": True, "mandate": m.get("id", ""), "panel": _st.panel(con, m.get("id") or "")})
    if c == "msg":
        from . import mailbox as _mb
        con = store.shared_conn()
        conv = scope.current_conv(con)
        if ns.gcmd == "send":
            payload = None
            if ns.action != "text":
                payload = {"summary": ns.summary or ns.isi, "evidence_command": ns.evidence_cmd,
                           "evidence_output": ns.evidence_out, "modified_artifacts": ns.artifact}
            r = _mb.send(con, who or "dalang", ns.ke, ns.isi, jenis=ns.action, task_id=ns.task, payload=payload, conv=conv)
        elif ns.gcmd == "reply":
            o = con.execute("SELECT dari, task_id, mandate_id FROM messages WHERE id=?", (ns.id,)).fetchone()
            if not o:
                return _p({"ok": False, "error": "pesan tidak ada"})
            r = _mb.send(con, who or "dalang", o["dari"], ns.isi, task_id=o["task_id"], reply_to=ns.id, conv=conv,
                         mandate_id=o["mandate_id"])
        else:
            rows = _mb.inbox(con, who or "dalang", ns.all)
            return _p({"ok": True, "untuk": who or "dalang",
                       "pesan": [_mb.as_protocol(x) if ns.json and x["jenis"] in _mb.ACTIONS else _mb.fmt(x) for x in rows]})
        if r.get("ok") and r.get("ke") == "dalang" and r.get("mandate_id"):
            k = "wake_pending:" + r["mandate_id"]
            if not store.meta_get(con, k):
                import time as _time
                store.meta_set(con, k, {"ts": _time.time(), "reason": "pesan"})
        return _p(r)
    if c == "plan":
        if ns.plcmd == "submit":
            txt = ns.text
            if ns.file:
                try:
                    txt = open(ns.file, encoding="utf-8").read()
                except Exception as e:
                    return _p({"ok": False, "error": f"tidak bisa membaca {ns.file}: {e}"})
            r = commands.plan_submit(ns.id, txt)
            if r.get("ok"):
                con = store.shared_conn()
                m = scope.mandate_of_task(con, ns.id) or {}
                if m.get("id") and not store.meta_get(con, "wake_pending:" + m["id"]):
                    import time as _time
                    store.meta_set(con, "wake_pending:" + m["id"], {"ts": _time.time(), "reason": "pesan"})
            return _p(r)
        return _p(commands.plan_decide(ns.id, ns.plcmd == "approve", ns.note))
    if c == "wayang":
        from . import tasks as _t
        return _p(_t.note(ns.id, ns.text))
    if c == "report":
        return _p(commands.report_drift(ns.days))
    if c in ("mandate", "mandat"):
        m = ns.mcmd
        if m == "start":
            if scope.CALLER.get("child"):
                return _p({"ok": False, "error": "wayang tidak boleh memulai mandat"})
            return _p(commands.mandate_start(ns.file, ns.goal, ns.acceptance))
        if m == "progress":
            return _p(commands.mandate_progress(ns.note, ns.evidence, ns.cwd))
        if m == "done":
            return _p(commands.mandate_done(ns.summary))
        if m == "review":
            return _p(commands.mandate_review(ns.summary, ns.evidence, ns.cwd))
        if ns.mcmd == "show":
            m = commands.mandate_status().get("mandate") or {}
            try:
                txt = open(m.get("file") or "").read() if m.get("file") else ""
            except Exception as e:
                txt = f"(tidak bisa membaca file mandat: {e})"
            return _p({"ok": bool(m), "mandate": m, "text": txt[:20000]})
        return _p(commands.mandate_status())
    if c == "claim":
        return _p(commands.claim(ns.session_id, ns.session_key))
    if c == "lease":
        l = ns.lcmd
        if l == "create":
            return _p(commands.lease_create(ns.id, ns.repo, ns.scope, ns.worktree, ns.protected, ns.allow_push,
                                            ns.acceptance, ns.goal, ns.base_sha, ns.after))
        if l == "plan":
            return _p(commands.lease_plan())
        if l == "list":
            return _p(commands.lease_list(ns.all))
        if l == "show":
            return _p(commands.lease_show(ns.id))
        if l == "revoke":
            return _p(commands.lease_revoke(ns.id, ns.reason))
        if l == "release":
            return _p(commands.lease_release(ns.id, ns.reason))
        if l == "reissue":
            return _p(commands.lease_reissue(ns.id, ns.reason))
        if l == "reconcile":
            return _p(commands.lease_reconcile(ns.id))
        if l == "bind":
            return _p(commands.bind(ns.id, ns.key))
    if c == "brief":
        r = commands.brief(ns.id)
        if r["ok"]:
            print(r["text"])
            return 0
        return _p(r)
    if c == "integrate-check":
        return _p(commands.integrate_check(ns.id, ns.ref))
    if c == "verify":
        return _p(commands.verify(ns.id))
    if c == "incidents":
        return _p(commands.incidents(not ns.all))
    if c == "ack":
        return _p(commands.ack(ns.which, ns.close))
    if c == "events":
        return _p(commands.events(ns.limit, ns.rule))
    if c == "fp":
        return _p(commands.mark_fp(ns.event_id, ns.reason))
    if c == "policy":
        if ns.pcmd == "show":
            from . import policy as pm
            return _p(pm.load_policy())
        if ns.pcmd == "set-mode":
            return _p(commands.set_mode(ns.rule, ns.mode, ns.reason))
        if ns.pcmd == "promote-check":
            return _p(commands.promotion_check(apply=ns.apply))
    if c == "tick":
        out = tick.run()
        if out:
            print(out)
        return 0
    if c == "context":
        from .engine import Engine
        print(Engine().pending_context(mark=False))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
