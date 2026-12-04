"""Command-line health probe for the local MT5 terminal.

Responsibility: report whether the configured terminal initializes; no trading is performed.
Version: v1.00
Python: 3.13.17+
"""
from __future__ import annotations

import argparse
import sys

from core import __version__
from core.errors import MT5UnavailableError
from mt5.connection.client import MT5Client


def main() -> int:
    parser = argparse.ArgumentParser(description="Probe the local MetaTrader 5 terminal")
    parser.add_argument("--terminal-path", help="Optional path to terminal64.exe")
    args = parser.parse_args()
    client = MT5Client(terminal_path=args.terminal_path)
    try:
        client.connect()
        api = client.require_connection()
        info = api.terminal_info()
        print(f"MT5 connected | project=v{__version__} | terminal={info!r}")
        return 0
    except MT5UnavailableError as exc:
        print(f"MT5 unavailable: {exc}", file=sys.stderr)
        return 2
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
