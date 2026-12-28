# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Lokasi berkas. Root data dari env DALANG_HOME; bila kosong, dari adapter harness."""
from __future__ import annotations

import os
from pathlib import Path

from . import adapter


def harness_home() -> Path:
    return adapter.get().harness_home()


def dl_home() -> Path:
    env = os.environ.get("DALANG_HOME", "").strip()
    return Path(env).expanduser() if env else adapter.get().default_home()


def db_path() -> Path:
    return dl_home() / "dalang.db"


def policy_path() -> Path:
    return dl_home() / "policy.json"


def config_path() -> Path:
    return dl_home() / "config.json"


def disabled_flag() -> Path:
    return dl_home() / "DISABLED"


def state_db_path() -> Path:
    """Database milik harness (dibaca read-only), bila ada."""
    return harness_home() / "state.db"
