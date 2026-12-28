# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Task mandat (0.0.13): daftar tugas yang disusun dalang, disimpan di DB supaya tahan compaction.

Satu task = satu lease (id sama). Dependency memakai `leases.after_json`. Wayang yang mengerjakan task dikenali dari
binding lease (token `[dalang-lease:ID gen:N]` di brief + hook subagent_start). Tidak ada scheduler kedua: dalang yang
menurunkan wayang lewat tool spawn milik harness; modul ini hanya menghitung siapa siap, menyimpan status, dan
menegakkan bukti sebelum task dianggap selesai.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import time
from typing import Any, Optional

from . import adapter as _adapter, runner, scope, store

TERMINAL = {"DONE", "CANCELLED"}

# perintah acceptance yang selalu lolos = bukan bukti
_TRIVIAL = re.compile(r"^\s*(true|:|exit\s+0|echo\b.*|printf\b.*|/bin/true|test\s+1\s*(-eq|=)\s*1|\[\s*1\s*(-eq|=)\s*1\s*\])"
                      r"\s*(;?\s*(true|:|exit\s+0))?\s*;?\s*$", re.I)


def trivial_acceptance(cmd: str) -> bool:
    c = (cmd or "").strip()
    if not c:
        return True
    if _TRIVIAL.match(c):
        return True
    # `cmd || true` dan `cmd; true` membuat apa pun lolos
    if re.search(r"(\|\|\s*(true|:|exit\s+0)\s*$)|(;\s*(true|:|exit\s+0)\s*$)", c):
        return True
    return False


def _con():
    return store.shared_conn()


def _mandate(con, conv: str = "") -> dict:
    return scope.mandate_get(con, scope.current_conv(con, conv)) or {}


def _note(row) -> dict:
    try:
        return json.loads(row["note"] or "{}")
    except Exception:
        return {}


_EXT = (".py", ".js", ".ts", ".tsx", ".jsx", ".sh", ".json", ".yaml", ".yml", ".toml", ".md", ".go", ".rs", ".sql",
        ".cfg", ".ini", ".txt", ".html", ".css")


def acc_paths(acceptance: str, scope_globs: list) -> list:
    """Berkas/folder yang dipakai perintah acceptance dan TIDAK termasuk wilayah task. Wayang yang mengubahnya
    berarti mengubah bukti, bukan pekerjaan (rule test_tamper)."""
    from . import rules
    try:
        toks = shlex.split(acceptance or "")
    except ValueError:
        toks = (acceptance or "").split()
    out = []
    for i, t in enumerate(toks):
        t = t.split("::", 1)[0].strip()
        if not t or t.startswith(("-", "/", "~", "$")) or "=" in t or any(ch in t for ch in "|&;<>(){}*?"):
            continue
        looks = ("/" in t and not t.startswith(".")) or t.lower().endswith(_EXT)
        if not looks or (i == 0 and "/" not in t):
            continue
        t = t.rstrip("/")
        if rules.any_match(t, scope_globs) or any(g.rstrip("/*").startswith(t + "/") or g.rstrip("/*") == t
                                                    for g in scope_globs):
            continue
        out += [t] if t.lower().endswith(_EXT) else [t, t + "/**"]
    return list(dict.fromkeys(out))[:12]


def _role_text(peran: str) -> str:
    """Isi peran: berkas `<DALANG_HOME>/peran/<nama>.md` (tanpa frontmatter), atau kosong."""
    if not peran or not re.fullmatch(r"[A-Za-z0-9_.-]{1,40}", peran):
        return ""
    from . import paths
    try:
        txt = (paths.dl_home() / "peran" / f"{peran}.md").read_text(encoding="utf-8")
    except Exception:
        return ""
    if txt.startswith("---"):
        txt = txt.split("---", 2)[-1]
    return txt.strip()[:1500]


