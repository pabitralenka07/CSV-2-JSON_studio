
from __future__ import annotations

import sys


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--cli":
        from cli import run_cli

        return run_cli(sys.argv[2:])

    from app import launch_gui

    launch_gui()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
