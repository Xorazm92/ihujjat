"""Zaxiradan to‘liq tiklash — toza (bo‘sh) mashinada ham ishlaydi, raqamlar hech qachon takrorlanmaydi.

Audit topilmalari (C3):
  (a) yangi mashinada `restore` xavfsizlik-zaxira bosqichida yiqilardi (maxsus raqamlash bazasi yo‘q edi);
  (b) maxsus shartnomalar raqamlash bazasi umuman tiklanmasdi; yangi bazada hisoblagichlar 200 dan boshlanadi →
      allaqachon berilgan shartnoma raqamlari (masalan, №201) QAYTA berilardi.

Qoidalar:
* Asosiy baza SQLite backup API bilan tiklanadi (WAL fayllari bilan xavfsiz), `integrity_check` tekshiriladi.
* Etishmayotgan sozlamalar (`special-config.json`, `privacy-config.json`, `operations-config.json`) va maxsus dvigatel
  fayllari zaxiradan tiklanadi; MAVJUDLARI hech qachon ustidan yozilmaydi.
* **Raqamlar uchun "yuqori suv belgisi"** (high-water mark):
  - HJ hujjat raqami (`generated_documents` AUTOINCREMENT): max(zaxiradagi, almashtirilayotgan bazadagi). Avvalgi baza
    bo‘lmasa (toza mashina) — zaxiradan keyin berilgan raqamlar noma'lum, shuning uchun `+gap` (standart 100).
  - Maxsus shartnoma hisoblagichlari: har (firma, tur, yil) uchun max(zaxira, mavjud). Raqamlash bazasi bo‘lmasa — `+gap`.
  Natija: raqamlar oralig‘ida bo‘shliq bo‘lishi mumkin, TAKRORLANISH esa mumkin emas.
* Almashtirishdan oldin mavjud bazalar `backups/pre-restore-<vaqt>/` ga ko‘chiriladi (raqamlash bazasiga bog‘liq emas).
* Natija `restore-status.json` ga yoziladi. Yangi fayllar faqat egasiga o‘qiladigan (0600/0700).
"""
from __future__ import annotations

import json
import os
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_GAP = 100
CONFIGS = ("special-config.json", "privacy-config.json", "operations-config.json")
COUNTERS_DDL = ("CREATE TABLE IF NOT EXISTS counters (company TEXT NOT NULL, kind TEXT NOT NULL, year INTEGER NOT NULL, "
                "last_number INTEGER NOT NULL, PRIMARY KEY(company, kind, year))")


class RestoreError(RuntimeError):
    pass


