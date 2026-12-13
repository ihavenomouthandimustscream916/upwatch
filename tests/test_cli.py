"""Тести командного рядка (python -m upwatch). TC-015 тест-плану.
База – тимчасовий файл, перевірка підміняється, мережа не використовується."""
import pytest

from upwatch import __main__ as cli
from upwatch.checkers import CheckOutcome
from upwatch.monitoring import MonitoringService
from tests.conftest import FakeChecker


@pytest.fixture
def db(tmp_path):
    return f"sqlite:///{tmp_path / 'test.db'}"


@pytest.fixture
def fake_check(monkeypatch):
    """Підміняє get_checker у CLI; повертає функцію для задання результату."""

    def _set(outcome):
        monkeypatch.setattr(cli, "get_checker", lambda check_type: FakeChecker(outcome))

    return _set


class TestCheckCommand:
    def test_should_print_ok_and_exit_0_when_check_succeeds(self, fake_check, capsys):
        fake_check(CheckOutcome(True, 42.0))
        code = cli.main(["check", "tcp", "example.com", "--port", "443"])
        assert code == cli.EXIT_OK and "OK   42.0 мс" in capsys.readouterr().out

    def test_should_print_fail_and_exit_1_when_check_fails(self, fake_check, capsys):
        fake_check(CheckOutcome(False, error="HTTP 503"))
        code = cli.main(["check", "http", "example.com"])
        assert code == cli.EXIT_CHECK_FAILED and "FAIL HTTP 503" in capsys.readouterr().out


class TestAddAndRunCommands:
    def test_should_reject_port_out_of_range_with_exit_2(self, db, capsys):  # TC-015
        code = cli.main(["--db", db, "add", "bad", "tcp", "host", "--port", "99999"])
        assert code == cli.EXIT_USAGE_ERROR and "порт" in capsys.readouterr().out

    def test_should_add_node_and_run_check(self, db, capsys, monkeypatch):
        # Arrange – сервіс з фейковою перевіркою (DIP)
        def service_with_fake(session_factory):
            return MonitoringService(session_factory,
                                     checker_factory=lambda t, s: FakeChecker(CheckOutcome(True, 5.0)))

        monkeypatch.setattr(cli, "MonitoringService", service_with_fake)
        # Act
        add_code = cli.main(["--db", db, "add", "web", "http", "example.com"])
        run_code = cli.main(["--db", db, "run", "1"])
        # Assert
        assert (add_code, run_code) == (cli.EXIT_OK, cli.EXIT_OK)
        assert "OK   5.0 мс" in capsys.readouterr().out

    def test_should_exit_2_when_node_does_not_exist(self, db, capsys):
        code = cli.main(["--db", db, "run", "99"])
        assert code == cli.EXIT_USAGE_ERROR and "не знайдено" in capsys.readouterr().out