def add(tid: str, title: str, repo: str, scope: list, worktree: str = "", acceptance: str = "",
        after: Optional[list] = None, protected: Optional[list] = None, allow_push: bool = False,
        no_git: bool = False, base_sha: str = "", description: str = "", peran: str = "", plan_approval: bool = False,
        budget_calls: int = 0, budget_minutes: int = 0, force_big: bool = False, conv: str = "") -> dict:
    from . import commands, gates, policy as pol_mod
    scope_globs = scope
    from . import scope as _sc
    if trivial_acceptance(acceptance):
        return {"ok": False, "error": "acceptance wajib berupa perintah yang benar-benar membuktikan hasil "
                                      "(mis. `pytest tests/x`, `test -s out/laporan.md`). `true`, `echo`, `|| true` "
                                      "tidak diterima karena selalu lolos."}
    if len(description or "") > 4000:
        return {"ok": False, "error": "Rincian task terlalu panjang (>4000 karakter). Pecah menjadi microtask; jangan dipotong."}
    con = _con()
    conv = _sc.current_conv(con, conv)
    m = _sc.mandate_get(con, conv) or {}
    pol = pol_mod.load_policy()
    tk = pol.get("task", {})
    from . import rules as _rules
    hv = _rules.heavy_match(acceptance, (pol.get("build") or {}).get("heavy_patterns") or [])
    if hv:
        return {"ok": False, "error": f"acceptance task tidak boleh berupa build/dev server (`{hv}`): bukti task "
                                      "dijalankan otomatis tiap wayang selesai, jadi build bisa jalan serentak. Pakai "
                                      "lint/tes ringan untuk berkas task ini. Build penuh cukup sekali sebagai "
                                      "acceptance mandat (`dalang mandat start ... --acceptance \"npm run build\"`)."}
    if not force_big:
        mg = int(tk.get("max_scope_globs", 2) or 0)
        if mg and len(scope_globs or []) > mg:
            return {"ok": False, "error": f"task terlalu lebar: {len(scope_globs)} pola scope (maks {mg}). Pecah jadi "
                                          "beberapa task kecil (satu tujuan, satu wilayah). Bila memang harus "
                                          "satu task: --force-big."}
        mf = int(tk.get("max_scope_files", 10) or 0)
        if mf and not no_git and scope_globs:
            r = runner.git(worktree or repo, "ls-files", "--", *scope_globs, timeout=30)
            n = len([x for x in r.out.splitlines() if x.strip()]) if r.ok else 0
            if n > mf:
                return {"ok": False, "error": f"task terlalu besar: scope mengenai {n} berkas (maks {mf}). Persempit "
                                              "scope atau pecah task. Bila memang harus satu task: --force-big."}
    g = gates.run(con, "task_created", {"task": tid, "title": title, "scope": scope_globs, "acceptance": acceptance,
                                        "mandate": m.get("id", ""), "repo": repo, "worktree": worktree or repo})
    if not g["ok"]:
        return {"ok": False, "error": "ditolak gerbang owner (task_created): " + (g.get("feedback") or "")[:400]}
    ap = acc_paths(acceptance, scope_globs)
    r = commands.lease_create(tid, repo, scope_globs, worktree=worktree, protected=protected, allow_push=allow_push,
                              acceptance=acceptance, goal=title, base_sha=base_sha, after=after)
    if not r.get("ok"):
        return r
    t = time.time()
    mid = m.get("id", "") if m.get("status") == "active" else ""
    con.execute("UPDATE leases SET mandate_id=? WHERE id=?", (mid, tid))
    n = (con.execute("SELECT COALESCE(MAX(nomor),0) FROM tasks WHERE mandate_id=?", (mid,)).fetchone()[0] or 0) + 1
    con.execute("INSERT INTO tasks(id,mandate_id,nomor,title,status,created_at,updated_at,note,description,peran,"
                "plan_approval,budget_calls,budget_minutes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (tid, mid, n, title[:300], "WAITING", t, t, json.dumps({"no_git": bool(no_git), "acc_paths": ap}),
                 (description or ""), peran or "", int(bool(plan_approval)), int(budget_calls or 0),
                 int(budget_minutes or 0)))
    refresh(con)
    store.add_event(con, "info", "task_add", "", "logged", detail={"task": tid, "nomor": n, "after": after or [],
                                                                  "mandate": mid})
    row = get(tid)
    return {"ok": True, "task": row, "brief": commands.brief(tid)["text"],
            "next": f"Turunkan wayang untuk task yang READY, SATU task per panggilan {_adapter.get().spawn_name()}, "
                    "dengan brief di atas di awal goal (baris [dalang-lease:...] wajib ikut)."}


def get(tid: str) -> Optional[dict]:
    con = _con()
    refresh(con)
    r = con.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
    if not r:
        return None
    d = dict(r)
    d["note"] = _note(r)
    return d


