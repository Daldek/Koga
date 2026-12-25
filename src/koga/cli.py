"""The command line of Koga: the console script ``koga``.

Szkarpawa makes it from the catalog (:data:`koga.tool.TOOL`):
``koga <group> <verb> --option value``, ``--json``, ``--schema``, ``--lang``,
``koga mcp`` and ``koga server``.
"""

from __future__ import annotations

import sys

__all__ = ["main"]


def main(argv: list[str] | None = None) -> int:
    """Run the command line of Koga.

    Parameters
    ----------
    argv : list of str, optional
        The arguments without the program name; ``sys.argv[1:]`` by default.

    Returns
    -------
    int
        The exit code.
    """
    from szkarpawa.cli import main as run

    from koga.tool import TOOL

    return run(TOOL, sys.argv[1:] if argv is None else argv)


if __name__ == "__main__":
    sys.exit(main())
