#!/usr/bin/env python3
"""iHujjat boshqaruv markazi.

    python boshqaruv.py start [web|bot]   ishga tushirish (fon rejimida)
    python boshqaruv.py stop  [web|bot]   to‘xtatish
    python boshqaruv.py restart           qayta ishga tushirish
    python boshqaruv.py status            holat
    python boshqaruv.py serve             veb-serverni shu oynada ishlatish
    python boshqaruv.py build             interfeysni qayta yig‘ish (Node.js kerak)

Barcha mantiq ihujjat/ops/supervisor.py da.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ihujjat.__main__ import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
