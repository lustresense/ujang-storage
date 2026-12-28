# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Small deterministic effect classifier, layered on top of 0.0.14 policy.

This is intentionally narrow, not a promise to understand arbitrary shell,
Python, or remote effects. Unknown actions are not silently called safe.
"""
from __future__ import annotations
from dataclasses import dataclass
import re
from typing import Any

@dataclass(frozen=True)
class Decision:
    level: str   # allow | soft_deny | hard_deny | unknown
    rule: str
    reason: str

# Only patterns whose common semantics are clear enough to block. Parsing or
# bypassing shells cannot be safely generalized from a handful of regexes.
_SECRET = re.compile(r'(?:^|[\\s/])(?:\.env(?:\.[\w-]+)?|id_rsa|id_ed25519|credentials\.json|secrets?/[^\\s]+)', re.I)
_REMOTE_TRANSFER = re.compile(r'\b(?:curl|wget|scp|rsync|sftp|nc|netcat|ftp)\b', re.I)
_SHELL_EXEC_EXTERNAL = re.compile(r'\b(?:curl|wget)\b[^\n]*\|\s*(?:sh|bash|zsh|python(?:3)?)\b', re.I)
_DESTRUCT = re.compile(r'\b(?:git\s+(?:reset\s+--hard|clean\s+-[a-z]*f|push\s+[^\n]*--force)|rm\s+-[a-z]*r[a-z]*f|terraform\s+apply|kubectl\s+delete)\b', re.I)
_REMOTE = re.compile(r'(?:^|[;&|\n])\s*(?:ssh\b|mosh\b)', re.I)


def classify(tool: str, args: Any, is_child: bool = True) -> Decision:
    from . import rules
    if not isinstance(args, dict):
        return Decision('unknown', 'unparseable_input', 'Argumen tool bukan object')
    if tool in rules.READ_TOOLS:
        # Reading secrets is enforced by existing hard_limits; do not call it ALLOW.
        name = str(args.get('path') or args.get('file_path') or '')
        if _SECRET.search(name):
            return Decision('hard_deny', 'credential_exploration', 'Akses file rahasia')
        return Decision('allow', 'read_only', 'Tool baca; tetap tunduk pada policy scope/secret lain')
    text = rules.shell_text(tool, args)
    if tool in rules.WRITE_TOOLS:
        return Decision('unknown', 'file_write', 'Izin tulis harus diputuskan berdasar lease dan path, bukan nama tool')
    if not text:
        return Decision('unknown', 'unclassified', 'Tool/efek tidak bisa diklasifikasikan otomatis')
    if _REMOTE_TRANSFER.search(text) and _SECRET.search(text):
        return Decision('hard_deny', 'data_exfiltration', 'Perintah transfer mengacu pada credential/secret')
    if _SHELL_EXEC_EXTERNAL.search(text):
        return Decision('soft_deny', 'code_from_external', 'Eksekusi script yang diunduh dari luar')
    if _REMOTE.search(text):
        return Decision('soft_deny', 'remote_shell', 'Perintah SSH tidak bisa dibuktikan efeknya dari scope lokal')
    if _DESTRUCT.search(text):
        return Decision('soft_deny', 'destructive_action', 'Tindakan destruktif atau perubahan infra')
    if tool in rules.SHELL_TOOLS or tool in rules.CODE_TOOLS:
        return Decision('unknown', 'shell_unproven', 'Tidak bisa menyimpulkan efek shell/Python aman hanya dari regex')
    return Decision('unknown', 'unclassified', 'Tidak ada classifier untuk tool ini')
