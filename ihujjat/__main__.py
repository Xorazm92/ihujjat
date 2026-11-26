"""CLI: python -m ihujjat [serve|start|stop|restart|status|build] [web|bot]"""
from __future__ import annotations

import os
import sys

USAGE = """Foydalanish:
  python -m ihujjat serve              veb-serverni shu oynada ishga tushirish
  python -m ihujjat start [web|bot]    xizmatlarni fon rejimida ishga tushirish
  python -m ihujjat stop  [web|bot]    to‘xtatish
  python -m ihujjat restart [web|bot]  qayta ishga tushirish
  python -m ihujjat status             holatni ko‘rish
  python -m ihujjat build              React interfeysini yig‘ish (npm)
  python -m ihujjat install-service    doimiy xizmat (systemd): avto-start va qayta tiklanish
  python -m ihujjat uninstall-service  doimiy xizmatni olib tashlash
  python -m ihujjat logs [web|bot|monitor]  xizmat jurnalining oxiri
  python -m ihujjat backup             darhol zaxira nusxa (runtime/backups/*.zip)
  python -m ihujjat verify-backup FILE zaxira nusxani tekshirish (SHA-256)
  python -m ihujjat restore FILE --yes zaxiradan bazani tiklash (avval joriy holat zaxiralanadi)
  python -m ihujjat check              ishga tushirishdan oldingi tekshiruv (sozlamalar, baza, interfeys)
  python -m ihujjat permissions [--fix] maxfiy fayllar ruxsatlari (baza, zaxira, .env)"""

# Baza, zaxira va hujjatlar bilan ishlaydigan buyruqlar yangi fayllarni faqat egasiga ochiq yaratadi (audit H4).
PRIVATE_COMMANDS = {"serve", "backup", "restore", "verify-backup", "check", "permissions"}


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    args = list(sys.argv[1:] if argv is None else argv)
    command = (args.pop(0) if args else "status").lower()
    only = set(args) or None

    if command in PRIVATE_COMMANDS and os.name != "nt":
        os.umask(0o077)
    from .config import load_settings
    settings = load_settings()
    if command == "serve":
        from .bootstrap import serve
        serve(settings)
        return 0

    from .ops import supervisor as ops
    from .ops.supervisor import Supervisor, build_frontend
    sup = Supervisor(settings)
    managed = ops.service_available() and any((ops.UNIT_DIR / f"{n}.service").exists() for n in ops.UNITS)
    if managed and command in {"start", "stop", "restart"}:
        names = [f"ihujjat-{n}.service" for n in (only or {"web", "bot", "monitor"})
                 if (ops.UNIT_DIR / f"ihujjat-{n}.service").exists()]
        result = ops.systemctl(command, *names)
        print(f"  {'✓' if result.returncode == 0 else '!'} systemctl {command}: {result.stderr.strip() or 'bajarildi'}")
        ops.services_status()
        return result.returncode
    if command == "status" and managed:
        ops.services_status()
        print(f"  Veb: http://localhost:{settings.port}  ({'javob beryapti' if ops.http_ok(f'http://127.0.0.1:{settings.port}/api/health') else 'javob yo‘q'})")
    elif command == "status":
        sup.status()
    elif command == "install-service":
        if not (settings.static_dir / "index.html").is_file():
            build_frontend(settings)
        return 0 if ops.install_services(settings) else 1
    elif command == "uninstall-service":
        ops.uninstall_services()
    elif command == "logs":
        name = next(iter(only or {"web"}))
        if managed:
            os.execvp("journalctl", ["journalctl", "--user", "-u", f"ihujjat-{name}.service", "-n", "80", "--no-pager"])
        log = settings.runtime_dir / f"{name}.log"
        print(log.read_text(encoding="utf-8", errors="replace")[-8000:] if log.exists() else "Jurnal yo‘q.")
    elif command == "start":
        if not (settings.static_dir / "index.html").is_file():
            build_frontend(settings)
        sup.start(only)
    elif command == "stop":
        sup.stop(only)
    elif command == "restart":
        sup.stop(only)
        sup.start(only)
    elif command == "build":
        return 0 if build_frontend(settings) else 1
    elif command in {"backup", "verify-backup", "restore", "check", "permissions"}:
        from .ops import maintenance
        return maintenance.run(command, args, settings)
    else:
        print(USAGE)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