def _tables(path: Path) -> set[str]:
    if not path.is_file() or path.stat().st_size == 0:
        return set()
    with closing(sqlite3.connect(f"file:{path}?mode=ro", uri=True)) as db:
        return {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _hj_seq(path: Path) -> int:
    """HJ raqamlarining eng yuqori qiymati: sqlite_sequence va haqiqiy max(seq) dan kattasi."""
    if "generated_documents" not in _tables(path):
        return 0
    with closing(sqlite3.connect(f"file:{path}?mode=ro", uri=True)) as db:
        seq = db.execute("SELECT seq FROM sqlite_sequence WHERE name='generated_documents'").fetchone()
        top = db.execute("SELECT COALESCE(MAX(seq),0) FROM generated_documents").fetchone()[0]
    return max(seq[0] if seq else 0, top)


def _counters(path: Path) -> dict[tuple[str, str, int], int]:
    if "counters" not in _tables(path):
        return {}
    with closing(sqlite3.connect(f"file:{path}?mode=ro", uri=True)) as db:
        return {(c, k, y): n for c, k, y, n in db.execute("SELECT company, kind, year, last_number FROM counters")}


def _private(path: Path, directory: bool = False) -> None:
    try:
        os.chmod(path, 0o700 if directory else 0o600)
    except OSError:
        pass


def _snapshot(source: Path, target: Path) -> None:
    with closing(sqlite3.connect(f"file:{source}?mode=ro", uri=True)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)
    _private(target)


def restore(runtime: Path, archive_path: Path, gap: int = DEFAULT_GAP, now: datetime | None = None) -> dict:
    """Tiklashni bajaradi va hisobot (dict) qaytaradi. Xizmatlar to‘xtatilgan bo‘lishi shart (chaqiruvchi tekshiradi)."""
    from operations import verify_backup        # bot paketidagi SHA-256 manifest tekshiruvi

    if gap < 0:
        raise RestoreError("gap manfiy bo‘lishi mumkin emas")
    manifest = verify_backup(archive_path)
    now = now or datetime.now(timezone.utc)
    runtime = Path(runtime)
    fresh_runtime = not runtime.exists()
    runtime.mkdir(parents=True, exist_ok=True)
    if fresh_runtime:
        _private(runtime, directory=True)
    report: dict = {"archive": archive_path.name, "backup_created_at": manifest.get("created_at"),
                    "restored_at": now.isoformat(), "gap": gap, "configs_restored": [], "engine_files_restored": 0}

    with zipfile.ZipFile(archive_path) as zf:
        names = set(zf.namelist())
        # 1) Etishmayotgan sozlamalar va dvigatel (mavjudlari tegilmaydi)
        for name in CONFIGS:
            member = f"runtime/{name}"
            if member in names and not (runtime / name).exists():
                (runtime / name).write_bytes(zf.read(member))
                _private(runtime / name)
                report["configs_restored"].append(name)
        for member in names:
            if member.startswith("runtime/special-engine/"):
                target = runtime / member[len("runtime/"):]
                if not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(zf.read(member))
                    report["engine_files_restored"] += 1

        main = runtime / "companies.sqlite3"
        numbering = None
        config_path = runtime / "special-config.json"
        if config_path.exists():
            raw = Path(json.loads(config_path.read_text(encoding="utf-8"))["db_path"])
            numbering = raw if raw.is_absolute() else runtime / raw

        # 2) Avvalgi holat (yuqori suv belgilari) va xavfsizlik nusxasi
        main_has_data = bool(_tables(main))                      # har qanday mavjud baza — xavfsizlik nusxasi
        main_existed = "generated_documents" in _tables(main)    # HJ yuqori suv belgisi manbai
        prior_hj = _hj_seq(main) if main_existed else 0
        numbering_existed = numbering is not None and "counters" in _tables(numbering)
        prior_counters = _counters(numbering) if numbering_existed else {}
        if main_has_data or numbering_existed:
            safety = runtime / "backups" / f"pre-restore-{now.strftime('%Y%m%dT%H%M%S%fZ')}"
            safety.mkdir(parents=True, exist_ok=True)
            _private(safety, directory=True)
            if main_has_data:
                _snapshot(main, safety / "companies.sqlite3")
            if numbering_existed:
                _snapshot(numbering, safety / numbering.name)
            report["safety_copy"] = str(safety)

        # 3) Asosiy baza
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "companies.sqlite3"
            source.write_bytes(zf.read("runtime/companies.sqlite3"))
            with closing(sqlite3.connect(source)) as src:
                if src.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise RestoreError("Zaxiradagi baza butun emas.")
                with closing(sqlite3.connect(main)) as dst:
                    src.backup(dst)
            _private(main)
            backup_hj = _hj_seq(main)
            target_hj = max(backup_hj, prior_hj) if main_existed else backup_hj + gap
            if target_hj > backup_hj and "generated_documents" in _tables(main):
                with closing(sqlite3.connect(main)) as db, db:
                    if db.execute("SELECT 1 FROM sqlite_sequence WHERE name='generated_documents'").fetchone():
                        db.execute("UPDATE sqlite_sequence SET seq=? WHERE name='generated_documents'", (target_hj,))
                    else:
                        db.execute("INSERT INTO sqlite_sequence(name, seq) VALUES ('generated_documents', ?)", (target_hj,))
            report["hj"] = {"backup": backup_hj, "replaced_db": prior_hj if main_existed else None, "next_after": target_hj}

            # 4) Maxsus shartnoma raqamlari
            member = "runtime/special-numbering.sqlite3"
            if numbering is not None and member in names:
                backup_numbering = Path(tmp) / "numbering.sqlite3"
                backup_numbering.write_bytes(zf.read(member))
                backup_counters = _counters(backup_numbering)
                numbering.parent.mkdir(parents=True, exist_ok=True)
                merged = {}
                with closing(sqlite3.connect(numbering)) as db, db:
                    db.execute(COUNTERS_DDL)
                    for key, value in backup_counters.items():
                        target = max(value, prior_counters.get(key, 0)) if numbering_existed else value + gap
                        db.execute("INSERT INTO counters VALUES (?,?,?,?) ON CONFLICT(company, kind, year) "
                                   "DO UPDATE SET last_number=MAX(last_number, excluded.last_number)", (*key, target))
                        merged["/".join(map(str, key))] = {"backup": value, "next_after": max(target, prior_counters.get(key, 0))}
                _private(numbering)
                report["special_counters"] = merged
                report["numbering_existed"] = numbering_existed

    status = runtime / "restore-status.json"
    status.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    _private(status)
    return report
