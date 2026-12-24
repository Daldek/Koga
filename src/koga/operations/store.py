"""Operations of the group ``store``: ``store init`` and ``store versions``."""

from __future__ import annotations

from typing import Any

from szkarpawa import Notice, OperationOutput

from koga import __version__
from koga.catalog.notices import notice
from koga.operations._common import allowed_root, plan_document
from koga.store import (
    MARKER,
    current_versions,
    inspect_root,
    link_state,
    read_root,
    store_root,
    write_marker,
)

__all__ = ["store_init", "store_versions"]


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
        ``root_conflict`` (``nested_store``, ``not_empty``, ``replica``). Otherwise
        ``root``, its ``root_source``, the ``marker`` and ``status`` (``created`` or
        ``unchanged``).

    Raises
    ------
    ConflictError
        ``conflict`` (``nested_store``, ``not_empty``, ``replica``) for a refused root.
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


def store_versions(
    *, product: str | None = None, root: str | None = None
) -> OperationOutput:
    """Name the current version of every stored file (``store versions``).

    Parameters
    ----------
    product : str, optional
        Only the files of this field of :data:`koga.fields.sources.SOURCES`.
    root : str, optional
        The store root; by default the one of the settings.

    Returns
    -------
    OperationOutput
        ``root``, ``root_source``, ``replica`` and ``versions``: of each file its
        standard path (``slot``) and its current ``version``, both below the root, with
        its origin, SHA-256, size and moment of download, and ``link``: whether the
        standard path holds this version (``ok``, ``stale``, ``missing``). A link that
        does not is the notice ``link_not_current``.

    Raises
    ------
    InputDataError
        ``data_error`` when a current version is broken (``broken_version``) or cannot
        be told (``invalid_sidecar``); never the version before it (Nogat DAT-8.2).
    SzkarpawaError
        ``not_found`` for a missing root, ``store_unavailable`` (``no_marker``) for
        one that is no store;
        ``forbidden`` for a default root outside the allowed directories of an MCP
        call.
    """
    found = store_root(root)
    allowed_root(found, given=root is not None)
    replica = read_root(found.path)
    versions: list[dict[str, Any]] = []
    notices: list[Notice] = []
    for version in current_versions(found.path, product):
        slot = version.link.relative_to(found.path).as_posix()
        link = link_state(version)
        if link != "ok":
            notices.append(notice("link_not_current", slot=slot, link=link))
        sidecar = version.sidecar
        versions.append(
            {
                "slot": slot,
                "version": version.path.parent.relative_to(found.path).as_posix(),
                "file": version.path.name,
                "provider": sidecar.get("provider"),
                "dataset": sidecar.get("dataset"),
                "downloaded_at": sidecar["downloaded_at"],
                "size_bytes": sidecar["size_bytes"],
                "sha256": sidecar.get("sha256"),
                "link": link,
            }
        )
    return OperationOutput(
        {
            "root": str(found.path),
            "root_source": found.source,
            "replica": replica,
            "versions": versions,
        },
        notices,
    )
