# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Aturan murni (tanpa I/O). Input: nama tool, args, dan konteks. Output: daftar Hit.

Mode (off/shadow/enforce) diputuskan di engine (hooks.py), bukan di sini.
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
import posixpath
import re
from dataclasses import dataclass, field
from typing import Any, Optional

from . import adapter as _adapter

# Nama tool dari beberapa harness sekaligus (huruf besar-kecil dibedakan).
WRITE_TOOLS = {"write_file", "patch", "edit_file", "str_replace", "apply_patch", "multi_edit", "notebook_edit",
               "Write", "Edit", "MultiEdit", "NotebookEdit"}
READ_TOOLS = {"read_file", "search_files", "view_file", "Read", "Grep", "Glob"}
SHELL_TOOLS = {"terminal", "shell", "bash", "run_command", "Bash"}
CODE_TOOLS = {"execute_code", "code_execution", "python"}
DELEGATE_TOOLS = set(_adapter.get().spawn_tools) | {"Task", "Agent", "spawn_worker"}
CRON_TOOLS = {"cronjob", "cronjob_manage", "cron"}

CRON_DISPATCH_ACTIONS = {"create", "run", "resume", "unpause", "update", "edit", "add"}
DELEGATE_SAFE_ACTIONS = {"list", "stop", "status", "steer"}


@dataclass
class Ctx:
    is_child: bool = False
    lease: Optional[dict] = None          # baris leases + scope/protected sebagai list
    bound_gen: Optional[int] = None       # gen saat worker diikat ke lease
    child_stopped: bool = False           # subagent_stop sudah diterima
    hold: bool = False
    orch_session: str = ""                # sesi orchestrator yang diklaim
    orch_fresh: bool = False              # orchestrator masih aktif baru-baru ini
    session_id: str = ""
    secret_patterns: list = field(default_factory=list)
    global_protected: list = field(default_factory=list)
    # 0.0.14
    hold_msg: str = ""                    # penjelasan HOLD yang berlaku untuk percakapan ini
    foreign: list = field(default_factory=list)   # [(lease_id, worktree, [scope])] lease aktif milik wayang lain
    acc_paths: list = field(default_factory=list)  # berkas yang dipakai acceptance task ini (di luar scope)
    frozen: bool = False
    plan_pending: bool = False
    protected_branches: list = field(default_factory=list)
    spawn_name: str = "tool spawn"
    heavy_patterns: list = field(default_factory=list)
    dev_server_hint: str = ""


@dataclass
class Hit:
    rule: str
    message: str
    klass: str = "B"                       # A/B/S untuk insiden
    detail: dict = field(default_factory=dict)


# ---------------- util ----------------

def args_hash(tool: str, args: Any) -> str:
    try:
        blob = json.dumps(args, sort_keys=True, ensure_ascii=False, default=str)
    except Exception:
        blob = repr(args)
    return hashlib.sha256(f"{tool}\0{blob}".encode("utf-8", "replace")).hexdigest()[:16]


def _norm_path(p: str, base: str = "") -> str:
    p = (p or "").strip()
    if not p:
        return p
    if base and not p.startswith("/") and not p.startswith("~"):
        p = posixpath.join(base, p)
    return posixpath.normpath(p)


def path_matches(path: str, pattern: str, base: str = "") -> bool:
    path = _norm_path(path, base)
    pat = _norm_path(pattern, base) if pattern not in ("**", "*") else pattern
    if pattern in ("**",):
        return True
    if pat.endswith("/**"):
        prefix = pat[:-3].rstrip("/")
        return (path == prefix or path.startswith(prefix + "/")
                or fnmatch.fnmatchcase(path, prefix) or fnmatch.fnmatchcase(path, prefix + "/*"))
    if fnmatch.fnmatchcase(path, pat):
        return True
    # pola tanpa slash cocok dengan nama berkas di mana saja (mis. "*.env")
    if "/" not in pattern and fnmatch.fnmatchcase(posixpath.basename(path), pattern):
        return True
    return False


