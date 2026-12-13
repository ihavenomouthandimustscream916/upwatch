"""Тести перевірок TCP / HTTP / ICMP (US-002, FR-002, FR-017). TC-011 – TC-014 тест-плану.
Зовнішня мережа не використовується: локальні сервери на 127.0.0.1 та підміна subprocess.run."""
import http.server
import socket
import subprocess
import threading

import pytest

from upwatch import checkers
from upwatch.checkers import (CheckOutcome, HttpChecker, IcmpChecker, IcmpPermissionError, TcpChecker,
                              _build_url, _ping_succeeded, get_checker)
from upwatch.models import CheckType


# ---------- фікстури: локальні сервери ----------

@pytest.fixture
def tcp_server():
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen()
    yield srv.getsockname()[1]
    srv.close()


@pytest.fixture
def closed_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()  # порт вільний – з'єднання буде відхилено
    return port


@pytest.fixture
def http_server():
    """HTTP-сервер, що повертає код зі шляху: GET /503 → 503."""

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(int(self.path.strip("/") or 200))
            self.end_headers()

        def log_message(self, *args):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


# ---------- TCP ----------

class TestTcpChecker:
    def test_should_succeed_when_port_is_open(self, tcp_server):  # TC-011
        outcome = TcpChecker(timeout_sec=2).check("127.0.0.1", tcp_server)
        assert outcome.success is True and outcome.response_time_ms >= 0

    def test_should_fail_with_error_text_when_connection_is_refused(self, monkeypatch):
        # Детерміновано на будь-якій ОС: на Windows закритий порт дає тайм-аут, а не відмову
        def refuse(*args, **kwargs):
            raise ConnectionRefusedError("connection refused")

        monkeypatch.setattr(checkers.socket, "create_connection", refuse)
        outcome = TcpChecker(timeout_sec=1).check("10.0.0.1", 22)
        assert outcome == CheckOutcome(False, error="connection refused")

    def test_should_fail_with_timeout_message_when_host_does_not_answer(self, monkeypatch):
        def hang(*args, **kwargs):
            raise socket.timeout()

        monkeypatch.setattr(checkers.socket, "create_connection", hang)
        outcome = TcpChecker(timeout_sec=1).check("10.0.0.1", 22)
        assert outcome == CheckOutcome(False, error="тайм-аут 1 с")

    def test_should_fail_without_network_call_when_port_is_missing(self):
        outcome = TcpChecker().check("127.0.0.1", None)
        assert outcome == CheckOutcome(False, error="для TCP-перевірки потрібен порт")


# ---------- HTTP ----------

class TestHttpChecker:
    @pytest.mark.parametrize("code", [200, 301, 404])
    def test_should_succeed_when_status_is_below_500(self, http_server, code):  # TC-012
        outcome = HttpChecker(timeout_sec=2).check(f"{http_server}/{code}")
        assert outcome.success is True

    @pytest.mark.parametrize("code", [500, 503])
    def test_should_fail_with_status_in_error_when_server_returns_5xx(self, http_server, code):  # TC-013
        outcome = HttpChecker(timeout_sec=2).check(f"{http_server}/{code}")
        assert outcome.success is False and outcome.error == f"HTTP {code}"

    def test_should_fail_when_server_is_unreachable(self, closed_port):
        outcome = HttpChecker(timeout_sec=1).check(f"http://127.0.0.1:{closed_port}")
        assert outcome.success is False and outcome.error


class TestBuildUrl:
    @pytest.mark.parametrize("address, port, expected", [
        ("example.com", None, "http://example.com"),
        ("example.com", 8080, "http://example.com:8080"),
        ("https://h/p?q=1", 8443, "https://h:8443/p?q=1"),
        ("http://host:8080/health", 8081, "http://host:8081/health"),
        ("[::1]", 80, "http://[::1]:80"),
    ])
    def test_should_build_valid_url(self, address, port, expected):
        assert _build_url(address, port) == expected


# ---------- ICMP (subprocess.run підмінено) ----------

def _completed(returncode, stdout=b""):
    return subprocess.CompletedProcess(args=[], returncode=returncode, stdout=stdout, stderr=b"")


class TestIcmpChecker:
    @pytest.mark.parametrize("os_name", ["Windows", "Linux"])
    def test_should_succeed_when_host_replies(self, monkeypatch, os_name):
        monkeypatch.setattr(checkers.platform, "system", lambda: os_name)
        monkeypatch.setattr(checkers.subprocess, "run", lambda *a, **k: _completed(0, b"Reply from 10.0.0.1: TTL=64"))
        assert IcmpChecker(timeout_sec=1).check("10.0.0.1").success is True

    def test_should_fail_when_ping_returns_error_code(self, monkeypatch):
        monkeypatch.setattr(checkers.subprocess, "run", lambda *a, **k: _completed(1))
        outcome = IcmpChecker(timeout_sec=1).check("10.0.0.1")
        assert outcome.success is False and outcome.error == "немає відповіді на ping"

    def test_should_raise_permission_error_when_ping_cannot_start(self, monkeypatch):  # TC-014
        def deny(*args, **kwargs):
            raise PermissionError("operation not permitted")

        monkeypatch.setattr(checkers.subprocess, "run", deny)
        with pytest.raises(IcmpPermissionError, match="TCP"):
            IcmpChecker(timeout_sec=1).check("10.0.0.1")

    def test_should_fail_with_timeout_when_ping_hangs(self, monkeypatch):
        def hang(*args, **kwargs):
            raise subprocess.TimeoutExpired(cmd="ping", timeout=1)

        monkeypatch.setattr(checkers.subprocess, "run", hang)
        outcome = IcmpChecker(timeout_sec=1).check("10.0.0.1")
        assert outcome.success is False and "тайм-аут" in outcome.error


class TestPingSucceeded:
    def test_should_return_false_when_windows_router_reports_unreachable(self, monkeypatch):
        monkeypatch.setattr(checkers.platform, "system", lambda: "Windows")
        result = _completed(0, b"Reply from 192.168.1.1: Destination host unreachable.")
        assert _ping_succeeded(result) is False

    def test_should_return_true_when_linux_ping_exits_with_0(self, monkeypatch):
        monkeypatch.setattr(checkers.platform, "system", lambda: "Linux")
        assert _ping_succeeded(_completed(0, b"64 bytes from 10.0.0.1: icmp_seq=1 ttl=64")) is True

    def test_should_return_true_when_windows_reply_has_ttl(self, monkeypatch):
        monkeypatch.setattr(checkers.platform, "system", lambda: "Windows")
        assert _ping_succeeded(_completed(0, b"Reply from 10.0.0.1: bytes=32 time<1ms TTL=128")) is True


# ---------- реєстр ----------

class TestGetChecker:
    @pytest.mark.parametrize("check_type, cls", [
        (CheckType.TCP, TcpChecker), (CheckType.HTTP, HttpChecker), (CheckType.ICMP, IcmpChecker)])
    def test_should_return_checker_of_matching_type(self, check_type, cls):
        assert isinstance(get_checker(check_type, 3), cls)

    def test_should_pass_timeout_to_checker(self):
        assert get_checker(CheckType.TCP, 3).timeout_sec == 3

    def test_should_raise_value_error_when_type_is_unknown(self):
        with pytest.raises(ValueError, match="невідомий"):
            get_checker("ftp")
