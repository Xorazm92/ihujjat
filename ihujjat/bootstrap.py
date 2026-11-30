"""Composition root: barcha adapterlar va servislar shu yerda bir marta ulanadi.

Boshqa hech bir modul konkret adapterni o‘zi yaratmaydi — bu testlarda
istalgan qismni almashtirishni osonlashtiradi.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

from .config import Settings, load_settings
from .infrastructure.legacy import install_legacy_paths, patch_special_engine


@dataclass
class Container:
    settings: Settings
    catalog: "CatalogService"
    studio: "StudioService"
    account: "AccountService"
    auth: "AuthService"
    admin: "AdminService | None" = None
    probe: "object | None" = None
    worker: "object | None" = None

    def router(self):
        from .interfaces.http.controllers import build_router
        return build_router(self.catalog, self.studio, self.account, self.auth, self.admin, self.probe)


def bot_username_provider(settings: Settings):
    """Bot username: .env (BOT_USERNAME) yoki bot o‘zi yozadigan runtime.json."""
    import json
    import time
    cache = {"at": 0.0, "value": settings.bot_username}

    def get() -> str:
        if settings.bot_username:
            return settings.bot_username
        if time.time() - cache["at"] > 30:
            try:
                data = json.loads((settings.runtime_dir / "runtime.json").read_text(encoding="utf-8"))
                cache["value"] = str(data.get("username") or "")
            except (OSError, ValueError):
                pass
            cache["at"] = time.time()
        return cache["value"]
    return get


def build_container(settings: Settings | None = None, recover_holds: bool = True) -> Container:
    settings = settings or load_settings()
    install_legacy_paths(settings)
    patch_special_engine(settings.runtime_dir)

    import sqlite3
    from types import SimpleNamespace

    from .application.account import AccountService
    from .application.admin import AdminService
    from .application.auth import AuthService
    from .application.catalog import CatalogService
    from .domain.models import User
    from .infrastructure.auth_store import SqliteAuthRepository, adopt_legacy_owner_data
    from .application.studio import StudioService
    from .infrastructure.catalog_source import YurxizmatCatalog
    from .infrastructure.database import ThreadScoped, connect, ensure_schema, release_stale_web_holds
    from .infrastructure.repositories import SqliteUnitOfWork
    from .infrastructure.delivery import TelegramDelivery
    from .infrastructure.requisites import LegacyRequisiteParser
    from .infrastructure.telegram import TelegramGateway
    from .infrastructure.templates import TemplateRegistry

    ensure_schema(settings.db_path)
    if recover_holds:
        release_stale_web_holds(settings.db_path)
    telegram = TelegramGateway(settings.bot_token)
    new_uow = lambda: SqliteUnitOfWork(connect(settings.db_path), telegram, settings.runtime_dir)  # noqa: E731
    uow = ThreadScoped(new_uow)
    from .infrastructure.notifications import install as install_notifications
    from .infrastructure.outbox import OutboxWorker
    worker = OutboxWorker(new_uow)                 # ishonchli yetkazish (serve() da ishga tushadi)
    install_notifications(settings.bot_token, worker)   # bot bilan bir xil bildirishnomalar
    from .infrastructure.pricing import install as install_pricing
    install_pricing()                              # 100 ta bepul hujjat — bot bilan bir xil (BillingStore dan OLDIN)
    from .infrastructure.privacy_policy import install as install_policy
    install_policy(settings.legal_dir)             # yangilangan siyosat (faqat egasi faollashtirsa) — bot bilan bir xil
    delivery = TelegramDelivery(new_uow, worker)
    source = YurxizmatCatalog(TemplateRegistry.metadata)

    def custom_records() -> list[dict]:
        return uow.get().platform.customs.list()

    def custom_record(doc_id: str) -> dict | None:
        return uow.get().platform.customs.get(doc_id)

    # Maxsus shablon tavsifi uchun bazasiz Special nusxasi (ruxsat har so‘rovda alohida tekshiriladi).
    def special_service():
        from accounts import AccountStore
        from special import Special
        if not hasattr(special_service, "value"):
            memory = sqlite3.connect(":memory:", check_same_thread=False)
            special_service.value = Special(SimpleNamespace(companies=SimpleNamespace(db=memory),
                                                            accounts=AccountStore(memory)))
        return special_service.value

    source.attach_custom(custom_records)
    templates = TemplateRegistry(lambda doc_id: getattr(source.document(doc_id), "title", None),
                                 custom_lookup=custom_record, special_service=special_service)
    parser = LegacyRequisiteParser()
    auth_repo = ThreadScoped(lambda: SqliteAuthRepository(uow.get().connection))
    bot_username = bot_username_provider(settings)
    local_user = User(id=settings.user_id, name=settings.user_name, is_owner=True)
    catalog = CatalogService(source)

    def probe() -> dict:
        """Sog‘liq: baza (majburiy), bot polling yangiligi va oxirgi zaxira yoshi (ma'lumot uchun)."""
        import json
        import time
        from datetime import datetime
        checks: dict = {}
        try:
            uow.get().connection.execute("SELECT 1").fetchone()
            checks["db"] = "ok"
        except Exception:
            checks["db"] = "error"
        from .infrastructure.outbox import stats as outbox_stats
        box = outbox_stats(uow.get().connection)
        checks["outbox"] = {k: box.get(k, 0) for k in ("pending", "failed", "dead", "unknown")}
        try:
            status = json.loads((settings.runtime_dir / "runtime.json").read_text(encoding="utf-8"))
            age = time.time() - datetime.fromisoformat(status["last_poll_at"]).timestamp()
            checks["bot"] = "ok" if status.get("state") == "polling" and age < 90 else "stale"
        except (OSError, ValueError, KeyError):
            checks["bot"] = "unknown"
        try:
            backup = json.loads((settings.runtime_dir / "backup-status.json").read_text(encoding="utf-8"))
            checks["backup_age_hours"] = round((time.time() - datetime.fromisoformat(backup["created_at"]).timestamp()) / 3600, 1)
        except (OSError, ValueError, KeyError):
            checks["backup_age_hours"] = None
        return checks

    # Mahalliy (bitta foydalanuvchi) rejimda Telegram rozilik oynasi yo‘q.
    telegram_auth = settings.auth_mode == "telegram"
    return Container(
        settings=settings,
        catalog=catalog,
        studio=StudioService(templates, uow.get, parser, delivery, enforce_consent=telegram_auth),
        account=AccountService(uow.get, parser, settings.legal_dir, settings.topup_allowed, bot_username, delivery,
                               enforce_consent=telegram_auth),
        probe=probe,
        worker=worker,
        admin=AdminService(uow.get, catalog, settings.app_dir / "Admin_shablon_namunasi.docx", bot_username,
                           lambda: source.sync(force=True)),
        auth=AuthService(auth_repo.get, settings.auth_mode, bot_username, local_user,
                         lambda owner: adopt_legacy_owner_data(uow.get().connection, settings.user_id, owner),
                         on_login=lambda user_id: uow.get().platform.billing.ensure(user_id)),
    )


def serve(settings: Settings | None = None) -> None:
    from .interfaces.http.server import create_server
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    container = build_container(settings)
    s = container.settings
    from .interfaces.http.proxy import ProxyPolicy
    from .interfaces.http.seo import SeoRenderer
    pages = SeoRenderer(container.catalog, s.public_url, bot_username_provider(s))
    server = create_server(container.router(), s.static_dir, s.host, s.port, container.auth.resolve, pages,
                           ProxyPolicy.from_settings(s), container.admin.can_upload)
    if container.worker is not None:
        container.worker.start()
    if s.demo_topup and not s.topup_allowed:
        logging.getLogger("ihujjat").warning("WEB_DEMO_TOPUP=1 e'tiborsiz qoldirildi: PUBLIC_URL (production) berilgan.")
    shown = "localhost" if s.host in {"127.0.0.1", "0.0.0.0"} else s.host
    logging.getLogger("ihujjat").info("iHujjat veb-server ishga tushdi: http://%s:%s (kirish: %s)", shown, s.port, s.auth_mode)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