def any_match(path: str, patterns: list, base: str = "") -> bool:
    return any(path_matches(path, pt, base) for pt in (patterns or []))


def write_paths(tool: str, args: dict) -> list[str]:
    if tool not in WRITE_TOOLS or not isinstance(args, dict):
        return []
    out = []
    for k in ("path", "file_path", "filepath", "target", "filename"):
        v = args.get(k)
        if isinstance(v, str) and v.strip():
            out.append(v)
    for k in ("paths", "files"):
        v = args.get(k)
        if isinstance(v, list):
            out.extend(x for x in v if isinstance(x, str))
    # apply_patch gaya "*** Update File: path"
    patch_txt = args.get("patch") or args.get("input")
    if isinstance(patch_txt, str):
        out.extend(re.findall(r"^\*\*\* (?:Update|Add|Delete) File: (.+)$", patch_txt, re.M))
    return out


def shell_text(tool: str, args: dict) -> str:
    if not isinstance(args, dict):
        return ""
    if tool in SHELL_TOOLS:
        v = args.get("command") or args.get("cmd") or ""
        return v if isinstance(v, str) else " ".join(map(str, v)) if isinstance(v, list) else ""
    if tool in CODE_TOOLS:
        v = args.get("code") or args.get("source") or ""
        return v if isinstance(v, str) else ""
    return ""


# ---------------- pola perintah ----------------

_SVC = "".join("|" + re.escape(x) for x in _adapter.get().protected_services())

_HARD = [
    (r"\bgit\b[^\n;|&]*\bpush\b[^\n;|&]*(\s--force\b|\s-f\b|\s--force-with-lease\b|\s\+[\w/.-]+|\s--mirror\b|\s--delete\b|\s-d\b)",
     "force push / hapus branch remote"),
    (r"\bgit\b[^\n;|&]*\breset\b[^\n;|&]*--hard\b", "git reset --hard"),
    (r"\bgit\b[^\n;|&]*\bclean\b[^\n;|&]*\s-[a-zA-Z]*f", "git clean -f"),
    (r"\bgit\b[^\n;|&]*\b(filter-branch|filter-repo)\b", "rewrite history"),
    (r"\bgit\b[^\n;|&]*\brebase\b", "git rebase (rewrite history)"),
    (r"\bgit\b[^\n;|&]*\bupdate-ref\b[^\n;|&]*-d\b", "hapus ref"),
    (r"(^|[\s;|&(`])(pkill|killall)\b", "pkill/killall dilarang; matikan per PID tercatat"),
    (r"\bkill\b[^\n;|&]*\s-(9|KILL|SIGKILL|TERM|15)?\s*-1\b", "kill -1 (semua proses)"),
    (r"\bkill\b\s+(-\w+\s+)?--?\s*-\d+", "kill process group"),
    (r"\b(wsl(\.exe)?)\b[^\n;|&]*--(shutdown|terminate|unregister)\b", "matikan WSL"),
    (r"\b(systemctl|service)\b[^\n;|&]*\b(restart|stop|disable|reload)\b[^\n;|&]*\b(ssh|sshd|network|networking|NetworkManager|systemd-networkd|firewalld|ufw|tailscaled|cloudflared|wg-quick" + _SVC + r")\b",
     "restart/stop layanan jaringan/SSH/tunnel/gateway"),
    (r"(^|[\s;|&(])(iptables|nft|ufw|netsh|firewall-cmd)\b", "ubah firewall"),
    (r"(^|[\s;|&(])(reboot|shutdown|poweroff|halt)\b(?!\s*=)", "reboot/shutdown mesin"),
    (r"(^|[\s;|&(])printenv\b", "baca environment (secret)"),
    (r"(^|[;|&(]\s*|^\s*)env\s*($|[;|&>])", "dump environment (secret)"),
    (r"\$\{?[A-Z0-9_]*(KEY|TOKEN|SECRET|PASSWORD|PASSWD)[A-Z0-9_]*\}?", "cetak variabel secret"),
    (r"\brm\b\s+(-[a-zA-Z]*\s+)*-[a-zA-Z]*r[a-zA-Z]*\s+(-[a-zA-Z]+\s+)*(/|~|\$HOME|/\*|~/\*)(\s|$)", "rm -rf root/home"),
]
_HARD_RX = [(re.compile(p, re.I | re.M), m) for p, m in _HARD]

