#!/usr/bin/env python3
"""Tizim nazorati: soatlik zaxira, sog‘liq tekshiruvi, Telegram kanaliga ogohlantirish."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ihujjat.config import load_settings  # noqa: E402
from ihujjat.ops.monitor import run  # noqa: E402

if __name__ == "__main__":
    import os
    if os.name != "nt":
        os.umask(0o077)  # zaxira nusxalari faqat egasiga ochiq — audit H4
    sys.exit(run(load_settings()))
