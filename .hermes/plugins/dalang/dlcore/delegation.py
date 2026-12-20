# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Deterministic small-worker contracts. The lead reasons; this module validates.

No LLM inference is presented as proven. A full-fidelity brief is sealed before
native delegate_task/Task/Agent dispatch. A pre-tool hook can attest to its input,
NOT to what an uncooperative harness does to the prompt afterwards.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

TOKEN = re.compile(r"\[dalang-lease:([A-Za-z0-9_.-]{1,64})\s+gen:(\d+)\]")
SEAL = re.compile(r"\[dalang-brief-sha256:([0-9a-f]{64})\]")
REQUIRED = ("TASK ID + SATU TUJUAN", "KONTEKS TEPAT", "BOLEH / TIDAK BOLEH",
            "LANGKAH TERARAH", "ACCEPTANCE & EVIDENCE", "PELAPORAN KETIDAKPASTIAN")
CAPABILITIES = {"small", "standard", "strong"}


def seal(text: str) -> str:
    """Hash the complete payload, not a summarized/shortened version."""
    if not text or SEAL.search(text):
        raise ValueError("Brief harus non-empty dan belum mempunyai seal")
    return text + "\n" + f"[dalang-brief-sha256:{hashlib.sha256(text.encode('utf-8')).hexdigest()}]"


def check_seal(payload: str) -> bool:
    if not isinstance(payload, str):
        return False
    match = SEAL.search(payload)
    if not match or payload.count("[dalang-brief-sha256:") != 1:
        return False
    plain = payload[:match.start()].rstrip("\n")
    return hashlib.sha256(plain.encode("utf-8")).hexdigest() == match.group(1)


def validate_dispatch(args: dict, get_brief, *, strict_unknown: bool = False) -> dict:
    """Validate the actual tool argument, not an LLM's claim about the brief.

    For backward compatibility, untagged tasks are reported but not denied unless
    strict_unknown is enabled. Hook may still deny via lease or other policies.
    """
    # Batch tool variants must attest *every* worker brief. A single validated
    # member must never conceal an unsealed teammate in the same tool call.
    if "tasks" in args:
        if args.get("goal") or args.get("prompt"):
            return {"ok": False, "rule": "delegation_integrity", "reason": "Jangan campur tasks dengan goal/prompt tunggal."}
        batch = args.get("tasks")
        if not isinstance(batch, list) or not batch:
            return {"ok": False, "rule": "delegation_integrity", "reason": "tasks harus berupa daftar task nonempty."}
        results, uncontracted = [], []
        for i, item in enumerate(batch):
            if not isinstance(item, dict):
                return {"ok": False, "rule": "delegation_integrity", "reason": f"tasks[{i}] bukan object brief."}
            d = validate_dispatch(item, get_brief, strict_unknown=strict_unknown)
            if not d["ok"]:
                if d["rule"] == "uncontracted_dispatch" and not strict_unknown:
                    uncontracted.append(i)
                    continue
                return {"ok": False, "rule": "delegation_integrity", "reason": f"tasks[{i}]: {d['reason']}"}
            results.append(d)
        if uncontracted:
            if results:
                return {"ok": False, "rule": "delegation_integrity", "reason":
                        "Batch tidak boleh mencampur brief sealed dengan worker tanpa kontrak."}
            return {"ok": False, "rule": "uncontracted_dispatch", "reason":
                    "Batch belum mempunyai kontrak lease; tetap shadow sesuai kebijakan unknown_spawn."}
        ids = [d["lease"] for d in results]
        if len(set(ids)) != len(ids):
            return {"ok": False, "rule": "delegation_integrity", "reason": "Lease yang sama muncul lebih dari sekali dalam satu batch."}
        return {"ok": True, "attestations": results, "delivery": "pre_dispatch_attested_only"}

    text = str(args.get("goal") or args.get("prompt") or "")
    token = TOKEN.search(text)
    if not token:
        return {"ok": False, "rule": "uncontracted_dispatch",
                "reason": "Dispatch tanpa token lease/brief; jalankan `dalang brief ID` terlebih dahulu."}
    lid, gen = token.group(1), int(token.group(2))
    b = get_brief(lid)
    if not b.get("ok"):
        return {"ok": False, "rule": "delegation_integrity", "reason": "Lease tidak ditemukan: " + lid}
    expected = b["text"]
    # Only exact canonical prefix is accepted; an extra task following it is okay
    # only if sealed brief precedes it. Stronger option: prohibit suffix entirely.
    if not text.startswith(expected):
        with open("/tmp/debug_delegation.txt", "w") as df:
            df.write(f"LEN_TEXT={len(text)}\nLEN_EXP={len(expected)}\n---TEXT---\n{text}\n---EXP---\n{expected}\n")
        return {"ok": False, "rule": "delegation_integrity", "reason":
                "Brief worker tidak identik dengan `dalang brief %s` (terpotong, diringkas, berubah, atau generasi salah)."
                " Kirim utuh, satu task per worker, tanpa Caveman/token-saver." % lid}
    if not check_seal(expected):
        return {"ok": False, "rule": "delegation_integrity", "reason": "Canonical brief gagal checksum."}
    # Do not allow suffix to smuggle another task or overwrite the six-section contract.
    suffix = text[len(expected):].strip()
    if suffix:
        return {"ok": False, "rule": "delegation_integrity", "reason":
                "Jangan menambahkan instruksi bebas setelah seal. Masukkan rincian lewat kontrak task."}
    return {"ok": True, "lease": lid, "gen": gen, "sha256": SEAL.search(expected).group(1),
            "delivery": "pre_dispatch_attested_only"}