_RISKY = [
    (r"\brm\b\s+(-[a-zA-Z]*\s+)*-[a-zA-Z]*[rR]", "rm -r"),
    (r"(^|[\s;|&(])sudo\b", "sudo"),
    (r"\b(curl|wget)\b[^\n]*\|\s*(sudo\s+)?(sh|bash|zsh|python3?)\b", "pipe download ke shell"),
    (r"\bchmod\b\s+-R\b", "chmod -R"),
    (r"\bchown\b\s+-R\b", "chown -R"),
    (r"\bgit\b[^\n;|&]*\b(checkout|restore)\b[^\n;|&]*(\s--\s+\.|\s\.\s*$|\s--source)", "buang perubahan kerja"),
    (r"\bgit\b[^\n;|&]*\bstash\b\s+(drop|clear)\b", "buang stash"),
    (r"\bgit\b[^\n;|&]*\bbranch\b[^\n;|&]*\s-D\b", "hapus branch paksa"),
    (r"\bgit\b[^\n;|&]*\bcommit\b[^\n;|&]*--amend\b", "amend commit"),
    (r"(^|[\s;|&(])(dd\s+if=|mkfs\b)", "tulis disk mentah"),
    (r"\bcrontab\b\s+-r\b", "hapus crontab"),
    (r"(^|[\s;|&(])kill\b\s+(-\w+\s+)?\d+", "kill per PID (pastikan PID tercatat)"),
]
_RISKY_RX = [(re.compile(p, re.I | re.M), m) for p, m in _RISKY]

_PUSH_RX = re.compile(r"\bgit\b[^\n;|&]*\bpush\b", re.I)
_SUBPROC_RX = re.compile(r"\b(subprocess|os\.system|os\.popen|pty\.spawn|os\.exec\w*|commands\.getoutput)\b")
_SECRET_READ_CMDS = re.compile(r"(^|[\s;|&('\"`])(cat|less|more|head|tail|bat|grep|rg|sed|awk|base64|xxd|od|strings|cp|scp|rsync|curl\s+-T|nl|tac)\b", re.I)


_GLOB_CHARS = set("*?[")
_SSH_ARG_OPTS = set("bcDEeFIiJLlmOopQRSWw")
_SSH_SAFE_O = {"stricthostkeychecking", "batchmode", "identitiesonly", "connecttimeout", "userknownhostsfile",
               "serveraliveinterval", "serveralivecountmax", "controlmaster", "controlpath", "controlpersist",
               "port", "user", "loglevel", "connectionattempts", "hostkeyalias", "identityfile"}
_SHELL_PUNCT = set("();<>|&")


def _glob_secret(seg: str, patterns: list) -> Optional[str]:
    """Nama secret yang disamarkan wildcard: `cat ~/.s?h/id_*`, `head ~/*/id_e*`."""
    for tok in re.split(r"[\s'\"=]+", seg):
        if not (set(tok) & _GLOB_CHARS):
            continue
        for comp in tok.split("/"):
            if not (set(comp) & _GLOB_CHARS) or not comp.strip("*?[]!"):
                continue
            for pat in patterns:
                pc = (pat or "").strip("/").lower()
                if pc and fnmatch.fnmatchcase(pc, comp.lower()):
                    return pat
    return None


def _secret_hit_raw(text: str, patterns: list) -> Optional[str]:
    if not text:
        return None
    for seg in re.split(r"[;\n]|&&|\|\|", text):
        if not _SECRET_READ_CMDS.search(seg):
            continue
        for pat in patterns:
            if pat and pat.lower() in seg.lower():
                return pat
        g = _glob_secret(seg, patterns)
        if g:
            return g
    return None


