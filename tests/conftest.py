"""Спільні фікстури: база даних у пам'яті та фейкові перевірки (без мережі)."""
import pytest

from upwatch.checkers import Checker, CheckOutcome
from upwatch.db import make_session_factory
from upwatch.monitoring import MonitoringService


class FakeChecker(Checker):
    """Повертає заздалегідь заданий результат або кидає заданий виняток."""

    def __init__(self, outcome=None, error=None):
        super().__init__()
        self.outcome = outcome
        self.error = error
        self.calls = []

    def check(self, address, port=None):
        self.calls.append((address, port))
        if self.error:
            raise self.error
        return self.outcome


@pytest.fixture
def session_factory():
    return make_session_factory("sqlite://")


@pytest.fixture
def make_service(session_factory):
    """Створює MonitoringService з фейковою перевіркою (завдяки DIP з ЛР № 7)."""

    def _make(checker=None, icmp_ok=True):
        checker = checker or FakeChecker(CheckOutcome(True, 12.5))
        return MonitoringService(session_factory, checker_factory=lambda check_type, timeout: checker,
                                 icmp_probe=lambda: icmp_ok)

    return _make
