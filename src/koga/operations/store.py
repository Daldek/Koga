"""Operations of the group ``store``."""

from __future__ import annotations

from typing import Any

from szkarpawa import OperationOutput

from koga import __version__
from koga.operations._common import allowed_root, plan_document
from koga.store import MARKER, inspect_root, store_root, write_marker

__all__ = ["store_init"]


def store_init(*, root: str | None = None, check: bool = False) -> OperationOutput:
    """Make a directory Koga's store by writing its marker (``store init``).

    Parameters
    ----------
    root : str, optional
        The store root; by default the one of the settings (``KOGA_ROOT``,
        ``[koga] root``, ``<data_dir>/koga``).
    check : bool, optional
        Plan without effects.

    Returns
    -------
    OperationOutput
        With ``check``, the plan: the marker with the action ``write``, no target for
        a root that is already Koga's store, or the root with ``conflict`` and
        ``root_conflict`` (``nested_store``, ``not_empty``). Otherwise ``root``, its
        ``root_source``, the ``marker`` and ``status`` (``created`` or
        ``unchanged``).

    Raises
    ------
    ConflictError
        ``conflict`` (``nested_store``, ``not_empty``) for a refused root.
    InputDataError
        ``data_error`` (``invalid_marker``) for an unreadable marker.
    ForbiddenPathError
        ``forbidden`` for a default root outside the allowed directories of an MCP
        call.
    """
    found = store_root(root)
    allowed_root(found, given=root is not None)
    state = inspect_root(found.path, init=True)
    marker = found.path / MARKER
    described: dict[str, Any] = {
        "root": str(found.path),
        "root_source": found.source,
        "marker": str(marker),
    }
    if check:
        if state.state == "conflict":
            targets = [
                {"option": "root", "path": str(found.path), "action": "conflict"}
            ]
            conflict = {
                "reason": state.reason,
                "store": None if state.store is None else str(state.store),
            }
        else:
            targets = (
                []
                if state.state == "store"
                else [{"option": "root", "path": str(marker), "action": "write"}]
            )
            conflict = None
        return OperationOutput(
            plan_document(targets, **described, root_conflict=conflict), check=True
        )
    if state.state == "conflict":
        raise state.error(found.path)
    if state.state == "store":
        return OperationOutput({**described, "status": "unchanged"})
    write_marker(found.path, version=__version__)
    return OperationOutput({**described, "status": "created"}, files=[marker])
