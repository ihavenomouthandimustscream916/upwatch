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
from .models import CheckType
from .monitoring import MonitoringService, ValidationError


def _print_outcome(success, response_time_ms, error):
    if success:
        print(f"OK   {response_time_ms} мс")
    else:
        print(f"FAIL {error}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="upwatch", description="UpWatch – перевірка доступності вузлів")
    parser.add_argument("--db", default=DEFAULT_URL, help="адреса бази даних (за замовчуванням %(default)s)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="разова перевірка без збереження")
    p_check.add_argument("type", choices=[t.value for t in CheckType])
    p_check.add_argument("address")
    p_check.add_argument("--port", type=int)

    p_add = sub.add_parser("add", help="додати вузол")
    p_add.add_argument("name")
    p_add.add_argument("type", choices=[t.value for t in CheckType])
    p_add.add_argument("address")
    p_add.add_argument("--port", type=int)
    p_add.add_argument("--interval", type=int, default=60)

    p_run = sub.add_parser("run", help="перевірити вузол і зберегти результат")
    p_run.add_argument("node_id", type=int)

    args = parser.parse_args(argv)

    if args.command == "check":
        try:
            outcome = get_checker(CheckType(args.type)).check(args.address, args.port)
        except IcmpPermissionError as exc:
            print(exc)
            return 2
        _print_outcome(outcome.success, outcome.response_time_ms, outcome.error)
        return 0 if outcome.success else 1

    service = MonitoringService(make_session_factory(args.db))
    if args.command == "add":
        try:
            node = service.add_node(args.name, args.address, CheckType(args.type), args.port, args.interval)
        except ValidationError as exc:
            print(f"Помилка: {exc}")
            return 2
        print(f"Додано вузол #{node.id}: {node.name}")
        return 0

    try:
        result = service.run_check(args.node_id)
    except ValueError as exc:  # вузол не знайдено
        print(f"Помилка: {exc}")
        return 2
    _print_outcome(result.success, result.response_time_ms, result.error)
    return 0 if result.success else 1


if __name__ == "__main__":
    sys.exit(main())
