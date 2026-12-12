"""Командний рядок UpWatch.

Приклади:
    python -m upwatch check tcp github.com --port 443
    python -m upwatch check http https://example.com
    python -m upwatch add web http https://example.com --interval 60
    python -m upwatch run 1
"""
import argparse
import sys

from .checkers import IcmpPermissionError, get_checker
from .db import DEFAULT_URL, make_session_factory
from .models import DEFAULT_INTERVAL_SEC, CheckType
from .monitoring import MonitoringService, ValidationError

# коди завершення процесу
EXIT_OK = 0
EXIT_CHECK_FAILED = 1
EXIT_USAGE_ERROR = 2

CHECK_TYPES = [t.value for t in CheckType]


def _report(result) -> int:
    """Друкує результат перевірки (CheckOutcome або CheckResult) і повертає код завершення."""
    if result.success:
        print(f"OK   {result.response_time_ms} мс")
        return EXIT_OK
    print(f"FAIL {result.error}")
    return EXIT_CHECK_FAILED


def _fail(message) -> int:
    print(f"Помилка: {message}")
    return EXIT_USAGE_ERROR


def cmd_check(args) -> int:
    try:
        outcome = get_checker(CheckType(args.type)).check(args.address, args.port)
    except IcmpPermissionError as exc:
        return _fail(exc)
    return _report(outcome)


def cmd_add(args) -> int:
    service = MonitoringService(make_session_factory(args.db))
    try:
        node = service.add_node(args.name, args.address, CheckType(args.type), args.port, args.interval)
    except ValidationError as exc:
        return _fail(exc)
    print(f"Додано вузол #{node.id}: {node.name}")
    return EXIT_OK


def cmd_run(args) -> int:
    service = MonitoringService(make_session_factory(args.db))
    try:
        result = service.run_check(args.node_id)
    except ValueError as exc:  # вузол не знайдено
        return _fail(exc)
    return _report(result)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="upwatch", description="UpWatch – перевірка доступності вузлів")
    parser.add_argument("--db", default=DEFAULT_URL, help="адреса бази даних (за замовчуванням %(default)s)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="разова перевірка без збереження")
    p_check.add_argument("type", choices=CHECK_TYPES)
    p_check.add_argument("address")
    p_check.add_argument("--port", type=int)
    p_check.set_defaults(handler=cmd_check)

    p_add = sub.add_parser("add", help="додати вузол")
    p_add.add_argument("name")
    p_add.add_argument("type", choices=CHECK_TYPES)
    p_add.add_argument("address")
    p_add.add_argument("--port", type=int)
    p_add.add_argument("--interval", type=int, default=DEFAULT_INTERVAL_SEC)
    p_add.set_defaults(handler=cmd_add)

    p_run = sub.add_parser("run", help="перевірити вузол і зберегти результат")
    p_run.add_argument("node_id", type=int)
    p_run.set_defaults(handler=cmd_run)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    sys.exit(main())
