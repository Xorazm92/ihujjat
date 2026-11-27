"""Tizim nazorati: soatlik zaxira nusxa, sog‘liq tekshiruvi va Telegram kanaliga ogohlantirish.

Bot paketidagi `monitor.py` (zaxira va ogohlantirish mantiqi) o‘zgartirilmasdan ishlatiladi.
Faqat sog‘liq tekshiruvi hozirgi arxitekturaga moslanadi:
  * eski Mini App serveri (127.0.0.1:8765) o‘rniga veb-sayt `/api/health`;
  * PUBLIC_URL berilsa — tashqi `https://…/api/health`;
  * tarmoqning qisqa uzilishlari (bot o‘zi qayta ulanadi) alohida ogohlantirish emas —
    bot 90 soniyadan ortiq javob bermasa, bu "bot" muammosi sifatida xabar qilinadi;
  * ishga tushganda eski hodisalar qayta yuborilmaydi.
"""
from __future__ import annotations

import json
import os
from contextlib import contextmanager
from pathlib import Path

from ..config import Settings

TRANSIENT_SOURCES = {"network", "telegram-api", "poll-loop"}
MONITOR_USER_AGENT = "iHujjat-monitor/1.0 (+health-check)"


def _tolerate_missing_numbering() -> None:
    """Yangi o‘rnatishda (maxsus shartnoma hali berilmagan) raqamlash bazasi yo‘q — zaxira yiqilmasin.

    Bot paketidagi `snapshot_numbering` mavjud bo‘lmagan bazani ochishda xato beradi va BUTUN zaxira to‘xtaydi.
    Bunday holda zaxiraga bo‘sh `counters` jadvali yoziladi (berilgan raqam yo‘q — tiklashda hech narsa yo‘qolmaydi).
    Runtime papkasida yangi fayl yaratilmaydi.
    """
    import sqlite3
    from contextlib import closing
    import operations
    if getattr(operations.snapshot_numbering, "_ihujjat", False):
        return
    original = operations.snapshot_numbering

    def snapshot_numbering(source, target):
        if Path(source).resolve().is_file():
            return original(source, target)
        with closing(sqlite3.connect(target)) as dst:
            dst.execute("CREATE TABLE counters(company TEXT,kind TEXT,year INTEGER,last_number INTEGER,"
                        "PRIMARY KEY(company,kind,year))")
            dst.commit()
    snapshot_numbering._ihujjat = True
    operations.snapshot_numbering = snapshot_numbering


def prepare(settings: Settings):
    """Bot paketini yuklab, moslashtirilgan `monitor` modulini qaytaradi."""
    from ..infrastructure.legacy import install_legacy_paths
    install_legacy_paths(settings)
    os.environ.setdefault("TELEGRAM_BOT_TOKEN", settings.bot_token)
    os.environ["BOT_RUNTIME_DIR"] = str(settings.runtime_dir.resolve())
    os.environ["PUBLIC_URL"] = settings.public_url          # bo‘sh — tashqi tekshiruv yo‘q

    _tolerate_missing_numbering()
    import monitor
    if getattr(monitor.health_issues, "_ihujjat", False):
        return monitor
    original = monitor.health_issues
    web = os.environ.get("MONITOR_WEB_URL") or f"http://127.0.0.1:{settings.port}/api/health"
    public = settings.public_url

    def fetch(url: str) -> bool:
        import urllib.request
        if url == "http://127.0.0.1:8765/health":
            url = web
        elif public and url == public + "/health":
            url = public + "/api/health"
        # Cloudflare standart "Python-urllib/x.y" ni bot deb 403 qaytaradi — o‘z nomimiz bilan so‘raymiz.
        request = urllib.request.Request(url, headers={"User-Agent": MONITOR_USER_AGENT, "Accept": "application/json"})
        with urllib.request.urlopen(request, timeout=8) as response:
            return json.load(response).get("ok") is True

    def health_issues(runtime, now=None, fetch_=None):
        issues = original(runtime, now, fetch_ or fetch)
        if "miniapp" in issues:
            issues.pop("miniapp")
            issues["web"] = "Veb-sayt mahalliy serveri javob bermayapti."
        if "tunnel" in issues:
            issues["tunnel"] = "Sayt tashqi HTTPS manzilidan ochilmayapti."
        return issues

    health_issues._ihujjat = True
    monitor.health_issues = health_issues

    original_init = monitor.Monitor.__init__

    def init(self, runtime, code, notify=None):
        original_init(self, runtime, code, notify)
        # Ishga tushishdan oldingi hodisalar qayta yuborilmasin.
        events = Path(runtime) / "events.jsonl"
        try:
            lines = events.read_text(encoding="utf8").splitlines()
            self.event_seen = json.loads(lines[-1]).get("at") if lines else None
        except (OSError, ValueError):
            pass
        send = self.notify

        def notify_filtered(text: str) -> bool:
            if text.startswith("⚠️ Ichki xato: ") and text[len("⚠️ Ichki xato: "):].split(":")[0] in TRANSIENT_SOURCES:
                return True          # "yuborildi" deb belgilanadi — takror urinmaydi
            return send(text)
        self.notify = notify_filtered

    monitor.Monitor.__init__ = init
    return monitor


@contextmanager
def _in_runtime(settings: Settings):
    """special-config.json dagi nisbiy yo‘llar (zaxira nusxada) runtime papkasiga nisbatan hal qilinadi."""
    previous = os.getcwd()
    os.chdir(settings.runtime_dir)
    try:
        yield
    finally:
        os.chdir(previous)


def run(settings: Settings) -> int:
    module = prepare(settings)
    os.chdir(settings.runtime_dir)   # uzoq ishlovchi jarayon — doimiy
    return module.main() or 0


def backup_now(settings: Settings) -> Path:
    """Darhol izchil zaxira nusxa (SQLite backup API + kod + sozlamalar, SHA-256 manifest)."""
    prepare(settings)
    from operations import make_backup
    with _in_runtime(settings):
        return make_backup(settings.runtime_dir.resolve(), settings.app_dir)


def verify(path: Path) -> dict:
    from operations import verify_backup
    return verify_backup(path)
