"""Maxfiy fayllar ruxsatlari (audit H4): baza, zaxiralar, sozlamalar, .env — faqat egasi o‘qiy oladi.

    python -m ihujjat permissions          tekshiruv (hech narsa o‘zgartirilmaydi)
    python -m ihujjat permissions --fix    guruh/boshqalar huquqlarini olib tashlash (chmod 600/700)

Faqat ortiqcha huquqlar OLIB TASHLANADI (egasi huquqlari, fayl mazmuni, egasi o‘zgarmaydi).
Yangi fayllar uchun jarayonlar `umask 077` bilan ishlaydi (serve, bot, monitor, systemd `UMask=0077`).
"""
from __future__ import annotations

import json
import os
import stat
from dataclasses import dataclass
from pathlib import Path

from ..config import Settings

DB_SUFFIXES = ("", "-wal", "-shm", "-journal")
CONFIGS = ("privacy-config.json", "operations-config.json", "special-config.json", "runtime.json",
           "backup-status.json", "monitor-status.json", "restore-status.json", "events.jsonl", "events.previous.jsonl")


@dataclass(frozen=True)
class Finding:
    path: Path
    mode: int
    expected: int

    @property
    def text(self) -> str:
        return f"{oct(self.mode)[2:]:>4} → {oct(self.expected)[2:]}  {self.path}"


def _numbering(runtime: Path) -> Path | None:
    try:
        raw = Path(json.loads((runtime / "special-config.json").read_text(encoding="utf-8"))["db_path"])
    except (OSError, ValueError, KeyError):
        return None
    return raw if raw.is_absolute() else runtime / raw


def targets(settings: Settings) -> list[tuple[Path, bool]]:
    """(yo‘l, papkami) — maxfiy ma'lumot saqlanadigan joylar. Mavjud bo‘lmaganlari keyin tashlanadi."""
    runtime = settings.runtime_dir
    items: list[tuple[Path, bool]] = [(runtime, True), (settings.base_dir / ".env", False)]
    for base in (settings.db_path, _numbering(runtime)):
        if base is not None:
            items += [(Path(f"{base}{suffix}"), False) for suffix in DB_SUFFIXES]
    items += [(runtime / name, False) for name in CONFIGS]
    for folder in (runtime / "backups", settings.base_dir / ".zaxira"):
        if folder.is_dir():
            items.append((folder, True))
            for path in folder.rglob("*"):
                if not path.is_symlink():
                    items.append((path, path.is_dir()))
    return items


def audit(settings: Settings) -> list[Finding]:
    findings = []
    seen = set()
    for path, is_dir in targets(settings):
        if path in seen or not path.exists() or path.is_symlink():
            continue
        seen.add(path)
        mode = stat.S_IMODE(path.stat().st_mode)
        if mode & 0o077:
            expected = mode & 0o700 | (0o700 if is_dir else 0)
            findings.append(Finding(path, mode, expected if is_dir else mode & 0o700))
    return findings


def fix(findings: list[Finding]) -> int:
    done = 0
    for finding in findings:
        try:
            os.chmod(finding.path, finding.expected)
            done += 1
        except OSError as error:
            print(f"  ! {finding.path}: {type(error).__name__}")
    return done


def run(args: list[str], settings: Settings) -> int:
    findings = audit(settings)
    if not findings:
        print("  ✓ Maxfiy fayllarga faqat egasi kira oladi.")
        return 0
    print(f"  {'Tuzatiladi' if '--fix' in args else 'Ortiqcha huquqlar'} ({len(findings)}):")
    for finding in findings[:60]:
        print(f"    {finding.text}")
    if len(findings) > 60:
        print(f"    … yana {len(findings) - 60} ta")
    if "--fix" not in args:
        print("  • O‘zgartirish uchun: python -m ihujjat permissions --fix   (faqat guruh/boshqalar huquqi olinadi)")
        return 1
    print(f"  ✓ Tuzatildi: {fix(findings)} ta")
    return 0 if not audit(settings) else 1
