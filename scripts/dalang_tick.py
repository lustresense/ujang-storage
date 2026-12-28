# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Cron Hermes --no-agent tiap menit. Stdout dikirim ke owner; kosong = diam."""
import os
import sys
from pathlib import Path

home = Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")
sys.path.insert(0, str(home / "plugins" / "dalang"))

from dlcore import tick  # noqa: E402

out = tick.run()
if out:
    print(out)