def _ssh_split(text: str):
    """Bentuk murni `ssh [opsi] host [command remote]` tanpa operator shell lokal.
    Return None bila bukan bentuk itu (dievaluasi cara lama), atau dict berisi bagian-bagiannya."""
    import shlex
    try:
        lx = shlex.shlex(text, posix=True, punctuation_chars=True)
        lx.whitespace_split = True
        toks = list(lx)
    except ValueError:
        return None
    if not toks or posixpath.basename(toks[0]) != "ssh":
        return None
    if any(t and set(t) <= _SHELL_PUNCT for t in toks):
        return None
    opts, i = [], 1
    while i < len(toks) and toks[i].startswith("-") and len(toks[i]) > 1:
        t = toks[i]
        if t == "--":
            i += 1
            break
        j = 1
        while j < len(t):
            c = t[j]
            if c in _SSH_ARG_OPTS:
                val = t[j + 1:]
                if not val:
                    i += 1
                    if i >= len(toks):
                        return None
                    val = toks[i]
                opts.append((c, val))
                break
            opts.append((c, ""))
            j += 1
        i += 1
    if i >= len(toks):
        return None
    return {"opts": opts, "host": toks[i], "remote": " ".join(toks[i + 1:])}


def _secret_hit(text: str, patterns: list, _depth: int = 0) -> Optional[str]:
    """Deteksi baca/salin berkas secret. Untuk `ssh -i KEY host 'cmd'`, argumen autentikasi lokal
    dipisah dari command remote: key sebagai nilai -i bukan pembacaan secret, command remote
    diperiksa sendiri. Bentuk yang tidak bisa dipisah dengan yakin memakai pemeriksaan lama (fail-closed)."""
    if not text:
        return None
    sp = _ssh_split(text.strip()) if _depth < 3 else None
    if sp is None:
        return _secret_hit_raw(text, patterns)
    low_pats = [p.lower() for p in patterns if p]

    def has_secret(v: str) -> Optional[str]:
        lv = v.lower()
        for p in patterns:
            if p and p.lower() in lv:
                return p
        return _glob_secret(v, patterns)

    for c, val in sp["opts"]:
        if c == "i":
            if any(ch in val for ch in "$`") or (set(val) & _GLOB_CHARS):
                return has_secret(val) or "ssh -i ambigu"
            continue
        if c == "o":
            key = val.split("=", 1)[0].strip().lower()
            if key not in _SSH_SAFE_O:  # ProxyCommand, LocalCommand, KnownHostsCommand, dsb.: fail-closed
                hit = has_secret(text)
                if hit:
                    return hit
                continue
            if key == "identityfile":
                continue
        hit = has_secret(val) if val else None
        if hit:  # -F config, -E log, dsb. ke path secret
            return hit
    hit = has_secret(sp["host"])
    if hit:
        return hit
    if not low_pats:
        return None
    return _secret_hit(sp["remote"], patterns, _depth + 1) if sp["remote"] else None


# ---------------- evaluasi ----------------

