"""Sozlamalar: .env + muhit o‘zgaruvchilari → o‘zgarmas Settings obyekti."""
from __future__ import annotations

import os
from dataclasses import dataclass, replace
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def read_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("'\"")
    return values


@dataclass(frozen=True)
class Settings:
    base_dir: Path
    app_dir: Path          # bot va shablon dvigateli (legacy domen kutubxonasi)
    vendor_dir: Path       # python-docx, lxml
    runtime_dir: Path      # SQLite, loglar, PID fayl
    static_dir: Path       # frontend/dist
    legal_dir: Path
    host: str = "127.0.0.1"
    port: int = 8888
    user_id: int = 998901234567   # mahalliy veb-foydalanuvchi (bitta egasi)
    user_name: str = "Tadbirkor"
    demo_topup: bool = False       # test to‘ldirish (faqat egasi; PUBLIC_URL bo‘lsa hech qachon — `topup_allowed`)
    bot_token: str = ""
    auth_mode: str = "local"       # "telegram" — har kim o‘z hisobi; "local" — bitta egasi (dev/test)
    bot_username: str = ""
    public_url: str = ""           # ommaviy manzil (HTTPS) — cookie Secure va havolalar uchun
    trusted_proxies: str = "127.0.0.1/32,::1/128"   # forwarding sarlavhalariga ishoniladigan proksilar (CIDR)
    client_ip_header: str = "x-forwarded-for"        # x-forwarded-for | x-real-ip | cf-connecting-ip

    @property
    def topup_allowed(self) -> bool:
        """Test to‘ldirish faqat ommaviy bo‘lmagan muhitda: PUBLIC_URL berilgan bo‘lsa (production) — o‘chiq,
        `.env` da tasodifan WEB_DEMO_TOPUP=1 qolgan bo‘lsa ham."""
        return self.demo_topup and not self.public_url

    @property
    def db_path(self) -> Path:
        return self.runtime_dir / "companies.sqlite3"

    def with_overrides(self, **values) -> "Settings":
        return replace(self, **values)


def load_settings(base_dir: Path = BASE_DIR, environ: dict[str, str] | None = None) -> Settings:
    file_values = read_env_file(base_dir / ".env")
    env = {**file_values, **(environ if environ is not None else os.environ)}

    def get(key: str, default: str = "") -> str:
        return (env.get(key) or default).strip()

    runtime = Path(get("BOT_RUNTIME_DIR", "server-package/runtime"))
    if not runtime.is_absolute():
        runtime = base_dir / runtime
    return Settings(
        base_dir=base_dir,
        app_dir=base_dir / "server-package" / "app",
        vendor_dir=base_dir / "server-package" / "vendor",
        runtime_dir=runtime,
        static_dir=base_dir / "frontend" / "dist",
        legal_dir=base_dir / "outputs" / "ihujjat-legal",
        host=get("WEB_HOST", "127.0.0.1"),
        port=int(get("WEB_PORT", get("PORT", "8888"))),
        user_id=int(get("WEB_USER_ID", "998901234567")),
        user_name=get("WEB_USER_NAME", "Tadbirkor"),
        demo_topup=get("WEB_DEMO_TOPUP", "0").lower() in {"1", "true", "yes"},
        bot_token=get("TELEGRAM_BOT_TOKEN"),
        auth_mode=get("WEB_AUTH", "telegram" if get("TELEGRAM_BOT_TOKEN") else "local"),
        bot_username=get("BOT_USERNAME").lstrip("@"),
        public_url=get("PUBLIC_URL").rstrip("/"),
        trusted_proxies=get("WEB_TRUSTED_PROXIES", "127.0.0.1/32,::1/128"),
        client_ip_header=get("WEB_CLIENT_IP_HEADER", "x-forwarded-for").lower(),
    )
