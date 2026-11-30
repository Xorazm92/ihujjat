"""Yangilangan Maxfiylik siyosati va Foydalanish shartlarini (sayt + bot) faollashtirish — audit C4, H3.

Bot paketidagi `privacy.Privacy` o‘zgartirilmaydi; versiya, matn va rozilik oynasi shu yerda almashtiriladi.
Bot va veb jarayonlari BIR XIL fayllardan o‘qiydi, shuning uchun versiya va xesh (digest) ikkalasida bir xil.

Faollashtirish (faqat egasi qaroridan keyin):
  1. `outputs/ihujjat-legal/<versiya>/` dagi matnlardagi barcha `[TASDIQLANSIN: …]` belgilarini haqiqiy
     ma’lumot bilan almashtiring (yuridik tekshiruvdan keyin).
  2. `runtime/privacy-config.json` ga `"policy_version": "<versiya>"` qo‘shing.
  3. Veb VA botni qayta ishga tushiring (ikkalasi yangi kodda bo‘lishi shart).
Natija: har bir foydalanuvchidan (egasi ham) davom etishdan oldin botda qayta rozilik so‘raladi.
Tarix saqlanadi: `privacy_documents` — har bir versiya matni (xesh bo‘yicha), `privacy_events` — har bir
rozilik/qaytarish hodisasi; eski yozuvlar o‘chirilmaydi va o‘zgartirilmaydi.

Xavfsizlik: belgilangan versiya topilmasa yoki matnda tasdiqlanmagan belgi qolgan bo‘lsa — yangi versiya
FAOLLASHMAYDI, amaldagi (bot) versiyasi ishlashda davom etadi va `python -m ihujjat check` buni ko‘rsatadi.
"""
from __future__ import annotations

import hashlib
import logging
import re
from functools import lru_cache
from pathlib import Path

log = logging.getLogger("ihujjat.privacy")

MARKER = "[TASDIQLANSIN"
FILES = {"privacy": "Maxfiylik-siyosati.md", "terms": "Foydalanish-shartlari.md", "prompt": "rozilik-oynasi.txt"}
VERSION_RE = re.compile(r"^\d{4}-\d{2}-\d{2}\.\d+$")
LATEST_DRAFT = "2026-11-26.3"
# Amaldagi (bot ichidagi) matnga kiritilgan tuzatish: bepul hujjatlar soni o‘zgardi (pricing.FREE_DOCUMENTS).
# Yangi versiya — xesh o‘zgaradi, foydalanuvchilar botda qayta rozilik beradi; eski matn privacy_documents da qoladi.
LEGACY_VERSION = "2026-10-16.2"
AMENDED_VERSION = "2026-11-30.1"
_state: dict = {"legal_dir": None, "warned": set()}


class PolicyError(ValueError):
    pass


def unresolved(text: str) -> list[str]:
    """Tasdiqlanmagan joylar (qisqa ko‘rinishda)."""
    return [m.group(0)[:90] for m in re.finditer(r"\[TASDIQLANSIN[^\]]*\]", text)]


@lru_cache(maxsize=16)
def _read(folder: str, stamps: tuple, version: str, operator: str, contact: str, retention: str) -> dict:
    texts = {}
    for kind, name in FILES.items():
        text = (Path(folder) / name).read_text(encoding="utf-8").strip()
        for key, value in (("version", version), ("operator", operator), ("contact", contact),
                           ("retention_days", retention)):
            text = text.replace("{{" + key + "}}", value)
        texts[kind] = text
    return texts


def load(legal_dir: Path, config: dict | None) -> dict | None:
    """Faol siyosat matnlari yoki None (yangi versiya belgilanmagan). Yaroqsiz bo‘lsa — PolicyError."""
    config = config or {}
    version = str(config.get("policy_version") or "").strip()
    if not version or not config.get("enabled"):
        return None
    if not VERSION_RE.match(version):
        raise PolicyError(f"policy_version noto‘g‘ri: {version!r}")
    folder = Path(legal_dir) / version
    paths = [folder / name for name in FILES.values()]
    missing = [p.name for p in paths if not p.is_file()]
    if missing:
        raise PolicyError(f"{folder} da fayllar yo‘q: {', '.join(missing)}")
    if not config.get("operator_name") or not config.get("contact"):
        raise PolicyError("privacy-config.json da operator_name yoki contact yo‘q")
    texts = _read(str(folder), tuple(p.stat().st_mtime_ns for p in paths), version, str(config["operator_name"]),
                  str(config["contact"]), str(config.get("retention_days", 90)))
    pending = [item for text in texts.values() for item in unresolved(text)]
    if pending:
        raise PolicyError(f"{len(pending)} ta tasdiqlanmagan joy qolgan (birinchisi: {pending[0]})")
    if "{{" in "".join(texts.values()):
        raise PolicyError("matnda to‘ldirilmagan {{…}} qolgan")
    return {"version": version, **texts}


