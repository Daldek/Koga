"""Helpers shared by the operations: exclusive options, the allowed root, plans."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from szkarpawa import call_allowed_dirs
from szkarpawa.exceptions import ForbiddenPathError, InvalidParameterError

from koga.store import StoreRoot

__all__ = ["PLAN_SCHEMA", "allowed_root", "exclusive", "plan_document"]

PLAN_SCHEMA = "koga-plan/1"
"""The schema of the plan of a ``check`` run (Szkarpawa's ``<tool>-plan/1``)."""


def exclusive(**given: object) -> None:
    """Refuse two options of which at most one may be given.

    Parameters
    ----------
    **given : object
        The options by name; ``None`` is "not given".

    Raises
    ------
    InvalidParameterError
        ``validation_error`` (``one_of``) naming the options given together.
    """
    named = [name for name, value in given.items() if value is not None]
    if len(named) > 1:
        raise InvalidParameterError(
            f"Give at most one of {', '.join(given)}; got {', '.join(named)}",
            details={"option": named[-1], "reason": "one_of", "given": named},
            hint=f"Leave out all but one of {', '.join(named)}.",
        )


def allowed_root(found: StoreRoot, *, given: bool) -> None:
    """Refuse a default store root outside the allowed directories of the call.

    An MCP server writes only inside its ``--allow-dir`` directories (Nogat DEV-19.3,
    AGI-5.8); Szkarpawa checks every path option, and this checks the root a call
    did not name. A call without allowed directories (the command line, Python) may
    use any root.

    Parameters
    ----------
    found : StoreRoot
        The resolved root.
    given : bool
        The call named it (``root``), so Szkarpawa checked it already.

    Raises
    ------
    ForbiddenPathError
        ``forbidden`` with ``details.option`` ``root``.
    """
    allowed = call_allowed_dirs()
    if given or allowed is None:
        return
    roots = [Path(os.path.realpath(os.path.expanduser(item))) for item in allowed]
    path = Path(os.path.realpath(found.path))
    if not any(path.is_relative_to(root) for root in roots):
        raise ForbiddenPathError(
            f"The store root {found.path} ({found.detail}) lies outside the allowed "
            "directories",
            details={
                "option": "root",
                "path": str(found.path),
                "allowed_dirs": [str(root) for root in roots],
            },
            hint="Give --root inside an allowed directory (MCP: --allow-dir).",
        )


def plan_document(targets: list[dict[str, Any]], **fields: Any) -> dict[str, Any]:
    """Return the plan of a ``check`` run: ``koga-plan/1`` with its targets first.

    Parameters
    ----------
    targets : list of dict
        Each file with ``option``, ``path``, ``action`` and, for a conflict of a plain
        write, ``reason`` (Szkarpawa's plan).
    **fields : Any
        What the command's plan says beyond its targets.

    Returns
    -------
    dict
        The document.
    """
    return {"schema": PLAN_SCHEMA, "targets": targets, **fields}
