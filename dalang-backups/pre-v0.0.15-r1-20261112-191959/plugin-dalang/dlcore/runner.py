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

from . import policy as pol_mod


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


def run(cmd: str, cwd: str = "", timeout: int = 0) -> Result:
    """Jalankan `cmd` (string shell) di `cwd` pada mesin repo."""
    cfg = pol_mod.load_config()
    timeout = timeout or int(cfg.get("remote", {}).get("timeout_seconds", 120))
    full = f"cd {shlex.quote(cwd)} && {cmd}" if cwd else cmd
    pre = _ssh_prefix()
    # Jika cmd sudah berupa pemanggilan SSH (misal acceptance menyertakan ssh wsl-khatmine),
    # jangan bungkus lagi dengan SSH prefix agar tidak nested SSH yang gagal di target.
    if pre and cmd.strip().startswith("ssh "):
        argv = ["bash", "-lc", cmd]
    else:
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
