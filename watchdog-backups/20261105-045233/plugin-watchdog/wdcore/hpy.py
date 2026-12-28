"""Cari interpreter Python milik Hermes secara andal (tanpa dependensi).

Kasus nyata yang ditangani: shebang `#!/usr/bin/env python3` (token pertama = env, bukan python),
`hermes` berupa wrapper shell, venv di samping binary, dan repo Hermes yang perlu PYTHONPATH.
Setiap kandidat DIVERIFIKASI dengan `import hermes_cli, model_tools` sebelum dipakai.
"""
from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

_CHECK = "import hermes_cli, model_tools; from hermes_cli import plugins; import run_agent"


def _shebang_candidates(herm: str) -> list[str]:
    out: list[str] = []
    try:
        text = Path(herm).read_text(errors="ignore")
    except Exception:
        return out
    lines = text.splitlines()
    first = lines[0] if lines else ""
    if first.startswith("#!"):
        toks = shlex.split(first[2:].strip()) if first[2:].strip() else []
        if toks:
            if os.path.basename(toks[0]) == "env":
                rest = [t for t in toks[1:] if not t.startswith("-") and "=" not in t]
                if rest:
                    w = shutil.which(rest[0])
                    if w:
                        out.append(w)
            else:
                out.append(toks[0])
    # wrapper shell: `exec /path/to/python ...`
    if not first.startswith("#!") or "sh" in first.split("/")[-1][:6]:
        for ln in lines[:60]:
            for t in ln.replace('"', " ").replace("'", " ").split():
                if os.path.basename(t).startswith("python") and t.startswith("/"):
                    out.append(t)
    return out


def _try(py: str, pythonpath: str = "") -> bool:
    if not py or not Path(py).exists():
        return False
    env = dict(os.environ)
    env.pop("WATCHDOG_HOME", None)
    if pythonpath:
        env["PYTHONPATH"] = pythonpath + os.pathsep + env.get("PYTHONPATH", "")
    try:
        p = subprocess.run([py, "-c", _CHECK], capture_output=True, text=True, timeout=90, env=env,
                           cwd=str(Path.home()))
        return p.returncode == 0
    except Exception:
        return False


def resolve(herm: str | None = None, override: str = "") -> dict:
    """Return {"python": str, "pythonpath": str, "tried": [..]}; python == "" bila tidak ada yang valid."""
    herm = herm or shutil.which("hermes") or ""
    cands: list[str] = []
    for c in (override, os.environ.get("WD_HERMES_PYTHON", "")):
        if c:
            cands.append(c)
    if herm:
        cands += _shebang_candidates(herm)
        real = Path(os.path.realpath(herm))
        for d in {real.parent, Path(herm).parent}:
            for n in ("python", "python3"):
                cands.append(str(d / n))
    # venv di sekitar root repo Hermes (launcher `hermes` sering memakai `env python3` = python sistem)
    if herm:
        for par in list(Path(os.path.realpath(herm)).parents)[:5]:
            if (par / "model_tools.py").exists():
                for v in ("venv", ".venv"):
                    for n in ("python", "python3"):
                        cands.append(str(par / v / "bin" / n))
    for n in ("python3", "python"):
        w = shutil.which(n)
        if w:
            cands.append(w)
    cands.append(sys.executable)
    seen: list[str] = []
    for c in cands:
        if c and c not in seen:
            seen.append(c)
    # kemungkinan root repo Hermes (untuk PYTHONPATH bila tidak ter-install sebagai paket)
    roots: list[str] = []
    if herm:
        for par in list(Path(os.path.realpath(herm)).parents)[:5]:
            if (par / "model_tools.py").exists():
                roots.append(str(par))
    tried = []
    for c in seen:
        if _try(c):
            return {"python": c, "pythonpath": "", "tried": tried + [c]}
        tried.append(c)
        for r in roots:
            if _try(c, r):
                return {"python": c, "pythonpath": r, "tried": tried}
    return {"python": "", "pythonpath": "", "tried": tried}