def digest(policy: dict) -> str:
    return hashlib.sha256((policy["privacy"] + "\n" + policy["terms"]).encode()).hexdigest()


def install(legal_dir: Path) -> None:
    """Jarayon uchun bir marta (veb: bootstrap, bot: run_local.py) — Privacy klassi yaratilishidan OLDIN."""
    _state["legal_dir"] = Path(legal_dir)
    import privacy as module

    cls = module.Privacy
    if getattr(cls.__init__, "_ihujjat_policy", False):
        return
    original_init, original_document, original_prompt = cls.__init__, cls.document, cls.prompt

    def __init__(self, bot, config=None):
        original_init(self, bot, config)          # jadvallar, amaldagi versiya va uning matni (o‘zgarishsiz)
        self._policy = None
        if not self.enabled():
            return
        try:
            policy = load(_state["legal_dir"], self.config)
        except (PolicyError, OSError) as error:
            key = str(error)
            if key not in _state["warned"]:
                _state["warned"].add(key)
                log.warning("Yangi maxfiylik siyosati faollashmadi, amaldagi versiya qoldi: %s", error)
            policy = None
        if policy is None:
            policy = _amended_legacy(self, original_document)
            if policy is None:
                return
        self._policy = policy
        self.version = policy["version"]
        self.digest = digest(policy)
        with self.db:                              # tarix: har bir versiya matni saqlanadi (eski yozuvlar tegilmaydi)
            self.db.execute("INSERT OR IGNORE INTO privacy_documents VALUES (?,?,?,?)",
                            (self.digest, self.version, policy["privacy"], policy["terms"]))

    def document(self, kind):
        policy = getattr(self, "_policy", None)
        if policy:
            return policy["terms" if kind == "terms" else "privacy"]
        return original_document(self, kind)

    def prompt(self, user):
        policy = getattr(self, "_policy", None)
        if not policy or not policy.get("prompt"):
            return original_prompt(self, user)
        import secrets
        import time
        nonce = secrets.token_hex(6)
        self.sessions[user] = {"nonce": nonce, "expires": time.time() + 1800}
        self.send(user, policy["prompt"], [
            [{"text": "🔒 Maxfiylik siyosati", "callback_data": "privacy:notice"}],
            [{"text": "📃 Foydalanish shartlari", "callback_data": "privacy:terms"}],
            [{"text": "✅ O‘qidim va roziman", "callback_data": "privacy:accept:" + nonce}],
            [{"text": "Hozircha rozilik bermayman", "callback_data": "privacy:decline"}]])

    __init__._ihujjat_policy = True
    cls.__init__, cls.document, cls.prompt = __init__, document, prompt


def _amended_legacy(privacy, original_document) -> dict | None:
    """Bot ichidagi amaldagi matn + narx tuzatishi. Bot kodi kutilmagan tarzda o‘zgargan bo‘lsa — None (tegilmaydi)."""
    from .pricing import FREE_DOCUMENTS
    if getattr(privacy, "version", None) != LEGACY_VERSION:
        return None
    texts = {}
    for kind in ("privacy", "terms"):
        text = original_document(privacy, kind)
        if f"Versiya: {LEGACY_VERSION}" not in text:
            return None
        texts[kind] = text.replace(f"Versiya: {LEGACY_VERSION}", f"Versiya: {AMENDED_VERSION}")
    old = "Birinchi 5 ta muvaffaqiyatli yuborilgan hujjat bepul."
    if old not in texts["terms"]:
        return None
    texts["terms"] = texts["terms"].replace(old, f"Birinchi {FREE_DOCUMENTS} ta muvaffaqiyatli yuborilgan hujjat bepul.")
    return {"version": AMENDED_VERSION, "privacy": texts["privacy"], "terms": texts["terms"], "prompt": ""}


def status(legal_dir: Path, config: dict | None) -> tuple[str, str]:
    """`check` uchun: (holat, izoh). holat: active | pending | invalid | disabled."""
    config = config or {}
    if not config.get("enabled"):
        return "disabled", "rozilik moduli o‘chiq"
    try:
        policy = load(legal_dir, config)
    except (PolicyError, OSError) as error:
        return "invalid", str(error)
    if policy is None:
        draft = Path(legal_dir) / LATEST_DRAFT
        left = sum(len(unresolved((draft / n).read_text(encoding="utf-8"))) for n in FILES.values()
                   if (draft / n).is_file())
        return "pending", f"yangilangan siyosat {LATEST_DRAFT} faollashtirilmagan ({left} ta joy tasdiqlanishi kerak)"
    return "active", f"siyosat {policy['version']} faol"
