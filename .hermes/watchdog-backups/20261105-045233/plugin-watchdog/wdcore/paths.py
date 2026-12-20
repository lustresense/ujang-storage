"""Lokasi berkas. Semua dihitung dari HERMES_HOME (default ~/.hermes)."""
from __future__ import annotations

import os
from pathlib import Path


def hermes_home() -> Path:
    env = os.environ.get("HERMES_HOME", "").strip()
    return Path(env).expanduser() if env else Path.home() / ".hermes"


def wd_home() -> Path:
    env = os.environ.get("WATCHDOG_HOME", "").strip()
    return Path(env).expanduser() if env else hermes_home() / "watchdog"


def db_path() -> Path:
    return wd_home() / "watchdog.db"


def policy_path() -> Path:
    return wd_home() / "policy.json"


def config_path() -> Path:
    return wd_home() / "config.json"


def disabled_flag() -> Path:
    return wd_home() / "DISABLED"


def state_db_path() -> Path:
    """Database milik Hermes (dibaca read-only)."""
    return hermes_home() / "state.db"
