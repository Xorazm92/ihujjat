"""Ekspluatatsiya buyruqlari: zaxira, tekshirish, tiklash, ishga tushirishdan oldingi nazorat.

    python -m ihujjat backup
    python -m ihujjat verify-backup runtime/backups/ihujjat-….zip
    python -m ihujjat restore runtime/backups/ihujjat-….zip --yes
    python -m ihujjat check
    python -m ihujjat permissions [--fix]
"""
from __future__ import annotations

import json
import shutil
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from ..config import Settings
from .supervisor import http_ok


def run(command: str, args: list[str], settings: Settings) -> int:
    from . import permissions
    return {"backup": _backup, "verify-backup": _verify, "restore": _restore, "check": check,
            "permissions": permissions.run}[command](args, settings)


def _backup(_args, settings: Settings) -> int:
    from .monitor import backup_now
    path = backup_now(settings)
    print(f"  ✓ Zaxira nusxa: {path} ({path.stat().st_size // 1024} KB)")
    return 0


def _file(args: list[str]) -> Path | None:
    files = [a for a in args if not a.startswith("--")]
    return Path(files[0]).resolve() if files else None


def _verify(args, settings: Settings) -> int:
    from .monitor import prepare, verify
    path = _file(args)
    if not path or not path.is_file():
        print("  ! Fayl ko‘rsatilmagan yoki topilmadi.")
        return 2
    prepare(settings)
    try:
        manifest = verify(path)
    except Exception as error:  # noqa: BLE001 — foydalanuvchiga aniq natija
        print(f"  ! Zaxira nusxa buzilgan: {type(error).__name__}")
        return 1
    print(f"  ✓ To‘g‘ri: {len(manifest['files'])} ta fayl, yaratilgan {manifest['created_at']}")
    return 0


def _services_running(settings: Settings) -> list[str]:
    running = []
    if http_ok(f"http://127.0.0.1:{settings.port}/api/health"):
        running.append("web")
    try:
        state = json.loads((settings.runtime_dir / "runtime.json").read_text(encoding="utf-8"))
        from .supervisor import pid_alive
        if state.get("state") in {"polling", "starting"} and pid_alive(int(state.get("pid") or 0)):
            running.append("bot")
    except (OSError, ValueError):
        pass
    return running


def _restore(args, settings: Settings) -> int:
    path = _file(args)
    if not path or not path.is_file():
        print("  ! Fayl ko‘rsatilmagan yoki topilmadi.")
        return 2
    if "--yes" not in args:
        print("  ! Tiklash joriy bazani almashtiradi. Tasdiqlash uchun --yes qo‘shing.")
        return 2
    running = _services_running(settings)
    if running:
        print(f"  ! Avval xizmatlarni to‘xtating ({', '.join(running)}): python boshqaruv.py stop")
        return 1
    if _verify([str(path)], settings):
        return 1
    from .monitor import prepare
    from .restore import DEFAULT_GAP, RestoreError, restore
    prepare(settings)
    gap = DEFAULT_GAP
    for arg in args:
        if arg.startswith("--gap="):
            gap = int(arg.split("=", 1)[1])
    try:
        report = restore(settings.runtime_dir, path, gap)
    except RestoreError as error:
        print(f"  ! {error}")
        return 1
    if report.get("safety_copy"):
        print(f"  ✓ Almashtirilgan holat saqlandi: {report['safety_copy']}")
    if report["configs_restored"] or report["engine_files_restored"]:
        print(f"  ✓ Tiklangan sozlamalar: {', '.join(report['configs_restored']) or '—'}; dvigatel fayllari: {report['engine_files_restored']}")
    hj = report["hj"]
    print(f"  ✓ Baza tiklandi: {settings.db_path}\n  ✓ HJ raqamlari: zaxirada {hj['backup']}, keyingisi {hj['next_after'] + 1} dan")
    for key, value in (report.get("special_counters") or {}).items():
        print(f"  ✓ Shartnoma raqami {key}: zaxirada {value['backup']}, keyingisi {value['next_after'] + 1} dan")
    print("  • Hisobot: restore-status.json\n  • Endi ishga tushiring: python boshqaruv.py start")
    return 0