def refresh(con=None) -> None:
    """Hitung ulang status task yang belum selesai dari lease, dependency, dan wayang yang berjalan."""
    from . import commands
    con = con or _con()
    for r in store.rows(con, "SELECT id,status FROM tasks WHERE status NOT IN ('DONE','CANCELLED','FAILED')"):
        lease = con.execute("SELECT status FROM leases WHERE id=?", (r["id"],)).fetchone()
        running = con.execute("SELECT COUNT(*) FROM children WHERE lease_id=? AND stopped_at IS NULL",
                              (r["id"],)).fetchone()[0]
        if lease and lease["status"] == "QUARANTINED":
            new = "QUARANTINED"
        elif running:
            new = "RUNNING"
        elif r["status"] in ("RESULT",):
            new = "RESULT"
        elif commands.lease_waiting_on(r["id"]):
            new = "WAITING"
        else:
            new = "READY"
        if new != r["status"]:
            con.execute("UPDATE tasks SET status=?, updated_at=? WHERE id=?", (new, time.time(), r["id"]))


def mark_result(lease_id: str) -> Optional[dict]:
    """Wayang untuk task ini berhenti: hasilnya menunggu dibuktikan (otomatis oleh Dalang, atau `dalang task done`)."""
    con = _con()
    r = con.execute("SELECT * FROM tasks WHERE id=?", (lease_id,)).fetchone()
    if not r or r["status"] in TERMINAL:
        return None
    still = con.execute("SELECT COUNT(*) FROM children WHERE lease_id=? AND stopped_at IS NULL",
                        (lease_id,)).fetchone()[0]
    if still:
        return None
    con.execute("UPDATE tasks SET status='RESULT', verify_state='pending', updated_at=? WHERE id=?",
                (time.time(), lease_id))
    return dict(r)


_ALL = object()


def plan(con=None, mandate_id: Any = None) -> list:
    """Task milik satu mandat. Bawaan: mandat percakapan yang sedang berjalan. Tanpa mandat: task lepas saja."""
    con = con or _con()
    refresh(con)
    if mandate_id is None:
        mandate_id = _mandate(con).get("id", "")
    out = []
    if mandate_id is _ALL:
        q, a = "SELECT * FROM tasks WHERE status NOT IN ('DONE','CANCELLED') ORDER BY created_at", ()
    elif mandate_id:
        q, a = "SELECT * FROM tasks WHERE mandate_id=? ORDER BY nomor", (mandate_id,)
    else:
        q, a = "SELECT * FROM tasks WHERE mandate_id='' AND status NOT IN ('DONE','CANCELLED') ORDER BY created_at", ()
    for r in store.rows(con, q, a):
        lease = con.execute("SELECT after_json, gen FROM leases WHERE id=?", (r["id"],)).fetchone()
        wayang = [w["subagent_id"] for w in store.rows(
            con, "SELECT subagent_id FROM children WHERE lease_id=? AND stopped_at IS NULL", (r["id"],))]
        out.append({"id": r["id"], "nomor": r["nomor"], "title": r["title"], "status": r["status"],
                    "after": json.loads(lease["after_json"] or "[]") if lease else [],
                    "gen": lease["gen"] if lease else None, "wayang": wayang, "peran": r.get("peran", ""),
                    "verify_state": r.get("verify_state", ""), "blocker": r.get("blocker", "")})
    return out


def counts(con=None, mandate_id: Any = None) -> dict:
    p = plan(con, mandate_id)
    c = {}
    for t in p:
        c[t["status"]] = c.get(t["status"], 0) + 1
    c["total"] = len(p)
    return c


def _owner_check(con, r: dict) -> str:
    """Perintah dari percakapan lain, atau dari wayang yang bukan pemilik task, ditolak."""
    c = scope.CALLER
    if not c:
        return ""
    if c.get("child") and c.get("lease") and c.get("lease") != r["id"]:
        return f"task {r['id']} bukan milikmu (kamu mengerjakan {c.get('lease')})."
    if c.get("conv") and r.get("mandate_id"):
        m = scope.mandate_by_id(con, r["mandate_id"])
        if m and m.get("conv") and m["conv"] not in (c["conv"], scope.LOCAL):
            return f"task {r['id']} milik mandat percakapan lain; tidak bisa diubah dari sini."
    return ""


