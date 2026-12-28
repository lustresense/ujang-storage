# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Menjalankan perintah di repo: lokal atau lewat SSH (WSL). Dipakai dalang verify/integrate-check,
tidak pernah dari hook."""
from __future__ import annotations

import hashlib
import os
import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path

from . import paths, policy as pol_mod


@dataclass
class Result:
    code: int
    out: str
    err: str

    @property
    def ok(self) -> bool:
        return self.code == 0

    def sha(self) -> str:
        return hashlib.sha256((self.out + "\0" + self.err).encode("utf-8", "replace")).hexdigest()


def _ssh_prefix() -> list[str]:
    cfg = pol_mod.load_config()
    pre = cfg.get("remote", {}).get("ssh") or []
    return [os.path.expanduser(x) if isinstance(x, str) and x.startswith("~") else x for x in pre]


def _is_local_cwd(cwd: str) -> bool:
    """Return True if cwd should run locally (not through SSH).
    
    Local paths include:
    - HERMES_HOME and its subdirectories (plugin, cache, state, etc.)
    - DALANG_HOME and its subdirectories
    - Explicitly configured local_prefixes in config.remote.local_prefixes
    
    Empty cwd is NOT local by default - it uses the configured SSH runner (remote/WSL).
    """
    if not cwd:
        return False  # empty cwd = use configured SSH runner (remote/WSL)
    
    cwd_path = Path(cwd).resolve()
    
    # Check HERMES_HOME
    hermes_home = paths.hermes_home().resolve()
    try:
        cwd_path.relative_to(hermes_home)
        return True
    except ValueError:
        pass
    
    # Check DALANG_HOME
    dalang_home = paths.dl_home().resolve()
    try:
        cwd_path.relative_to(dalang_home)
        return True
    except ValueError:
        pass
    
    # Check configured local prefixes
    cfg = pol_mod.load_config()
    local_prefixes = cfg.get("remote", {}).get("local_prefixes") or []
    for prefix in local_prefixes:
        try:
            prefix_path = Path(os.path.expanduser(prefix)).resolve()
            cwd_path.relative_to(prefix_path)
            return True
        except ValueError:
            continue
    
    return False


def run(cmd: str, cwd: str = "", timeout: int = 0) -> Result:
    """Jalankan `cmd` (string shell) di `cwd` pada mesin repo."""
    cfg = pol_mod.load_config()
    timeout = timeout or int(cfg.get("remote", {}).get("timeout_seconds", 120))
    full = f"cd {shlex.quote(cwd)} && {cmd}" if cwd else cmd
    
    # Explicit local routing: HERMES_HOME, DALANG_HOME, and configured local_prefixes run locally
    if _is_local_cwd(cwd):
        argv = ["bash", "-lc", full]
    else:
        pre = _ssh_prefix()
        argv = pre + [full] if pre else ["bash", "-lc", full]
    
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        return Result(p.returncode, p.stdout, p.stderr)
    except subprocess.TimeoutExpired as e:
        return Result(124, (e.stdout or "") if isinstance(e.stdout, str) else "", f"timeout after {timeout}s")
    except FileNotFoundError as e:
        return Result(127, "", str(e))


def git(repo: str, *args: str, timeout: int = 0) -> Result:
    return run("git " + " ".join(shlex.quote(a) for a in args), cwd=repo, timeout=timeout)
