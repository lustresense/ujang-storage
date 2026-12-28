# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Satu-satunya cara paket ini menemukan Python Hermes dan memanggil CLI Hermes (tanpa dependensi).

Bentuk instalasi Hermes yang ditangani (semuanya nyata):
- launcher lama `~/.local/bin/hermes`: `#!/usr/bin/env bash; unset PYTHONPATH; exec "<repo>/venv/bin/hermes" "$@"`
- launcher bundle baru: bash dengan `PYTHON=...` lalu `exec "$PYTHON" -P -c ...`
- console script venv: shebang langsung ke `<venv>/bin/python`
- launcher repo `<repo>/hermes`: `#!/usr/bin/env python3`
- instalasi non-git (tanpa tests/), venv di `$HERMES_HOME/hermes-agent/venv`

Prinsip: launcher dipakai APA ADANYA bila terbukti jalan (tidak pernah dijalankan dengan interpreter lain).
Bila tidak jalan, pakai entry point resmi `hermes_cli.main:main` (sama dengan console script Hermes)
lewat Python yang sudah diverifikasi bisa meng-import modul yang dipakai dalang.
"""
from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

# Wajib: paket CLI + sistem plugin. Modul runtime lain berbeda antarversi Hermes (0.20.5: model_tools/run_agent di
# root; versi lebih baru boleh memindahkannya ke paket agent), jadi cukup salah satu yang ditemukan.
_CHECK = ("import importlib.util as u, sys; import hermes_cli; from hermes_cli import plugins; "
          "sys.exit(0 if any(u.find_spec(m) for m in ('model_tools', 'run_agent', 'agent.tool_executor', "
          "'agent')) else 1)")
ENTRY = "import sys; sys.argv[0] = 'hermes'; from hermes_cli.main import main; sys.exit(main())"


def _first_line(p: str) -> str:
    try:
        with open(p, "r", errors="ignore") as f:
            return f.readline().strip()
    except Exception:
        return ""


def _shebang_interp(p: str) -> str:
    first = _first_line(p)
    if not first.startswith("#!"):
        return ""
    try:
        toks = shlex.split(first[2:].strip())
    except ValueError:
        toks = first[2:].split()
    if not toks:
        return ""
    if os.path.basename(toks[0]) == "env":
        rest = [t for t in toks[1:] if not t.startswith("-") and "=" not in t]
        return (shutil.which(rest[0]) or "") if rest else ""
    return toks[0]


def _is_python(p: str) -> bool:
    return os.path.basename(p).startswith("python")


_SHELLS = {"env", "bash", "sh", "dash", "zsh", "ksh", "busybox", "exec", "nohup", "setsid", "timeout"}


def _is_script(p: str) -> bool:
    return _first_line(p).startswith("#!")


def _launcher_chain(herm: str, depth: int = 0) -> tuple[list[str], list[str]]:
    """Ikuti launcher sampai script terakhir (symlink, wrapper shell -> console script venv).
    Return (python_kandidat urut dari yang paling dekat dengan gateway, root_repo).
    Interpreter shell (/usr/bin/env, bash, ...) dan binary tidak pernah dijadikan kandidat."""
    pys: list[str] = []
    roots: list[str] = []
    if not herm or depth > 3:
        return pys, roots
    real = os.path.realpath(herm)
    interp = _shebang_interp(real)
    if interp and _is_python(interp):
        # script python (console script venv / launcher repo): interpreter-nya = python yang dipakai Hermes
        pys.append(interp)
        for d in dict.fromkeys((Path(real).parent, Path(herm).parent)):
            pys += [str(d / "python3"), str(d / "python")]
    elif interp:
        # wrapper shell: ikuti path absolut yang di-exec (lewati baris shebang dan interpreter shell)
        try:
            body = Path(real).read_text(errors="ignore").split("\n", 1)[1]
        except Exception:
            body = ""
        for tok in re.findall(r"(/[^\s\"'`;|&()]+)", body):
            if tok == real or os.path.basename(tok) in _SHELLS or not os.path.isfile(tok):
                continue
            if _is_python(tok):
                pys.append(tok)
            elif _is_script(tok) and os.access(tok, os.X_OK):
                p2, r2 = _launcher_chain(tok, depth + 1)
                pys += p2
                roots += r2
    for par in list(Path(real).parents)[:6]:
        if (par / "model_tools.py").exists() or (par / "hermes_cli").is_dir():
            roots.append(str(par))
            for v in ("venv", ".venv"):
                pys += [str(par / v / "bin" / "python3"), str(par / v / "bin" / "python")]
    return pys, roots


def _standard_pythons() -> list[str]:
    out: list[str] = []
    homes = [os.environ.get("HERMES_HOME", ""), str(Path.home() / ".hermes")]
    for h in homes:
        if not h:
            continue
        for v in ("hermes-agent/venv", "hermes-agent/.venv"):
            out += [str(Path(h) / v / "bin" / "python3"), str(Path(h) / v / "bin" / "python")]
    return out


def _env(pythonpath: str = "") -> dict:
    env = dict(os.environ)
    env.pop("DALANG_HOME", None)
    if pythonpath:
        env["PYTHONPATH"] = pythonpath + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    return env


def _try(py: str, pythonpath: str = "") -> bool:
    if not py or not os.path.isfile(py):
        return False
    try:
        p = subprocess.run([py, "-c", _CHECK], capture_output=True, text=True, timeout=120,
                           env=_env(pythonpath), cwd=str(Path.home()))
        return p.returncode == 0
    except Exception:
        return False


def find_hermes() -> str:
    return shutil.which("hermes") or next(
        (str(p) for p in (Path.home() / ".local" / "bin" / "hermes",) if p.exists()), "")


def resolve(herm: str | None = None, override: str = "") -> dict:
    """Return {"python", "pythonpath", "tried"}; python == "" bila tidak ada yang valid."""
    herm = herm or find_hermes()
    cands: list[str] = [c for c in (override, os.environ.get("DALANG_HERMES_PYTHON", "")) if c]
    chain_py, roots = _launcher_chain(herm) if herm else ([], [])
    cands += chain_py + _standard_pythons()
    for n in ("python3", "python"):
        w = shutil.which(n)
        if w:
            cands.append(w)
    cands.append(sys.executable)
    seen: list[str] = []
    for c in cands:
        if c and c not in seen:
            seen.append(c)
    tried: list[str] = []
    for c in seen:
        if not os.path.isfile(c):
            continue
        tried.append(c)
        if _try(c):
            return {"python": c, "pythonpath": "", "tried": tried}
        for r in dict.fromkeys(roots):
            if _try(c, r):
                return {"python": c, "pythonpath": r, "tried": tried}
    return {"python": "", "pythonpath": "", "tried": tried}


def launcher_ok(herm: str) -> bool:
    """Launcher terbukti jalan: `plugins list` meng-import modul plugin + YAML (tidak seperti --version)."""
    if not herm or not os.path.exists(herm):
        return False
    try:
        p = subprocess.run([herm, "plugins", "list"], capture_output=True, text=True, timeout=120,
                           env=_env(), cwd=str(Path.home()), stdin=subprocess.DEVNULL)
        return p.returncode == 0
    except Exception:
        return False


def hermes_argv(herm: str | None = None, py: str = "", pythonpath: str = "") -> list[str]:
    """Prefix argv untuk menjalankan CLI Hermes. [] bila tidak ada cara yang jalan."""
    herm = herm or find_hermes()
    if herm and launcher_ok(herm):
        return [herm]
    if not py:
        r = resolve(herm)
        py, pythonpath = r["python"], r["pythonpath"]
    if py:
        return (["env", f"PYTHONPATH={pythonpath}"] if pythonpath else []) + [py, "-c", ENTRY]
    return []


_HELP_CACHE: dict = {}


def cli_supports(argv: list[str], sub: list[str], flag: str) -> bool:
    """True bila `hermes <sub...> --help` versi TERPASANG menyebut `flag`. Flag Hermes berbeda antarversi
    (mis. `chat --oneshot` baru ada setelah 0.20.5), jadi jangan pernah mengasumsikan."""
    key = (tuple(argv), tuple(sub))
    if key not in _HELP_CACHE:
        try:
            p = subprocess.run(list(argv) + list(sub) + ["--help"], capture_output=True, text=True, timeout=120,
                               env=_env(), cwd=str(Path.home()), stdin=subprocess.DEVNULL)
            _HELP_CACHE[key] = (p.stdout or "") + (p.stderr or "")
        except Exception:
            _HELP_CACHE[key] = ""
    return re.search(r"(?<![\w-])" + re.escape(flag) + r"(?![\w-])", _HELP_CACHE[key]) is not None


def configured_argv() -> list[str]:
    """argv yang disimpan installer di config dalang; fallback ke deteksi ulang."""
    try:
        from dlcore import policy
        v = policy.load_config().get("hermes_argv")
        if isinstance(v, list) and v and os.path.exists(v[0] if v[0] != "env" else v[2]):
            return [str(x) for x in v]
    except Exception:
        pass
    return hermes_argv()