def done(tid: str, auto: bool = False) -> dict:
    """Tutup task HANYA dengan bukti mesin: acceptance lulus + (bila git) diff sesuai scope, commit bertrailer,
    + gerbang owner `task_completed` bila ada."""
    from . import commands, gates
    con = _con()
    r = get(tid)
    if not r:
        return {"ok": False, "error": f"task {tid} tidak ada"}
    if r["status"] in TERMINAL:
        return {"ok": True, "task": r, "note": "sudah selesai"}
    if not auto:
        err = _owner_check(con, r)
        if err:
            return {"ok": False, "error": err}
    running = con.execute("SELECT COUNT(*) FROM children WHERE lease_id=? AND stopped_at IS NULL", (tid,)).fetchone()[0]
    caller_child = scope.CALLER.get("child") if not auto else ""
    if running and not (caller_child and running == 1):
        return {"ok": False, "error": f"wayang untuk {tid} masih bergerak; tunggu selesai atau stop dulu"}
    reasons = []
    v = commands.verify(tid)
    if not v.get("ok"):
        reasons.append(f"acceptance gagal (exit {v.get('exit_code')}): {str(v.get('error') or v.get('tail') or '')[-300:]}")
    ic = None
    if not r["note"].get("no_git"):
        ic = commands.integrate_check(tid, ref=r["note"].get("commit") or "HEAD")
        if not ic.get("ok"):
            reasons += ic.get("reasons") or ["integrate-check gagal"]
    if not reasons:
        lease = con.execute("SELECT repo, worktree FROM leases WHERE id=?", (tid,)).fetchone()
        g = gates.run(con, "task_completed", {"task": tid, "title": r["title"], "mandate": r.get("mandate_id", ""),
                                              "repo": lease["repo"] if lease else "",
                                              "worktree": (lease["worktree"] or lease["repo"]) if lease else "",
                                              "verify": {"exit_code": v.get("exit_code"), "tail": v.get("tail", "")[-400:]}})
        if not g["ok"]:
            reasons.append("gerbang owner (task_completed) menolak: " + (g.get("feedback") or "")[:300])
    conv = (scope.mandate_by_id(con, r.get("mandate_id", "")) or {}).get("conv", "")
    last = con.execute("SELECT id FROM attempts WHERE task_id=? ORDER BY id DESC LIMIT 1", (tid,)).fetchone()
    if reasons:
        con.execute("UPDATE tasks SET status=CASE WHEN ?>0 THEN status ELSE 'RESULT' END, verify_state='failed', "
                    "updated_at=? WHERE id=?", (running, time.time(), tid))
        if last:
            con.execute("UPDATE attempts SET hasil='rejected', alasan=? WHERE id=?", ("; ".join(reasons)[:500], last["id"]))
        kind = "false_done" if auto else "task_reject"
        store.open_incident(con, f"{kind}:{tid}", "B", kind, tid, "; ".join(reasons)[:500], conv)
        return {"ok": False, "task": tid, "reasons": reasons,
                "next": "Perbaiki lalu `dalang task done` lagi." if caller_child else
                        "Steer/turunkan ulang wayang untuk memperbaiki (sertakan alasan di atas), lalu "
                        "`dalang task done` lagi."}
    commands.lease_release(tid, "task selesai dengan bukti")
    t = time.time()
    con.execute("UPDATE tasks SET status='DONE', verify_state='verified', blocker='', updated_at=?, done_at=? WHERE id=?",
                (t, t, tid))
    if last:
        con.execute("UPDATE attempts SET hasil='verified', selesai=COALESCE(selesai,?) WHERE id=?", (t, last["id"]))
    con.execute("UPDATE incidents SET status='closed', updated_at=? WHERE status='open' AND dedupe IN (?,?)",
                (t, f"false_done:{tid}", f"task_reject:{tid}"))
    refresh(con)
    m = scope.mandate_by_id(con, r.get("mandate_id", "")) or {}
    if m.get("status") == "active":
        m["progress"] = int(m.get("progress", 0)) + 1
        m["last_progress"] = t
        m["continues_since_progress"] = 0
        m["last_note"] = f"task {tid} selesai (terbukti)"
        m["last_evidence_ts"] = t
        scope.mandate_set(con, m)
    store.add_event(con, "info", "task_done", "", "logged", detail={"task": tid, "verify_sha": v.get("sha256"),
                                                                   "auto": auto})
    ready = [x["id"] for x in plan(con, r.get("mandate_id") or None) if x["status"] == "READY"]
    return {"ok": True, "task": tid, "verify_exit": v.get("exit_code"), "ready_now": ready}