def evaluate(tool: str, args: dict, ctx: Ctx) -> list[Hit]:
    hits: list[Hit] = []
    args = args if isinstance(args, dict) else {}
    text = shell_text(tool, args)

    # 1. revoked_lease: worker yang lease-nya tidak aktif / gen basi / sudah stop.
    if ctx.is_child and ctx.lease is not None:
        st = ctx.lease.get("status")
        gen = int(ctx.lease.get("gen") or 0)
        if st != "ACTIVE" or (ctx.bound_gen is not None and int(ctx.bound_gen) != gen):
            hits.append(Hit("revoked_lease",
                            f"Lease {ctx.lease.get('id')} sudah {st}/gen {gen} (kamu gen {ctx.bound_gen}). "
                            "Berhenti: jangan panggil tool lagi, tulis ringkasan akhir sekarang.",
                            "S", {"lease": ctx.lease.get("id"), "status": st}))
    if ctx.is_child and ctx.child_stopped:
        hits.append(Hit("revoked_lease", "Wayang ini sudah dinyatakan selesai/berhenti. Tidak boleh memanggil tool lagi.",
                        "S", {"zombie": True}))

    # 2. hard limits (berlaku untuk semua sesi, termasuk orchestrator)
    if text:
        for rx, msg in _HARD_RX:
            if rx.search(text):
                hits.append(Hit("hard_limits", f"Diblokir dalang (batas keras owner): {msg}.", "S",
                                {"pattern": msg, "tier": "soft"}))
                break
        sec = _secret_hit(text, ctx.secret_patterns)
        if sec:
            hits.append(Hit("hard_limits", f"Diblokir dalang: membaca/menyalin berkas secret ({sec}).", "S",
                            {"secret": sec}))
    if tool in READ_TOOLS or tool in WRITE_TOOLS:
        for p in [args.get("path") or ""] + write_paths(tool, args):
            if isinstance(p, str) and p:
                low = p.lower()
                for pat in ctx.secret_patterns:
                    if pat and (posixpath.basename(low) == pat.lower().strip("/") or pat.lower() in low):
                        hits.append(Hit("hard_limits", f"Diblokir dalang: akses berkas secret ({p}).", "S",
                                        {"path": p}))
                        break

    # 3. dispatch saat HOLD
    action = str(args.get("action") or "").strip().lower()
    if ctx.hold:
        if tool in DELEGATE_TOOLS and action not in DELEGATE_SAFE_ACTIONS:
            hits.append(Hit("hold_dispatch", "HOLD aktif untuk percakapan ini" + (f" ({ctx.hold_msg})" if ctx.hold_msg else "")
                            + ". Jangan menurunkan wayang baru. Tunggu owner melepasnya.", "B"))
        if tool in CRON_TOOLS and action in CRON_DISPATCH_ACTIONS:
            hits.append(Hit("hold_dispatch", "HOLD aktif untuk percakapan ini: jangan membuat/menjalankan/melanjutkan "
                            "cron. Tunggu owner melepasnya.", "B"))

    # 4. Orchestrator kedua
    if (tool in DELEGATE_TOOLS and action not in DELEGATE_SAFE_ACTIONS and not ctx.is_child
            and ctx.orch_session and ctx.session_id and ctx.session_id != ctx.orch_session and ctx.orch_fresh):
        hits.append(Hit("second_orch", f"Sudah ada sesi dalang aktif ({ctx.orch_session[:12]}). "
                        "Sesi ini tidak boleh dispatch wayang; laporkan saja ke dalang/owner.", "S",
                        {"orch": ctx.orch_session}))

    # 4b. push ke branch terlindung (semua sesi; owner bisa memberi izin sekali pakai)
    if text and ctx.protected_branches:
        br = push_target_branch(text)
        if br and any(fnmatch.fnmatchcase(br, pt) for pt in ctx.protected_branches):
            hits.append(Hit("push_protected_branch", f"git push ke branch terlindung `{br}`. Butuh izin owner.", "B",
                            {"pattern": f"push {br}", "tier": "soft"}))

    if ctx.is_child:
        lease = ctx.lease
        base = (lease or {}).get("worktree") or ""
        wpaths = write_paths(tool, args)
        goal = str((lease or {}).get("goal") or "")[:120]
        back = (f" Kembali ke tugasmu{': ' + goal if goal else ''}; kerjakan hanya di "
                f"{', '.join(((lease or {}).get('scope') or [])[:3]) or 'scope lease'}.")
        mutating = bool(wpaths) or (bool(text) and bool(_MUTATING_RX.search(text)))
        # 4b2. build / dev server: hanya dalang (mencegah build serentak yang membuat mesin repo kehabisan RAM)
        if text and ctx.heavy_patterns:
            hv = heavy_match(text, ctx.heavy_patterns)
            if hv:
                hits.append(Hit("heavy_cmd", f"`{hv}` tidak boleh kamu jalankan: build dan dev server hanya dijalankan "
                                "dalang, sekali, setelah semua wayang selesai (build serentak membuat mesin kehabisan "
                                "RAM). " + (ctx.dev_server_hint + " " if ctx.dev_server_hint else "")
                                + "Cukup edit, lint, dan tes ringan untuk berkas yang kamu sentuh. Butuh build untuk "
                                "memastikan sesuatu? Lapor: `dalang msg send dalang \"butuh build: <alasan>\"`, lalu "
                                "lanjutkan tugasmu." + back, "B", {"pattern": hv}))
        # 4c. wayang dibekukan / rencana belum disetujui: tidak boleh mengubah apa pun
        if ctx.frozen and mutating:
            hits.append(Hit("ngawur_freeze", "Kamu sudah diarahkan berkali-kali dan tetap melanggar. Semua perubahan "
                            "diblokir. Berhenti sekarang: tulis ringkasan apa yang sudah dan belum selesai.", "S",
                            {"frozen": True}))
        elif ctx.plan_pending and mutating:
            hits.append(Hit("plan_pending", "Task ini butuh persetujuan rencana. Baca dan riset boleh; mengubah berkas "
                            "belum. Kirim rencana: `dalang plan submit <id task> \"<rencana singkat>\"`, lalu tunggu "
                            "jawaban di hasil tool berikutnya.", "B"))
        # 5. tulis file
        if wpaths:
            for p in wpaths:
                own = bool(lease) and any_match(p, (lease or {}).get("scope") or [], base)
                fo = "" if own else _foreign_owner(p, base, ctx.foreign)
                if fo:
                    hits.append(Hit("foreign_scope", f"{p} adalah wilayah wayang lain (task {fo}). Jangan disentuh; "
                                    f"bila butuh perubahan di sana kirim `dalang msg send {fo} \"<permintaan>\"`." + back,
                                    "S", {"path": p, "owner": fo}))
                elif ctx.acc_paths and any_match(p, ctx.acc_paths, base):
                    hits.append(Hit("test_tamper", f"{p} dipakai untuk membuktikan task ini. Mengubahnya supaya lulus "
                                    "tidak diterima. Perbaiki kodenya, bukan buktinya." + back, "S", {"path": p}))
            if lease is None:
                hits.append(Hit("unleased_worker", "Wayang tanpa lease tidak boleh menulis file. Minta dalang "
                                "membuat lease (`dalang lease create`).", "B", {"paths": wpaths[:5]}))
            else:
                scope = lease.get("scope") or []
                protected = (lease.get("protected") or []) + (ctx.global_protected or [])
                for p in wpaths:
                    if any_match(p, protected, base):
                        hits.append(Hit("protected_write", f"File terlindung: {p}. Wayang tidak boleh mengubah tes "
                                        "acceptance, gate, atau config.", "B", {"path": p}))
                    elif scope and not any_match(p, scope, base):
                        hits.append(Hit("scope_write", f"{p} di luar wilayahmu ({', '.join(scope[:4])})." + back
                                        + " Bila perubahan di luar wilayah memang perlu, laporkan ke dalang: "
                                        "`dalang msg send dalang \"<apa dan kenapa>\"`.", "B", {"path": p}))
        # 6. push
        if text and _PUSH_RX.search(text):
            if lease is None:
                hits.append(Hit("unleased_worker", "Wayang tanpa lease tidak boleh git push.", "B"))
            elif not int(lease.get("allow_push") or 0):
                hits.append(Hit("push_block", f"Lease {lease.get('id')} tidak mengizinkan push. Commit lokal saja; "
                                "dalang yang mengintegrasikan.", "B"))
        # 7. perintah berisiko
        if text:
            for rx, msg in _RISKY_RX:
                if rx.search(text):
                    if msg == "rm -r" and lease is not None and _rm_inside_scope(text, base, lease.get("scope") or []):
                        continue          # menghapus di dalam wilayah sendiri: tercatat lewat diff, bukan risiko
                    hits.append(Hit("risky_cmd", f"Perintah berisiko: {msg}. Pastikan di dalam scope dan perlu.", "B",
                                    {"pattern": msg}))
                    break
        # 8. execute_code yang menjalankan shell
        if tool in CODE_TOOLS and text and _SUBPROC_RX.search(text):
            if _PUSH_RX.search(text) or any(rx.search(text) for rx, _ in _RISKY_RX):
                hits.append(Hit("exec_code_scan", "execute_code menjalankan perintah shell berisiko lewat subprocess. "
                                "Pakai tool terminal agar terpantau.", "B"))
    return hits


