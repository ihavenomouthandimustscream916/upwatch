"""Тести сервісу моніторингу (US-002, FR-003, FR-017). TC-007 – TC-010 тест-плану.
Мережа не використовується: перевірка підміняється FakeChecker."""
import pytest

from upwatch.checkers import CheckOutcome
from upwatch.models import CheckResult, CheckType, NodeStatus
from upwatch.monitoring import ValidationError
from tests.conftest import FakeChecker


class TestRunCheck:
    def test_should_store_successful_result_when_node_responds(self, make_service, session_factory):  # TC-007
        # Arrange
        service = make_service(FakeChecker(CheckOutcome(True, 12.5)))
        node = service.add_node("ssh", "10.0.0.1", CheckType.TCP, 22)
        # Act
        result = service.run_check(node.id)
        # Assert
        with session_factory() as session:
            stored = session.get(CheckResult, result.id)
        assert (stored.success, stored.response_time_ms, stored.error) == (True, 12.5, None)

    def test_should_store_error_text_when_check_fails(self, make_service):  # TC-008
        # Arrange
        service = make_service(FakeChecker(CheckOutcome(False, error="HTTP 503")))
        node = service.add_node("web", "https://example.com", CheckType.HTTP)
        # Act
        result = service.run_check(node.id)
        # Assert
        assert result.success is False and result.error == "HTTP 503"

    def test_should_store_failed_result_when_checker_raises(self, make_service):  # TC-009
        # Arrange
        service = make_service(FakeChecker(error=RuntimeError("ping crashed")))
        node = service.add_node("router", "10.0.0.1", CheckType.ICMP)
        # Act
        result = service.run_check(node.id)
        # Assert
        assert result.success is False and "ping crashed" in result.error

    def test_should_raise_error_when_node_does_not_exist(self, make_service):
        # Arrange
        service = make_service()
        # Act & Assert
        with pytest.raises(ValueError, match="не знайдено"):
            service.run_check(999)

    def test_should_pass_address_and_port_to_checker(self, make_service):
        # Arrange
        checker = FakeChecker(CheckOutcome(True, 1.0))
        service = make_service(checker)
        node = service.add_node("db", "  10.0.0.5  ", CheckType.TCP, 5432)
        # Act
        service.run_check(node.id)
        # Assert – адреса очищена від пробілів, порт переданий без змін
        assert checker.calls == [("10.0.0.5", 5432)]


class TestAddNode:
    def test_should_reject_icmp_node_when_os_has_no_icmp_rights(self, make_service):  # TC-010
        # Arrange
        service = make_service(icmp_ok=False)
        # Act & Assert
        with pytest.raises(ValidationError, match="TCP"):
            service.add_node("router", "10.0.0.1", CheckType.ICMP)

    def test_should_create_node_with_pending_status_and_defaults(self, make_service):
        # Arrange
        service = make_service()
        # Act
        node = service.add_node("web", "example.com", CheckType.HTTP)
        # Assert
        assert (node.status, node.interval_sec, node.fail_threshold) == (NodeStatus.PENDING, 60, 3)
