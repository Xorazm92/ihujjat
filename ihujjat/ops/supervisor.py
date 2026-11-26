"""Jarayonlar supervizori: veb-server va Telegram botni boshqarish (Windows/Linux/macOS).

Eski boshqaruv.py dagi muammolar tuzatildi:
* Windows'da `os.kill(pid, 0)` jarayonni o‘ldiradi — endi WinAPI orqali tekshiriladi;
* PYTHONPATH ajratuvchisi `os.pathsep` (Windows ';', Linux ':');
* FinCo uchun alohida vite jarayoni kerak emas — SPA veb-server orqali beriladi;
* PID qayta ishlatilganini aniqlash uchun HTTP health tekshiruvi.
"""
from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from ..config import Settings


# ----------------------------------------------------------------- platforma
def pid_alive(pid: int | None) -> bool:
    if not pid or pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        try:
            code = wintypes.DWORD()
            return bool(kernel32.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def terminate(pid: int, timeout: float = 5.0) -> None:
    if not pid_alive(pid):
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        return
    try:
        os.killpg(pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        os.kill(pid, signal.SIGTERM)
    deadline = time.time() + timeout
    while time.time() < deadline and pid_alive(pid):
        time.sleep(0.2)
    if pid_alive(pid):
        try:
            os.killpg(pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass


def http_ok(url: str, timeout: float = 2.0) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return response.status == 200
    except Exception:
        return False


def detached_kwargs() -> dict:
    if os.name == "nt":
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | getattr(subprocess, "CREATE_NO_WINDOW", 0)
        return {"creationflags": flags}
    return {"start_new_session": True}


# ----------------------------------------------------------------- xizmatlar
@dataclass
class Service:
    name: str
    title: str
    command: Callable[[Settings], list[str]]
    env: Callable[[Settings], dict[str, str]] = lambda s: {}
    health: Callable[[Settings], str | None] = lambda s: None
    enabled: Callable[[Settings], tuple[bool, str]] = lambda s: (True, "")
    url: Callable[[Settings], str | None] = lambda s: None


def _web_url(s: Settings) -> str:
    return f"http://127.0.0.1:{s.port}"


SERVICES = [
    Service(
        name="web", title="iHujjat veb-platforma",
        command=lambda s: [sys.executable, "-m", "ihujjat", "serve"],
        health=lambda s: _web_url(s) + "/api/health",
        url=lambda s: f"http://localhost:{s.port}",
    ),
    Service(
        name="bot", title="Telegram bot",
        # Ildizdagi run_local.py: saytga kirish ilgagi va maxsus bo‘lim yo‘llari bilan.
        command=lambda s: [sys.executable, str(s.base_dir / "run_local.py")],
        env=lambda s: {"TELEGRAM_BOT_TOKEN": s.bot_token, "BOT_RUNTIME_DIR": str(s.runtime_dir)},
        enabled=lambda s: (bool(s.bot_token), ".env faylida TELEGRAM_BOT_TOKEN ko‘rsatilmagan"),
    ),
    Service(
        name="monitor", title="Nazorat va zaxira",
        command=lambda s: [sys.executable, str(s.base_dir / "run_monitor.py")],
        env=lambda s: {"BOT_RUNTIME_DIR": str(s.runtime_dir)},
    ),
]


@dataclass
class ServiceState:
    service: Service
    pid: int | None
    alive: bool
    healthy: bool | None
    note: str = ""

    @property
    def label(self) -> str:
        if self.note:
            return "O‘CHIQ — " + self.note
        if self.alive and self.healthy is not False:
            return "ISHLAYAPTI"
        if self.alive:
            return "jarayon bor, javob yo‘q"
        return "TO‘XTATILGAN"


@dataclass
class Supervisor:
    settings: Settings
    services: list[Service] = field(default_factory=lambda: list(SERVICES))
    out: Callable[[str], None] = print

    @property
    def pid_file(self) -> Path:
        return self.settings.runtime_dir / "ecosystem_pids.json"

    def _pids(self) -> dict[str, int]:
        try:
            data = json.loads(self.pid_file.read_text(encoding="utf-8"))
            return {k: int(v) for k, v in data.items() if isinstance(v, int)}
        except (OSError, ValueError):
            return {}

    def _save(self, pids: dict[str, int]) -> None:
        self.pid_file.parent.mkdir(parents=True, exist_ok=True)
        self.pid_file.write_text(json.dumps(pids, indent=2), encoding="utf-8")

    def state(self, service: Service) -> ServiceState:
        pid = self._pids().get(service.name)
        enabled, why = service.enabled(self.settings)
        alive = pid_alive(pid)
        url = service.health(self.settings)
        healthy = http_ok(url) if url else None
        if healthy and not alive:  # boshqa usulda ishga tushirilgan bo‘lishi mumkin
            alive = True
        return ServiceState(service, pid, alive, healthy, "" if enabled or alive else why)

    def status(self) -> list[ServiceState]:
        states = [self.state(s) for s in self.services]
        self.out("=" * 60)
        self.out("  iHujjat — xizmatlar holati")
        self.out("=" * 60)
        for st in states:
            self.out(f"  • {st.service.title:<24} {st.label}" + (f"  (PID {st.pid})" if st.alive and st.pid else ""))
            link = st.service.url(self.settings)
            if link:
                self.out(f"    {link}")
        self.out("=" * 60)
        return states

    def start(self, only: set[str] | None = None) -> None:
        pids = self._pids()
        logs = self.settings.runtime_dir
        logs.mkdir(parents=True, exist_ok=True)
        for service in self.services:
            if only and service.name not in only:
                continue
            st = self.state(service)
            if st.alive:
                self.out(f"  ℹ {service.title} allaqachon ishlayapti.")
                continue
            enabled, why = service.enabled(self.settings)
            if not enabled:
                self.out(f"  – {service.title}: {why}.")
                continue
            env = {**os.environ, **service.env(self.settings), "PYTHONIOENCODING": "utf-8"}
            env["PYTHONPATH"] = os.pathsep.join([str(self.settings.base_dir), str(self.settings.vendor_dir),
                                                 str(self.settings.app_dir)])
            log = open(logs / f"{service.name}.log", "ab")
            proc = subprocess.Popen(service.command(self.settings), stdout=log, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL, cwd=str(self.settings.base_dir), env=env,
                                    **detached_kwargs())
            log.close()
            pids[service.name] = proc.pid
            self._save(pids)
            url = service.health(self.settings)
            ok = self._wait(url, proc) if url else proc.poll() is None
            mark = "✓" if ok else "!"
            hint = "" if ok else f" — jurnal: {logs / (service.name + '.log')}"
            self.out(f"  {mark} {service.title}{' ishga tushdi' if ok else ' javob bermayapti'}{hint}")
            link = service.url(self.settings)
            if ok and link:
                self.out(f"    {link}")

    @staticmethod
    def _wait(url: str, proc: subprocess.Popen, seconds: float = 15) -> bool:
        deadline = time.time() + seconds
        while time.time() < deadline:
            if proc.poll() is not None:
                return False
            if http_ok(url, 1):
                return True
            time.sleep(0.3)
        return False

    def stop(self, only: set[str] | None = None) -> None:
        pids = self._pids()
        for service in self.services:
            if only and service.name not in only:
                continue
            pid = pids.pop(service.name, None)
            if pid and pid_alive(pid):
                terminate(pid)
                self.out(f"  ✓ {service.title} to‘xtatildi (PID {pid}).")
            else:
                self.out(f"  – {service.title} ishlamayotgan edi.")
        self._save(pids)


# ----------------------------------------------------------------- frontend
def build_frontend(settings: Settings, out: Callable[[str], None] = print) -> bool:
    folder = settings.base_dir / "frontend"
    npm = shutil.which("npm")
    if not npm:
        out("  ! Node.js (npm) topilmadi. https://nodejs.org dan o‘rnating.")
        return False
    if not (folder / "node_modules").is_dir():
        out("  • Paketlar o‘rnatilmoqda (npm install)...")
        if subprocess.run([npm, "install"], cwd=folder).returncode:
            return False
    out("  • Interfeys yig‘ilmoqda (npm run build)...")
    return subprocess.run([npm, "run", "build"], cwd=folder).returncode == 0


# ----------------------------------------------------------------- systemd (Linux prod)
UNIT_DIR = Path.home() / ".config" / "systemd" / "user"
UNITS = {
    "ihujjat-web": ("iHujjat veb-platforma", ["-m", "ihujjat", "serve"]),
    "ihujjat-bot": ("iHujjat Telegram bot", ["run_local.py"]),
    "ihujjat-monitor": ("iHujjat nazorat va zaxira", ["run_monitor.py"]),
}


def _unit_text(settings: Settings, title: str, args: list[str], strict: bool = False) -> str:
    """strict — fayl tizimi faqat o‘qish uchun, yozish faqat runtime papkasiga (veb va monitor; sinovdan o‘tgan).

    Bot uchun yoqilmaydi: bot paketi yozadigan barcha joylar haqiqiy token bilan sinovdan o‘tkazilmagan.
    """
    cmd = " ".join([sys.executable, *args])
    extra = (f"ProtectSystem=strict\nReadWritePaths={settings.runtime_dir.resolve()}\n"
             "ProtectKernelTunables=yes\nProtectControlGroups=yes\n") if strict else ""
    return f"""[Unit]
Description={title}
After=network-online.target
Wants=network-online.target
# Sekin internetda ham cheksiz qayta urinish ([Unit] bo‘limida bo‘lishi shart — [Service] da e'tiborsiz qoladi)
StartLimitIntervalSec=0

[Service]
Type=simple
WorkingDirectory={settings.base_dir}
ExecStart={cmd}
# Xavfsizlik (audit M3, H4): yangi fayllar 0600, imtiyoz oshirish yo‘q, foydalanuvchi rejimida mos cheklovlar
UMask=0077
NoNewPrivileges=yes
PrivateTmp=yes
LockPersonality=yes
RestrictRealtime=yes
RestrictSUIDSGID=yes
SystemCallArchitectures=native
{extra}Environment=PYTHONIOENCODING=utf-8 PYTHONUNBUFFERED=1
Restart=always
RestartSec=10

[Install]
WantedBy=default.target
"""


def systemctl(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["systemctl", "--user", *args], capture_output=True, text=True)


def service_available() -> bool:
    return os.name != "nt" and shutil.which("systemctl") is not None and systemctl("show-environment").returncode == 0


def install_services(settings: Settings, out: Callable[[str], None] = print) -> bool:
    if not service_available():
        out("  ! systemd (foydalanuvchi rejimi) topilmadi. `python boshqaruv.py start` dan foydalaning.")
        return False
    Supervisor(settings, out=lambda _: None).stop()  # qo‘lda ishga tushirilganlarni to‘xtatish
    UNIT_DIR.mkdir(parents=True, exist_ok=True)
    names = [n for n in UNITS if n != "ihujjat-bot" or settings.bot_token]
    for name in names:
        title, args = UNITS[name]
        (UNIT_DIR / f"{name}.service").write_text(_unit_text(settings, title, args, strict=name != "ihujjat-bot"), encoding="utf-8")
    systemctl("daemon-reload")
    for name in names:
        result = systemctl("enable", "--now", f"{name}.service")
        out(f"  {'✓' if result.returncode == 0 else '!'} {name}: {'yoqildi' if result.returncode == 0 else result.stderr.strip()}")
    linger = subprocess.run(["loginctl", "enable-linger", os.environ.get("USER", "")], capture_output=True, text=True)
    out("  ✓ Kompyuter yonganda (tizimga kirmasdan ham) avtomatik ishga tushadi." if linger.returncode == 0
        else "  • Avtomatik ishga tushish tizimga kirgandan keyin bo‘ladi (linger yoqilmadi).")
    return True


def uninstall_services(out: Callable[[str], None] = print) -> None:
    for name in UNITS:
        systemctl("disable", "--now", f"{name}.service")
        (UNIT_DIR / f"{name}.service").unlink(missing_ok=True)
        out(f"  ✓ {name} o‘chirildi")
    systemctl("daemon-reload")


def services_status(out: Callable[[str], None] = print) -> bool:
    if not service_available() or not any((UNIT_DIR / f"{n}.service").exists() for n in UNITS):
        return False
    out("  systemd xizmatlari:")
    for name in UNITS:
        if (UNIT_DIR / f"{name}.service").exists():
            state = systemctl("is-active", f"{name}.service").stdout.strip()
            out(f"    • {name:<12} {state}")
    return True