def check(_args, settings: Settings) -> int:
    """Production uchun ishga tushirishdan oldingi tekshiruv. Sirlar chop etilmaydi."""
    problems, warnings, ok = [], [], []

    def item(cond: bool, good: str, bad: str, fatal: bool = True) -> None:
        if cond:
            ok.append(good)
        else:
            (problems if fatal else warnings).append(bad)

    item(bool(settings.bot_token), "Bot tokeni bor", "TELEGRAM_BOT_TOKEN yo‘q — kirish va bot ishlamaydi")
    item(settings.auth_mode == "telegram", "Kirish: Telegram", "WEB_AUTH=local — bitta umumiy hisob (faqat lokal test uchun)")
    item(not settings.topup_allowed, "Test to‘ldirish o‘chirilgan",
         "WEB_DEMO_TOPUP=1 — egasi tugma bilan Ucoin qo‘sha oladi (production'da 0 bo‘lishi shart)")
    item(not settings.public_url or settings.public_url.startswith("https://"), "PUBLIC_URL to‘g‘ri",
         "PUBLIC_URL https:// bilan boshlanishi kerak")
    item(bool(settings.public_url), "PUBLIC_URL berilgan",
         "PUBLIC_URL bo‘sh — ommaviy HTTPS manzil sozlanmagan")
    item(settings.host in {"127.0.0.1", "::1", "localhost"}, "Veb faqat lokal interfeysda (proksi orqali)",
         f"WEB_HOST={settings.host} — server to‘g‘ridan-to‘g‘ri tarmoqqa ochiq; HTTPS proksi ortida 127.0.0.1 tavsiya etiladi",
         fatal=False)
    item((settings.static_dir / "index.html").is_file(), "Interfeys yig‘ilgan", "frontend/dist yo‘q — python boshqaruv.py build")
    item(settings.runtime_dir.is_dir(), "Runtime papka bor", f"{settings.runtime_dir} topilmadi")
    if settings.db_path.is_file():
        with closing(sqlite3.connect(f"file:{settings.db_path}?mode=ro", uri=True)) as db:
            item(db.execute("PRAGMA quick_check").fetchone()[0] == "ok", "Baza butun", "Baza butunligi buzilgan!")
    else:
        warnings.append("Baza hali yaratilmagan (birinchi ishga tushishda yaratiladi)")
    privacy = settings.runtime_dir / "privacy-config.json"
    item(privacy.is_file(), "Maxfiylik sozlamasi bor", "privacy-config.json yo‘q — rozilik oynasi o‘chiq", fatal=False)
    if privacy.is_file():
        from ..infrastructure.privacy_policy import status as policy_status
        try:
            state, note = policy_status(settings.legal_dir, json.loads(privacy.read_text(encoding="utf-8")))
        except ValueError:
            state, note = "invalid", "privacy-config.json o‘qilmadi"
        item(state == "active", f"Maxfiylik: {note}",
             f"Maxfiylik siyosati sayt, cookie va IP ni qamramaydi — {note} (audit C4)")
    status = settings.runtime_dir / "backup-status.json"
    try:
        created = datetime.fromisoformat(json.loads(status.read_text(encoding="utf-8"))["created_at"])
        hours = (datetime.now(timezone.utc) - created).total_seconds() / 3600
        item(hours < 3, f"Oxirgi zaxira {hours:.1f} soat oldin", f"Oxirgi zaxira {hours:.0f} soat oldin — monitor ishlayaptimi?",
             fatal=False)
    except (OSError, ValueError, KeyError):
        warnings.append("Zaxira hali olinmagan — python boshqaruv.py backup")
    free = shutil.disk_usage(settings.runtime_dir).free // (1024 ** 2) if settings.runtime_dir.is_dir() else 0
    item(free > 500, f"Diskda {free} MB bo‘sh", f"Diskda faqat {free} MB qoldi", fatal=free < 100)
    from .permissions import audit
    loose = audit(settings)
    item(not loose, "Baza, zaxiralar, sozlamalar va .env faqat egasiga ochiq",
         f"{len(loose)} ta maxfiy fayl/papkaga boshqa foydalanuvchilar ham kira oladi — python -m ihujjat permissions")
    try:
        mon = json.loads((settings.runtime_dir / "monitor-status.json").read_text(encoding="utf-8"))
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(mon["checked_at"])).total_seconds()
        item(mon.get("state") == "monitoring" and age < 300, "Monitor ishlayapti",
             "Monitor javob bermayapti — python boshqaruv.py install-service")
    except (OSError, ValueError, KeyError):
        problems.append("Monitor ishga tushmagan (soatlik zaxira va ogohlantirish yo‘q) — python boshqaruv.py install-service")
    for line in ok:
        print(f"  ✓ {line}")
    for line in warnings:
        print(f"  • {line}")
    for line in problems:
        print(f"  ! {line}")
    print(f"\n  Natija: {'TAYYOR' if not problems else 'TAYYOR EMAS'} ({len(problems)} muammo, {len(warnings)} ogohlantirish)")
    return 1 if problems else 0
