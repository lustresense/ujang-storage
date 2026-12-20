#!/usr/bin/env python3
# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Entry point dalang. Dipasang sebagai ~/.local/bin/dalang dan ~/.hermes/dalang/dalang."""
import os
import sys
from pathlib import Path

_HERE = Path(os.path.realpath(__file__)).parent
sys.path.insert(0, str(_HERE))

from dlcore.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