def validate_plan(plan: Any, *, max_tasks: int = 50, max_scope: int = 2,
                  max_steps: int = 5, max_description: int = 4000) -> dict:
    """Validate lead-produced microtasks before creating leases. No model API needed."""
    if isinstance(plan, dict):
        plan = plan.get("tasks")
    if not isinstance(plan, list) or not (1 <= len(plan) <= max_tasks):
        return {"ok": False, "errors": ["Plan wajib array tasks (1..%d)." % max_tasks]}
    errors, ids, edges = [], set(), {}
    for idx, spec in enumerate(plan):
        p = f"tasks[{idx}]"
        if not isinstance(spec, dict):
            errors.append(p + " harus object"); continue
        tid = spec.get("id")
        if not isinstance(tid, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", tid):
            errors.append(p + ".id invalid"); continue
        if tid in ids:
            errors.append(f"Duplikat task id {tid}")
        ids.add(tid)
        for field in ("title", "repo", "acceptance", "context", "report"):
            value = spec.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{tid}.{field} wajib teks nonempty")
        title = str(spec.get("title") or "")
        if len(title) > 160:
            errors.append(f"{tid}.title terlalu panjang (max 160)")
        scopes = spec.get("scope")
        if not isinstance(scopes, list) or not (1 <= len(scopes) <= max_scope) or not all(isinstance(s, str) and s.strip() for s in scopes):
            errors.append(f"{tid}.scope harus 1..{max_scope} path-glob")
        steps = spec.get("steps")
        if not isinstance(steps, list) or not (1 <= len(steps) <= max_steps) or not all(isinstance(s, str) and s.strip() for s in steps):
            errors.append(f"{tid}.steps harus 1..{max_steps} langkah yang jelas")
        for field in ("allow", "forbid"):
            val = spec.get(field)
            if not isinstance(val, list) or not val or not all(isinstance(s, str) and s.strip() for s in val):
                errors.append(f"{tid}.{field} wajib array nonempty")
        after = spec.get("after", [])
        if not isinstance(after, list) or not all(isinstance(s, str) for s in after):
            errors.append(f"{tid}.after wajib array ID")
            after = []
        edges[tid] = after
        if tid in after:
            errors.append(f"{tid} bergantung pada dirinya sendiri")
        if spec.get("capability", "small") not in CAPABILITIES:
            errors.append(f"{tid}.capability tidak dikenal")
        if len(json.dumps(spec, ensure_ascii=False)) > max_description * 3:
            errors.append(f"{tid} terlalu banyak konteks; pecah menjadi microtask lebih kecil")
    for tid, after in edges.items():
        for dep in after:
            if dep not in ids:
                errors.append(f"{tid}.after menunjuk task di luar batch: {dep}")
    visited, active = set(), set()
    def visit(tid):
        if tid in active:
            errors.append("Cycle dependency pada " + tid); return
        if tid in visited:
            return
        active.add(tid)
        for dep in edges.get(tid, []):
            if dep in edges:
                visit(dep)
        active.remove(tid)
        visited.add(tid)
    for tid in ids:
        visit(tid)
    return {"ok": not errors, "errors": errors, "count": len(plan),
            "principle": "Lead must distill outcomes. This validator cannot prove semantic independence."}


def description_of(spec: dict) -> str:
    """Convert a validated task into compact *complete* context, never truncate."""
    data = ["KONTEKS: " + spec["context"],
            "BOLEH: " + "; ".join(spec["allow"]),
            "DILARANG: " + "; ".join(spec["forbid"]),
            "LANGKAH:"]
    data += [f"  {i}. {step}" for i, step in enumerate(spec["steps"], 1)]
    data += ["PELAPORAN: " + spec["report"],
             "CAPABILITY PROFILE: " + spec.get("capability", "small")]
    return "\n".join(data)


def sorted_plan(plan: list) -> list:
    by_id = {x["id"]: x for x in plan}
    out, seen = [], set()
    def visit(i):
        if i in seen: return
        for dep in by_id[i].get("after", []): visit(dep)
        seen.add(i); out.append(by_id[i])
    for tid in by_id: visit(tid)
    return out


def apply_plan(plan: Any) -> dict:
    """Validate first, then batch-create tasks in a database savepoint.

    The lead supplies the decomposition; no implicit model inference. No side
    effects are made by the validator. Task creation still runs existing gates,
    and those external gate commands are NOT undone by SQLite rollback.
    """
    from . import store, tasks, policy as pol_mod
    if isinstance(plan, dict):
        plan = plan.get("tasks")
    p = pol_mod.load_policy()
    cfg = p.get("task") or {}
    res = validate_plan(plan, max_scope=int(cfg.get("max_scope_globs", 2) or 2))
    if not res["ok"]: return res
    from . import commands
    con = store.shared_conn()
    created = []
    con.execute("SAVEPOINT dalang_distill_v15")
    try:
        for spec in sorted_plan(plan):
            desc = description_of(spec)
            if len(desc) > 4000:
                raise ValueError(f"{spec['id']} terlalu panjang untuk brief lengkap; pecah task")
            cap = spec.get("capability", "small")
            default_budget = {"small": (25, 15), "standard": (40, 20), "strong": (60, 30)}[cap]
            r = tasks.add(spec["id"], spec["title"], spec["repo"], spec["scope"],
                          worktree=spec.get("worktree", ""), acceptance=spec["acceptance"],
                          after=spec.get("after", []), protected=spec.get("protected", []),
                          no_git=bool(spec.get("no_git", False)), base_sha=spec.get("base_sha", ""),
                          description=desc, peran=spec.get("peran", ""),
                          plan_approval=bool(spec.get("plan_approval", False)),
                          budget_calls=int(spec.get("budget_calls", default_budget[0])),
                          budget_minutes=int(spec.get("budget_minutes", default_budget[1])))
            if not r.get("ok"):
                raise ValueError(f"{spec['id']}: {r.get('error', 'task failed')}")
            created.append(spec["id"])
        con.execute("RELEASE SAVEPOINT dalang_distill_v15")
    except Exception as e:
        con.execute("ROLLBACK TO SAVEPOINT dalang_distill_v15")
        con.execute("RELEASE SAVEPOINT dalang_distill_v15")
        return {"ok": False, "error": str(e), "created": [], "rolled_back": True,
                "note": "Perubahan SQLite di-rollback. Gate eksternal mungkin telah dijalankan."}
    return {"ok": True, "created": created,
            "next": "Ambil `dalang brief <id>` untuk tiap task READY. Kirim seluruh teks ke tool delegasi native, tanpa pemangkasan."}
