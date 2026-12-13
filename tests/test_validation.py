"""Тести валідації налаштувань вузла (US-001, US-002). TC-001 – TC-006 тест-плану."""
import pytest

from upwatch.models import CheckType
from upwatch.monitoring import MAX_INTERVAL_SEC, MIN_INTERVAL_SEC, ValidationError, validate_node


class TestValidateNode:
    def test_should_accept_node_when_tcp_settings_are_valid(self):  # TC-001
        # Arrange
        check_type, address, port, interval = CheckType.TCP, "192.168.1.10", 22, 60
        # Act
        result = validate_node(check_type, address, port, interval)
        # Assert
        assert result is None  # помилки немає

    def test_should_accept_http_node_when_port_is_not_given(self):  # TC-002
        # Arrange
        args = (CheckType.HTTP, "https://example.com", None, 60)
        # Act
        result = validate_node(*args)
        # Assert
        assert result is None

    def test_should_raise_error_when_address_is_empty(self):  # TC-003
        # Arrange
        empty_address = "   "
        # Act & Assert
        with pytest.raises(ValidationError, match="адреса"):
            validate_node(CheckType.ICMP, empty_address, None, 60)

    def test_should_raise_error_when_tcp_node_has_no_port(self):  # TC-004
        with pytest.raises(ValidationError, match="TCP"):
            validate_node(CheckType.TCP, "10.0.0.1", None, 60)

    @pytest.mark.parametrize("port", [0, 65536, -1])
    def test_should_raise_error_when_port_is_out_of_range(self, port):  # TC-005
        with pytest.raises(ValidationError, match="порт"):
            validate_node(CheckType.TCP, "10.0.0.1", port, 60)

    @pytest.mark.parametrize("port", [1, 65535])
    def test_should_accept_port_when_it_is_on_the_boundary(self, port):  # TC-005, граничні значення
        assert validate_node(CheckType.TCP, "10.0.0.1", port, 60) is None

    @pytest.mark.parametrize("interval", [MIN_INTERVAL_SEC - 1, MAX_INTERVAL_SEC + 1])
    def test_should_raise_error_when_interval_is_out_of_range(self, interval):  # TC-006
        with pytest.raises(ValidationError, match="інтервал"):
            validate_node(CheckType.HTTP, "example.com", None, interval)

    @pytest.mark.parametrize("interval", [MIN_INTERVAL_SEC, MAX_INTERVAL_SEC])
    def test_should_accept_interval_when_it_is_on_the_boundary(self, interval):  # TC-006
        assert validate_node(CheckType.HTTP, "example.com", None, interval) is None