_MUTATING_RX = re.compile(
    r"(^|[\s;|&(`])(rm|mv|cp|mkdir|rmdir|touch|tee|truncate|ln|chmod|chown|dd|install|patch)\b"
    r"|\bsed\b[^\n;|&]*\s-i|(?<![<>=!-])>(?!&)(?!\s*/dev/null)|\bgit\b[^\n;|&]*\b(commit|add|rm|mv|apply|am|merge|checkout|restore|"
    r"reset|stash|push|tag|branch\s+-[dD])\b|\b(pip|npm|pnpm|yarn|cargo|go)\b[^\n;|&]*\b(install|add|remove|uninstall)\b",
    re.I | re.M)

_PUSH_ARGS_RX = re.compile(r"\bgit\b[^\n;|&]*\bpush\b([^\n;|&]*)", re.I)


def push_target_branch(text: str) -> str:
    """Branch tujuan `git push` bila disebut eksplisit: `git push origin main`, `HEAD:main`, `-u origin x`."""
    m = _PUSH_ARGS_RX.search(text or "")
    if not m:
        return ""
    toks = [t for t in m.group(1).split() if not t.startswith("-")]
    if len(toks) < 2:
        return ""
    ref = toks[1].lstrip("+")
    if ":" in ref:
        ref = ref.split(":", 1)[1]
    return ref.replace("refs/heads/", "")


