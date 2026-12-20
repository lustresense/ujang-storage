# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Batas antara inti Dalang dan harness. Inti tidak tahu harness mana yang dipakai: semua yang khusus harness
(lokasi data, kunci percakapan, cara menyuntik pesan, nama tool, contoh panggilan steer/stop, cek instalasi)
lewat objek Adapter. Adapter dipilih dari env DALANG_ADAPTER, atau dari berkas `adapter_default.txt` di sebelah
paket inti (diisi oleh paket harness), atau adapter generik."""
from __future__ import annotations

import importlib
import os
from pathlib import Path
from typing import Any, Optional


class Adapter:
    name = "generic"
    spawn_tools: set = {"spawn_worker", "Task", "Agent", "delegate_task"}
    spawn_safe_actions: set = {"list", "stop", "status", "steer"}

    # ---- lokasi dan identitas
    def default_home(self) -> Path:
        return Path.home() / ".dalang"

    def harness_home(self) -> Path:
        return self.default_home()

    def session_key(self) -> str:
        """Kunci percakapan yang stabil dan tepercaya (dari harness, bukan dari teks agent)."""
        return os.environ.get("DALANG_SESSION_KEY", "")

    # ---- pesan ke sesi
    def can_inject(self, ctx: Any) -> bool:
        return False

    def inject(self, ctx: Any, text: str, session_key: str) -> bool:
        return False

    # ---- teks yang menyebut tool harness
    def spawn_name(self) -> str:
        return "tool spawn wayang"

    def steer_call(self, subagent_id: str, message: str) -> str:
        return f"kirim arahan ke wayang {subagent_id}: {message}"

    def stop_call(self, subagent_id: str) -> str:
        return f"hentikan wayang {subagent_id}"

    def owner_cmd(self, sub: str) -> str:
        return f"dalang {sub}"

    # ---- perlindungan diri
    def protected_paths(self) -> list:
        return ["~/.dalang/**"]

    def self_protect_suffixes(self) -> tuple:
        return ("dalang/DISABLED", "dalang/policy.json", "dalang/dalang.db")

    def self_protect_rx(self) -> str:
        return ""

    def protected_services(self) -> list:
        """Nama layanan yang tidak boleh di-restart/stop agent (gateway harness)."""
        return []

    def restart_hint(self) -> str:
        return "restart gateway harness"

    def default_config(self) -> dict:
        return {}

    # ---- papan pendalangan (pesan yang selalu diperbarui + disematkan)
    def board_supported(self) -> bool:
        return False

    def board_send(self, target: dict, text_html: str) -> str:
        return ""

    def board_edit(self, target: dict, msg_id: str, text_html: str) -> bool:
        return False

    def board_pin(self, target: dict, msg_id: str) -> bool:
        return False

    def board_unpin(self, target: dict, msg_id: str) -> bool:
        return False

    # ---- instalasi
    def doctor(self, add) -> None:
        return None

    def acceptance(self, selftest: dict) -> Optional[dict]:
        return None

    def notes(self) -> dict:
        return {}


_ADAPTER: Optional[Adapter] = None


def set(adapter: Adapter) -> None:  # noqa: A001
    global _ADAPTER
    _ADAPTER = adapter


def _discover() -> Adapter:
    name = os.environ.get("DALANG_ADAPTER", "").strip()
    if not name:
        try:
            name = (Path(__file__).resolve().parent.parent / "adapter_default.txt").read_text().strip()
        except Exception:
            name = ""
    if name:
        try:
            mod = importlib.import_module(name)
            a = getattr(mod, "ADAPTER", None)
            if isinstance(a, Adapter):
                return a
        except Exception:
            pass
    return Adapter()


def get() -> Adapter:
    global _ADAPTER
    if _ADAPTER is None:
        _ADAPTER = _discover()
    return _ADAPTER