def auto_verify(con=None, limit: int = 3) -> list:
    """Task yang wayangnya sudah berhenti: Dalang menjalankan bukti sendiri (di luar jalur hook). Lulus -> DONE.
    Gagal -> insiden `false_done` (klaim selesai tanpa bukti) untuk ditindak dalang."""
    con = con or _con()
    out = []
    for r in store.rows(con, "SELECT id FROM tasks WHERE status='RESULT' AND verify_state='pending' ORDER BY updated_at "
                             "LIMIT ?", (limit,)):
        con.execute("UPDATE tasks SET verify_state='running' WHERE id=?", (r["id"],))
        try:
            res = done(r["id"], auto=True)
        except Exception as e:
            con.execute("UPDATE tasks SET verify_state='failed' WHERE id=?", (r["id"],))
            res = {"ok": False, "task": r["id"], "reasons": [repr(e)]}
        out.append(res)
    return out


def cancel(tid: str, reason: str = "") -> dict:
    from . import commands
    con = _con()
    r = get(tid)
    if not r:
        return {"ok": False, "error": f"task {tid} tidak ada"}
    err = _owner_check(con, r)
    if err:
        return {"ok": False, "error": err}
    con.execute("UPDATE tasks SET status='CANCELLED', updated_at=? WHERE id=?", (time.time(), tid))
    commands.lease_set_status(tid, "RELEASED", "task dibatalkan: " + reason)
    return {"ok": True}


def note(tid: str, text: str) -> dict:
    """Catatan serah-terima wayang: yang sudah, yang belum, temuan. Ikut di brief wayang berikutnya untuk task ini."""
    con = _con()
    if not con.execute("SELECT 1 FROM tasks WHERE id=?", (tid,)).fetchone():
        return {"ok": False, "error": f"task {tid} tidak ada"}
    c = scope.CALLER
    if c.get("child") and c.get("lease") and c["lease"] != tid:
        return {"ok": False, "error": "catatan hanya untuk task milikmu"}
    last = con.execute("SELECT id FROM attempts WHERE task_id=? ORDER BY id DESC LIMIT 1", (tid,)).fetchone()
    if last:
        con.execute("UPDATE attempts SET catatan=? WHERE id=?", ((text or "")[:1500], last["id"]))
    else:
        con.execute("INSERT INTO attempts(task_id,mulai,catatan) VALUES(?,?,?)", (tid, time.time(), (text or "")[:1500]))
    return {"ok": True}


