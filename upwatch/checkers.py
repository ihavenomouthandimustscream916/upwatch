"""Перевірки доступності вузла: TCP, HTTP, ICMP (US-002, FR-002, FR-017)."""
from __future__ import annotations

import functools
import platform
import shutil
import socket
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from .models import CheckType

DEFAULT_TIMEOUT_SEC = 10  # FR-002: тайм-аут однієї перевірки – 10 с
HTTP_SERVER_ERROR = 500  # коди від 500 – помилка сервера
PING_EXTRA_SEC = 2  # запас часу на запуск процесу ping понад тайм-аут
ICMP_PROBE_HOST = "127.0.0.1"
ICMP_PROBE_TIMEOUT_SEC = 5


@dataclass
class CheckOutcome:
    """Результат перевірки до збереження в базу."""

    success: bool
    response_time_ms: Optional[float] = None
    error: Optional[str] = None


class Checker(ABC):
    def __init__(self, timeout_sec: float = DEFAULT_TIMEOUT_SEC):
        self.timeout_sec = timeout_sec

    @abstractmethod
    def check(self, address: str, port: Optional[int] = None) -> CheckOutcome:
        ...


def _elapsed_ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 1)


class TcpChecker(Checker):
    """Успіх – вдалося встановити TCP-з'єднання з address:port."""

    def check(self, address, port=None):
        if port is None:
            return CheckOutcome(False, error="для TCP-перевірки потрібен порт")
        start = time.perf_counter()
        try:
            with socket.create_connection((address, port), timeout=self.timeout_sec):
                return CheckOutcome(True, _elapsed_ms(start))
        except socket.timeout:
            return CheckOutcome(False, error=f"тайм-аут {self.timeout_sec} с")
        except OSError as exc:
            return CheckOutcome(False, error=str(exc))


def _build_url(address: str, port: Optional[int]) -> str:
    """Додає схему http:// за потреби і замінює порт, не ламаючи шлях, IPv6 та наявний порт."""
    url = address if "://" in address else f"http://{address}"
    if port is None:
        return url
    parts = urllib.parse.urlsplit(url)
    host = parts.hostname or ""
    if ":" in host:  # IPv6
        host = f"[{host}]"
    return urllib.parse.urlunsplit(parts._replace(netloc=f"{host}:{port}"))


class HttpChecker(Checker):
    """Успіх – сервер відповів кодом < HTTP_SERVER_ERROR. Код 5xx або тайм-аут – невдача."""

    def check(self, address, port=None):
        url = _build_url(address, port)
        start = time.perf_counter()
        try:
            with urllib.request.urlopen(url, timeout=self.timeout_sec) as resp:
                code = resp.status
        except urllib.error.HTTPError as exc:
            code = exc.code
        except (urllib.error.URLError, socket.timeout, OSError) as exc:
            return CheckOutcome(False, error=str(getattr(exc, "reason", exc)))
        elapsed = _elapsed_ms(start)
        if code >= HTTP_SERVER_ERROR:
            return CheckOutcome(False, elapsed, f"HTTP {code}")
        return CheckOutcome(True, elapsed)


class IcmpPermissionError(RuntimeError):
    """В ОС немає прав або утиліти для ICMP-запитів (FR-017)."""


@functools.lru_cache(maxsize=1)
def icmp_available() -> bool:
    """Чи можна виконувати ICMP-перевірки на цьому сервері.
    Права ОС під час роботи не змінюються, тому результат кешується."""
    if shutil.which("ping") is None:
        return False
    try:
        result = subprocess.run(_ping_command(ICMP_PROBE_HOST, 1), capture_output=True,
                                timeout=ICMP_PROBE_TIMEOUT_SEC)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def _ping_command(address: str, timeout_sec: float) -> list:
    if platform.system() == "Windows":
        return ["ping", "-n", "1", "-w", str(int(timeout_sec * 1000)), address]
    return ["ping", "-c", "1", "-W", str(max(1, int(timeout_sec))), address]


class IcmpChecker(Checker):
    """Успіх – вузол відповів на один ping-запит."""

    def check(self, address, port=None):
        start = time.perf_counter()
        try:
            result = subprocess.run(
                _ping_command(address, self.timeout_sec),
                capture_output=True,
                timeout=self.timeout_sec + PING_EXTRA_SEC,
            )
        except subprocess.TimeoutExpired:
            return CheckOutcome(False, error=f"тайм-аут {self.timeout_sec} с")
        except OSError as exc:  # у т.ч. PermissionError
            raise IcmpPermissionError(
                "ICMP недоступний: немає прав або утиліти ping. Використайте перевірку TCP."
            ) from exc
        if _ping_succeeded(result):
            return CheckOutcome(True, _elapsed_ms(start))
        return CheckOutcome(False, error="немає відповіді на ping")


def _ping_succeeded(result: subprocess.CompletedProcess) -> bool:
    """Windows ping повертає код 0 і на «Destination host unreachable» від маршрутизатора,
    тому справжньою відповіддю вузла вважаємо лише рядок з TTL=."""
    if result.returncode != 0:
        return False
    if platform.system() == "Windows":
        return b"TTL=" in result.stdout.upper()
    return True


# Реєстр перевірок: новий тип додається одним рядком, get_checker не змінюється (OCP)
CHECKERS = {
    CheckType.TCP: TcpChecker,
    CheckType.HTTP: HttpChecker,
    CheckType.ICMP: IcmpChecker,
}


def get_checker(check_type: CheckType, timeout_sec: float = DEFAULT_TIMEOUT_SEC) -> Checker:
    """Повертає перевірку потрібного типу."""
    try:
        return CHECKERS[check_type](timeout_sec)
    except KeyError:
        raise ValueError(f"невідомий тип перевірки: {check_type}") from None
