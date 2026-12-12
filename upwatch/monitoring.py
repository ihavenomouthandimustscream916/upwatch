"""Сервіс моніторингу: налаштування вузла та виконання перевірки (US-002)."""
from __future__ import annotations

from typing import Callable, Optional

from .checkers import DEFAULT_TIMEOUT_SEC, Checker, get_checker, icmp_available
from .models import DEFAULT_INTERVAL_SEC, CheckResult, CheckType, Node

MIN_INTERVAL_SEC = 30
MAX_INTERVAL_SEC = 3600
MIN_PORT, MAX_PORT = 1, 65535


class ValidationError(ValueError):
    pass


def _validate_address(address: str) -> None:
    if not address or not address.strip():
        raise ValidationError("адреса не може бути порожньою")


def _validate_port(check_type: CheckType, port: Optional[int]) -> None:
    if port is None:
        if check_type == CheckType.TCP:
            raise ValidationError("для TCP-перевірки потрібен порт")
        return
    if not MIN_PORT <= port <= MAX_PORT:
        raise ValidationError(f"порт має бути в діапазоні {MIN_PORT}–{MAX_PORT}")


def _validate_interval(interval_sec: int) -> None:
    if not MIN_INTERVAL_SEC <= interval_sec <= MAX_INTERVAL_SEC:
        raise ValidationError(f"інтервал має бути від {MIN_INTERVAL_SEC} до {MAX_INTERVAL_SEC} с")


def validate_node(check_type: CheckType, address: str, port: Optional[int], interval_sec: int) -> None:
    _validate_address(address)
    _validate_port(check_type, port)
    _validate_interval(interval_sec)


CheckerFactory = Callable[[CheckType, float], Checker]


class MonitoringService:
    """checker_factory і icmp_probe передаються ззовні (DIP): у тестах їх можна підмінити,
    не виконуючи реальних мережевих запитів."""

    def __init__(self, session_factory, timeout_sec: float = DEFAULT_TIMEOUT_SEC,
                 checker_factory: CheckerFactory = get_checker,
                 icmp_probe: Callable[[], bool] = icmp_available):
        self.session_factory = session_factory
        self.timeout_sec = timeout_sec
        self.checker_factory = checker_factory
        self.icmp_probe = icmp_probe

    def add_node(self, name, address, check_type, port=None, interval_sec=DEFAULT_INTERVAL_SEC):
        """Додає вузол. Для ICMP без прав ОС – помилка з пропозицією TCP (FR-017)."""
        validate_node(check_type, address, port, interval_sec)
        if check_type == CheckType.ICMP and not self.icmp_probe():
            raise ValidationError("ICMP недоступний на цьому сервері: немає прав ОС. Оберіть перевірку TCP.")
        with self.session_factory() as session:
            node = Node(name=name, address=address.strip(), check_type=check_type, port=port,
                        interval_sec=interval_sec)
            session.add(node)
            session.commit()
            return node

    def run_check(self, node_id: int) -> CheckResult:
        """Виконує одну перевірку вузла і зберігає результат (FR-002, FR-003)."""
        with self.session_factory() as session:
            node = session.get(Node, node_id)
            if node is None:
                raise ValueError(f"вузол {node_id} не знайдено")
            checker = self.checker_factory(node.check_type, self.timeout_sec)
            try:
                outcome = checker.check(node.address, node.port)
                result = CheckResult(node=node, success=outcome.success,
                                     response_time_ms=outcome.response_time_ms, error=outcome.error)
            except Exception as exc:  # noqa: BLE001 – будь-яка помилка перевірки = невдала перевірка
                # IcmpPermissionError, InvalidURL тощо: результат все одно зберігається (FR-003)
                result = CheckResult(node=node, success=False, error=str(exc) or type(exc).__name__)
            session.add(result)
            session.commit()
            return result
