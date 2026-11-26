"""Командная строка для проверки ника в Telegram Web.

    python check.py login
    python check.py example
"""

from __future__ import annotations

import sys

import checker


def main(argv: list[str]) -> None:
    if not argv or argv[0] in {"-h", "--help"}:
        raise SystemExit("Команды: python check.py login | python check.py ник [ник ...]")
    if argv[0] == "login":
        checker.login()
        return
    names = [checker.normalize(item) for item in argv]
    with checker.Checker() as client:
        for name in names:
            print(f"{name}\t{client.check(name)}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
