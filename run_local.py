#!/usr/bin/env python3
"""Telegram botni shu oynada ishga tushirish (fon rejimi uchun: python boshqaruv.py start bot)."""
import os
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

from ihujjat.config import load_settings  # noqa: E402
from ihujjat.infrastructure.legacy import install_legacy_paths, patch_special_engine  # noqa: E402

settings = load_settings()
install_legacy_paths(settings)
patch_special_engine(settings.runtime_dir)  # maxsus bo‘lim yo‘llari runtime papkasidan
os.environ.setdefault("TELEGRAM_BOT_TOKEN", settings.bot_token)
os.environ.setdefault("BOT_RUNTIME_DIR", str(settings.runtime_dir))

if __name__ == "__main__":
    if os.name != "nt":
        os.umask(0o077)  # yangi fayllar (baza, jurnallar) faqat egasiga ochiq — audit H4
    import bot  # server-package/app/bot.py
    from ihujjat.infrastructure.telegram_login import install
    install(bot)  # saytga Telegram orqali kirish (bot kodini o‘zgartirmasdan)
    from ihujjat.infrastructure.billing_guard import install_scoped_recovery
    install_scoped_recovery()  # bot ishga tushganda faqat o‘z rezervlarini bo‘shatadi (veb Word jarayoni buzilmaydi)
    from ihujjat.infrastructure.pricing import install as install_pricing
    install_pricing()  # bepul hujjatlar limiti sayt bilan bir xil (bot paketi o‘zgartirilmaydi)
    from ihujjat.infrastructure.privacy_policy import install as install_policy
    install_policy(settings.legal_dir)  # sayt bilan bir xil siyosat versiyasi va rozilik oynasi (egasi faollashtirsa)
    from ihujjat.infrastructure.notifications import install as install_notifications
    # Ishonchli yetkazish navbati (outbox): bot jarayoni ham ishlaydi — veb to‘xtab qolsa ham xabarlar boradi.
    # Vazifa atomar olinadi, shuning uchun veb bilan bir vaqtda ishlashi xavfsiz.
    from ihujjat.infrastructure.database import connect
    from ihujjat.infrastructure.outbox import OutboxWorker
    from ihujjat.infrastructure.repositories import SqliteUnitOfWork
    from ihujjat.infrastructure.telegram import TelegramGateway
    _gateway = TelegramGateway(settings.bot_token)
    _worker = OutboxWorker(lambda: SqliteUnitOfWork(connect(settings.db_path), _gateway, settings.runtime_dir))
    _worker.start()
    install_notifications(settings.bot_token, _worker)  # sayt bilan bir xil bildirishnomalar (to‘ldirish, ruxsatlar)
    # special-config.json dagi nisbiy yo‘llar (maxsus dvigatel, 90 kunlik tozalash) runtime'ga nisbatan.
    os.chdir(settings.runtime_dir)
    from run_local import main  # server-package/app/run_local.py
    sys.exit(main())
