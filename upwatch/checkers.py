"""Перевірки доступності вузла: TCP, HTTP, ICMP (US-002, FR-002, FR-017)."""
from __future__ import annotations

import platform
import shutil
import socket
import subprocess
import time
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from .models import CheckType

DEFAULT_TIMEOUT_SEC = 10  # FR-002: тайм-аут однієї перевірки – 10 с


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


class HttpChecker(Checker):
    """Успіх – сервер відповів кодом < 500. Код 5xx або тайм-аут – невдача."""

    def check(self, address, port=None):
        url = address if address.startswith(("http://", "https://")) else f"http://{address}"
        if port is not None:
            scheme, rest = url.split("://", 1)
            host, _, path = rest.partition("/")
            url = f"{scheme}://{host}:{port}/{path}"
        start = time.perf_counter()
        try:
            with urllib.request.urlopen(url, timeout=self.timeout_sec) as resp:
                code = resp.status
        except urllib.error.HTTPError as exc:
            code = exc.code
        except (urllib.error.URLError, socket.timeout, OSError) as exc:
            return CheckOutcome(False, error=str(getattr(exc, "reason", exc)))
        elapsed = _elapsed_ms(start)
        if code >= 500:
            return CheckOutcome(False, elapsed, f"HTTP {code}")
        return CheckOutcome(True, elapsed)