def brief_extra(tid: str) -> list:
    """Baris tambahan brief untuk task: tujuan, peran, anggaran, catatan percobaan sebelumnya, cara berkomunikasi."""
    from . import policy as pol_mod
    con = _con()
    r = con.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
    if not r:
        return []
    r = dict(r)
    dr = pol_mod.load_policy().get("drift", {})
    bc = int(r.get("budget_calls") or 0) or int(dr.get("budget_calls", 0) or 0)
    bm = int(r.get("budget_minutes") or 0) or int(dr.get("budget_minutes", 0) or 0)
    out = [f"Kamu: Wayang {r['nomor']}" + (f" ({r['peran']})" if r.get("peran") else "") + f". Task {tid}: {r['title']}"]
    if r.get("description"):
        out.append("Rincian: " + r["description"])
    role = _role_text(r.get("peran") or "")
    if role:
        out.append("Peran: " + role)
    out.append("SATU tujuan ini saja. Jangan mengerjakan hal lain, jangan merapikan berkas di luar wilayah, jangan "
               "mengubah tes/bukti supaya lulus.")
    hint = str((pol_mod.load_policy().get("build") or {}).get("dev_server_hint") or "").strip()
    out.append("DILARANG build atau menyalakan dev server (npm run build/dev, next build, cargo build, docker build, "
               "dsb.): hanya dalang yang build, sekali, setelah semua wayang selesai. " + (hint + " " if hint else "")
               + "Cukup edit, lint, dan tes ringan untuk berkas yang kamu sentuh. Butuh build untuk memastikan "
               "sesuatu? Lapor: `dalang msg send dalang \"butuh build: [alasan]\"`, lalu lanjutkan tugasmu.")
    if bc or bm:
        out.append("Anggaran: " + " / ".join(x for x in (f"{bc} tool call" if bc else "", f"{bm} menit" if bm else "") if x)
                   + ". Habis anggaran = laporkan dan minta lead replan/steer, jangan langsung stop proses.")
    if int(r.get("plan_approval") or 0):
        out.append(f"WAJIB rencana dulu: baca/riset, lalu `dalang plan submit {tid} \"<langkah singkat + berkas yang "
                   "akan diubah>\"`. Mengubah berkas diblokir sampai rencana disetujui.")
    prev = store.rows(con, "SELECT hasil, alasan, catatan FROM attempts WHERE task_id=? AND (catatan!='' OR alasan!='') "
                           "ORDER BY id DESC LIMIT 2", (tid,))
    for a in reversed(prev):
        if a["alasan"]:
            out.append("Percobaan sebelumnya DITOLAK karena: " + a["alasan"][:400])
        if a["catatan"]:
            out.append("Catatan wayang sebelumnya: " + a["catatan"][:600])
    team = store.rows(con, "SELECT id, nomor, title FROM tasks WHERE mandate_id=? AND id!=? AND status IN "
                           "('RUNNING','READY','WAITING','RESULT') ORDER BY nomor LIMIT 6", (r["mandate_id"], tid)) \
        if r.get("mandate_id") else []
    if team:
        out.append("Wayang lain (jangan sentuh wilayahnya): " + "; ".join(f"{t['id']} = {t['title'][:40]}" for t in team))
    out.append(f"Komunikasi: `dalang msg send dalang [pesan]` (tanya/lapor hambatan), `dalang msg send [target-id] "
               f"[pesan]` (ke wayang lain). Sebelum berhenti: `dalang wayang note {tid} [catatan]` "
               f"lalu `dalang task done {tid}` untuk membuktikan hasilmu.")
    return out


def propose(title: str, detail: str = "") -> dict:
    """Wayang mengusulkan task baru: menjadi pesan untuk dalang, tidak langsung menjadi task."""
    from . import mailbox
    con = _con()
    dari = scope.CALLER.get("lease") or "wayang"
    return mailbox.send(con, dari, "dalang", f"USUL TASK: {title[:200]}" + (f" | {detail[:1000]}" if detail else ""),
                        conv=scope.CALLER.get("conv", ""))


def run_evidence(cmd: str, cwd: str = "") -> dict:
    """Bukti progress mandat tanpa task: perintah yang dijalankan Dalang sendiri (bukan klaim agent)."""
    if trivial_acceptance(cmd):
        return {"ok": False, "error": "bukti harus perintah yang membuktikan sesuatu, bukan `true`/`echo`."}
    res = runner.run(cmd, cwd=cwd)
    con = _con()
    con.execute("INSERT INTO evidence(ts,lease_id,gen,kind,ok,exit_code,output_sha256,output_tail,detail) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (time.time(), "_mandat", 0, "progress", int(res.ok), res.code, res.sha(), (res.out + res.err)[-1500:],
                 json.dumps({"cmd": cmd})))
    return {"ok": res.ok, "exit_code": res.code, "tail": (res.out + res.err)[-400:]}


def remote_processes(worktree: str) -> list:
    """Proses yang masih memakai worktree (lokal atau lewat SSH sesuai config remote).

    Path dicocokkan sebagai path utuh (diikuti `/`, spasi, kutip, atau akhir), bukan substring: `pgrep -f /wt`
    dulu ikut menangkap thread kernel `[napi/wt0-0]` (ketahuan saat install 0.0.13 di VM owner)."""
    wt = (worktree or "").rstrip("/")
    if not wt or wt in ("/", "~"):
        return []
    res = runner.run("ps -eo pid=,args=", timeout=30)
    rx = re.compile(r"(^|[\s='\"])" + re.escape(wt) + r"(/|[\s'\"]|$)")
    me = str(os.getpid())
    out = []
    for line in res.out.splitlines():
        s = line.strip()
        if not s:
            continue
        pid, _, args = s.partition(" ")
        args = args.strip()
        if pid == me or args.startswith("[") or "ps -eo" in args or "dalang" in args:
            continue
        if rx.search(args):
            out.append(s[:200])
    return out
