"""Bot paketidagi (server-package/app) domen kutubxonasini import qilish uchun yo‘llar.

Windows'dagi embedded Python PYTHONPATH'ni e'tiborsiz qoldiradi, shuning uchun
yo‘llar kod ichida qo‘shiladi.
"""
from __future__ import annotations

import sys

from ..config import Settings

_installed = False


def install_legacy_paths(settings: Settings) -> None:
    global _installed
    if _installed:
        return
    import os
    os.environ.setdefault("BOT_RUNTIME_DIR", str(settings.runtime_dir))
    for index, folder in enumerate((settings.vendor_dir, settings.app_dir)):
        path = str(folder)
        if path not in sys.path:
            sys.path.insert(index, path)
    _installed = True


_SPECIAL: dict = {}


def patch_special_engine(runtime_dir) -> None:
    """Maxsus bo‘lim dvigatelini runtime papkasiga nisbatan yuklash.

    Bot `special-config.json` dagi nisbiy yo‘llarni joriy papkaga nisbatan oladi;
    servis esa loyiha ildizidan ishga tushadi — natijada maxsus bo‘lim ochilmasdi.
    Bot kodi o‘zgartirilmaydi: `Special.engine` xuddi shu mantiq bilan, lekin
    yo‘llarni runtime papkasidan hal qilib almashtiriladi (os.chdir ishlatilmaydi).
    """
    import importlib.util
    import json
    import os
    import threading
    from importlib import import_module
    from pathlib import Path

    import special

    _SPECIAL["runtime"] = Path(runtime_dir).resolve()   # oxirgi sozlama amal qiladi (testlar uchun ham)
    os.environ.setdefault("BOT_RUNTIME_DIR", str(_SPECIAL["runtime"]))
    if getattr(special.Special.engine, "_ihujjat_patched", False):
        return
    lock = threading.Lock()

    def engine(self):
        if hasattr(self, "_engine"):
            return self._engine
        runtime = _SPECIAL["runtime"]

        def resolve(value: str) -> Path:
            path = Path(value)
            return path if path.is_absolute() else (runtime / path).resolve()

        with lock:
            config = json.loads((runtime / "special-config.json").read_text(encoding="utf8"))
            root = resolve(config["engine_root"])
            name = "private_contract_engine"
            if name not in sys.modules:
                spec = importlib.util.spec_from_file_location(
                    name, root / "contract_bot/__init__.py", submodule_search_locations=[str(root / "contract_bot")])
                module = importlib.util.module_from_spec(spec)
                sys.modules[name] = module
                spec.loader.exec_module(module)
            modules = {key: import_module(name + "." + key) for key in ["fields", "companies", "documents", "store"]}
            modules["documents"].ROOT = root
            self._engine = dict(modules, root=root, db_path=resolve(config["db_path"]),
                                output=runtime / "special-generated")
        return self._engine

    engine._ihujjat_patched = True
    special.Special.engine = engine