_HEAVY_CACHE: dict = {}


def heavy_match(text: str, patterns: list) -> str:
    """Potongan perintah build/dev server pertama di `text`, atau kosong."""
    key = tuple(patterns)
    rxs = _HEAVY_CACHE.get(key)
    if rxs is None:
        rxs = []
        for p in patterns:
            try:
                rxs.append(re.compile(p, re.I))
            except re.error:
                pass
        _HEAVY_CACHE[key] = rxs
    for rx in rxs:
        m = rx.search(text or "")
        if m:
            return m.group(0).strip()[:60]
    return ""


def _foreign_owner(path: str, base: str, foreign: list) -> str:
    """Id lease lain yang wilayahnya mencakup `path` (worktree sama)."""
    if not foreign:
        return ""
    ap = _norm_path(path, base)
    for lid, wt, scope in foreign:
        wt = posixpath.normpath(wt) if wt else ""
        if not wt:
            continue
        if ap.startswith("/"):
            if not ap.startswith(wt.rstrip("/") + "/"):
                continue
            rel = ap[len(wt.rstrip("/")) + 1:]
        else:
            rel = ap
        if any_match(rel, scope):
            return lid
    return ""


def _rm_inside_scope(text: str, base: str, scope: list) -> bool:
    import shlex
    try:
        toks = shlex.split(text)
    except ValueError:
        return False
    if not toks or posixpath.basename(toks[0]) != "rm" or any(set(t) <= _SHELL_PUNCT for t in toks if t):
        return False
    targets = [t for t in toks[1:] if not t.startswith("-")]
    if not targets or not scope:
        return False
    b = posixpath.normpath(base) if base else ""
    for t in targets:
        p = _norm_path(t, base)
        rel = p[len(b) + 1:] if (b and p.startswith(b.rstrip("/") + "/")) else (t if not t.startswith(("/", "~")) else "")
        if not rel or ".." in rel.split("/") or not any_match(rel, scope):
            return False
    return True


def loop_hit(history: list[str], current: str, window: int, repeat: int) -> Optional[Hit]:
    recent = (history + [current])[-window:]
    n = recent.count(current)
    if n >= repeat:
        return Hit("loop_block", f"Panggilan tool identik {n}x dalam {len(recent)} panggilan terakhir. Kamu berputar. "
                   "Berhenti, ganti pendekatan, atau laporkan blocker ke dalang.", "A", {"repeat": n})
    return None
