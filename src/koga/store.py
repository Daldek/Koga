"""Koga's store: its root, its marker and the versions of its files (Nogat DEV §19).

The store root is the first of the option ``root`` (``--root``), ``KOGA_ROOT``,
``[koga] root`` of ``nogat.toml`` and ``<data_dir>/koga`` (DEV-19.2); :func:`store_root`
resolves it and reads no store. The root holds the marker ``koga-store.json``
(``koga-store/1``, DEV-19.12) and Koga's layout (ADR-001, decision 3)::

    <root>/
    ├── koga-store.json
    ├── koga-replica.json                       only in a copy, which nothing writes
    ├── fields/<source>/<area>/<file>           a link to the current version
    │   └── versions/<label>_<sha8>/<file>      every version, beside <file>.meta.json
    ├── domains/  models/  runs/  exports/      (later steps)
    └── .incoming/<host>_<pid>_<token>/         the staging of a run

A file enters the store through ``.incoming/``, on the file system of the root: its
sidecar ``<file>.meta.json`` (``koga-meta/1``, DEV-19.16) is written beside it, both
are linked into ``versions/<label>_<sha8>/`` with :func:`os.link`, the sidecar last
(DEV-19.15), and the standard path ``<area>/<file>`` then becomes a link to that
version. The bytes of a version are never replaced by others: a fetched file whose
bytes a version already holds is ``unchanged``.

The current version of a file is the one downloaded last (:func:`current_version`,
Nogat DAT-8.2), and nothing else says so: the link at the standard path is a cache,
checked against that answer (:func:`link_state`). When the current version is broken,
the answer is ``data_error``, never the version before it.

A copy of a store on another host holds ``koga-replica.json`` (DAT-8.1): it is read
like the store, and every command that writes refuses it.

Before the first byte, :func:`inspect_root` decides what a root is: Koga's store, a
new store (a missing or empty directory, whose marker the first write creates,
DEV-19.13), or a conflict: ``nested_store`` (a marker of any tool above it, at it or,
for a directory that is not yet Koga's store, below it, DEV-19.14) and ``not_empty``
(other files) and ``replica``. A directory with Koga's layout but no marker is
``store_unavailable``, to be repaired by ``koga store init``.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import shutil
import socket
import time
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, Literal

from szkarpawa import (
    ConflictError,
    InputDataError,
    NotFoundError,
    SzkarpawaError,
    resolve_setting,
)

__all__ = [
    "INCOMING",
    "KNOWN_MARKERS",
    "LAYOUT",
    "MARKER",
    "META_SCHEMA",
    "META_SUFFIX",
    "REPLICA",
    "STORE_SCHEMA",
    "Published",
    "RootCheck",
    "StoreRoot",
    "Version",
    "current_version",
    "current_versions",
    "ensure_store",
    "find_version",
    "inspect_root",
    "link_state",
    "link_version",
    "meta_document",
    "moment_text",
    "publish",
    "read_root",
    "sha256_file",
    "staging",
    "store_around",
    "store_root",
    "write_marker",
]

MARKER: Final = "koga-store.json"
"""The marker of a store root (DEV-19.12)."""
REPLICA: Final = "koga-replica.json"
"""The mark of a copy of a store, which is only read (DAT-8.1)."""
STORE_SCHEMA: Final = "koga-store/1"
"""The schema of the marker."""
META_SCHEMA: Final = "koga-meta/1"
"""The schema of a sidecar ``<file>.meta.json`` (DEV-19.16)."""
META_SUFFIX: Final = ".meta.json"
"""What a sidecar adds to the name of its file."""
KNOWN_MARKERS: Final = (
    MARKER,
    "kartograf-store.json",
    "obserwator-store.json",
    "obserwator-data.json",
)
"""The markers of every store Koga recognises: its own and those DEV-19.12 names."""
LAYOUT: Final = ("fields", "domains", "models", "runs", "exports")
"""The top-level directories of Koga's layout (ADR-001, decision 3)."""
INCOMING: Final = ".incoming"
"""The directory of the staging of a run, inside the root (DEV-19.15)."""
_STALE_S: Final = 24 * 3600
_CHUNK: Final = 1 << 20


@dataclass(frozen=True)
class StoreRoot:
    """A store root, where its path comes from and whether its marker exists.

    Attributes
    ----------
    path : pathlib.Path
        The absolute path of the root.
    source : {"option", "env", "file", "default"}
        ``option`` for ``--root``, ``env`` for ``KOGA_ROOT``, ``file`` for
        ``[koga] root`` of ``nogat.toml``, ``default`` for ``<data_dir>/koga``.
    name : str or None
        The option, the variable or the key that gave the path (``--root``,
        ``KOGA_ROOT``, ``[koga] root``); ``None`` for the default.
    marker : bool
        The root holds ``koga-store.json``.
    """

    path: Path
    source: str
    name: str | None
    marker: bool


def _absolute(text: str | os.PathLike[str]) -> Path:
    return Path(os.path.abspath(os.path.expanduser(os.fspath(text))))


def store_root(
    explicit: str | os.PathLike[str] | None = None,
    *,
    environ: Mapping[str, str] | None = None,
) -> StoreRoot:
    """Resolve the store root by the order of DEV-19.2; read no store.

    Parameters
    ----------
    explicit : str or os.PathLike, optional
        The value of ``--root`` (the option ``root``), which wins.
    environ : Mapping, optional
        The environment to read; ``os.environ`` by default.

    Returns
    -------
    StoreRoot
        The first of ``explicit``, ``KOGA_ROOT``, ``[koga] root`` of ``nogat.toml``
        and ``<data_dir>/koga`` (``data_dir`` as Szkarpawa resolves it), with its
        source and whether the marker exists.

    Examples
    --------
    >>> found = store_root("/tmp/koga-store-example", environ={})
    >>> found.source, found.name, found.path.name
    ('option', '--root', 'koga-store-example')
    """
    from koga.tool import TOOL

    found = resolve_setting(
        "root",
        tool=TOOL,
        explicit=None if explicit is None else os.fspath(explicit),
        environ=environ,
    )
    path = _absolute(found.value)
    return StoreRoot(path, found.source, found.name, (path / MARKER).is_file())


def store_around(directory: str | os.PathLike[str]) -> Path | None:
    """Return the nearest store at or above ``directory``: the directory of a marker.

    Parameters
    ----------
    directory : str or os.PathLike
        A directory, which need not exist; links are followed.

    Returns
    -------
    pathlib.Path or None
        ``directory`` or the first of its parents that holds a marker of
        :data:`KNOWN_MARKERS`; ``None`` when there is none.
    """
    resolved = Path(os.path.realpath(os.fspath(directory)))
    for candidate in (resolved, *resolved.parents):
        if any((candidate / marker).is_file() for marker in KNOWN_MARKERS):
            return candidate
    return None


def _marker_below(root: Path) -> Path | None:
    """Return a directory below ``root`` (not ``root``) that holds a known marker."""
    for directory, _names, files in os.walk(root):
        if Path(directory) != root and any(name in KNOWN_MARKERS for name in files):
            return Path(directory)
    return None


@dataclass(frozen=True)
class RootCheck:
    """What a root is before Koga writes into it.

    Attributes
    ----------
    state : {"store", "new", "layout", "conflict"}
        ``store``: Koga's store; ``new``: a missing or empty directory, which the first
        write makes a store; ``layout``: a directory with Koga's layout but no marker,
        which only ``store init`` accepts; ``conflict``: a root Koga refuses.
    reason : str or None
        For a conflict: ``nested_store``, ``not_empty`` (DEV-19.20) or ``replica``
        (DAT-8.1).
    store : pathlib.Path or None
        For ``nested_store``: the directory whose marker was found.
    """

    state: Literal["store", "new", "layout", "conflict"]
    reason: Literal["nested_store", "not_empty", "replica"] | None = None
    store: Path | None = None

    def error(self, root: Path) -> ConflictError:
        """Return the ``conflict`` of a refused root (DEV-19.14, DEV-19.20).

        Parameters
        ----------
        root : pathlib.Path
            The refused root.

        Returns
        -------
        ConflictError
            With ``details.reason``, ``details.paths`` (the root) and, for a nested
            store, ``details.store``.
        """
        if self.reason == "nested_store":
            return ConflictError(
                f"The store root {root} would nest in or around the store {self.store}",
                details={
                    "reason": "nested_store",
                    "paths": [str(root)],
                    "store": str(self.store),
                },
                hint="Give a --root outside every other store and with none inside it.",
            )
        if self.reason == "replica":
            return ConflictError(
                f"The store root {root} is a read-only copy of a store ({REPLICA})",
                details={"reason": "replica", "paths": [str(root)]},
                hint="Write the store on the host that keeps it, or name another root.",
            )
        return ConflictError(
            f"The store root {root} holds other files and is no store of Koga",
            details={"reason": "not_empty", "paths": [str(root)]},
            hint="Give --root an empty or new directory, or Koga's store.",
        )


def _read_marker(root: Path) -> dict[str, Any]:
    path = root / MARKER
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InputDataError(
            f"The store marker cannot be read: {path}: {exc}",
            details={"reason": "invalid_marker", "path": str(path)},
            hint="Restore koga-store.json from a backup or rename the root.",
        ) from exc
    if (
        not isinstance(document, dict)
        or document.get("schema") != STORE_SCHEMA
        or document.get("tool") != "koga"
    ):
        raise InputDataError(
            f"The store marker is not {STORE_SCHEMA} of Koga: {path}",
            details={"reason": "invalid_marker", "path": str(path)},
            hint="Restore koga-store.json from a backup or rename the root.",
        )
    return document


def inspect_root(root: Path, *, init: bool = False) -> RootCheck:
    """Decide what ``root`` is before anything is written into it.

    Parameters
    ----------
    root : pathlib.Path
        The absolute store root, which need not exist.
    init : bool, optional
        For ``store init``: a directory with Koga's layout but no marker is the
        state ``layout`` instead of an error.

    Returns
    -------
    RootCheck
        ``store``, ``new``, ``layout`` (with ``init``) or a ``conflict`` with its
        reason.

    Raises
    ------
    InputDataError
        ``data_error`` (``invalid_marker``) when the root's marker is unreadable.
    SzkarpawaError
        ``store_unavailable`` (``no_marker``) when the root has Koga's layout but no
        marker and ``init`` is false; the hint names ``koga store init``.
    """
    for parent in root.parents:
        if any((parent / marker).is_file() for marker in KNOWN_MARKERS):
            return RootCheck("conflict", "nested_store", parent)
    if root.exists() and not root.is_dir():
        return RootCheck("conflict", "not_empty")
    if not root.exists():
        return RootCheck("new")
    if (root / REPLICA).is_file():
        return RootCheck("conflict", "replica")
    if any((root / marker).is_file() for marker in KNOWN_MARKERS if marker != MARKER):
        return RootCheck("conflict", "nested_store", root)
    if (root / MARKER).is_file():
        _read_marker(root)
        return RootCheck("store")
    entries = list(root.iterdir())
    if not entries:
        return RootCheck("new")
    below = _marker_below(root)
    if below is not None:
        return RootCheck("conflict", "nested_store", below)
    if all(
        entry.name in (*LAYOUT, INCOMING) and entry.is_dir() and not entry.is_symlink()
        for entry in entries
    ):
        if init:
            return RootCheck("layout")
        raise SzkarpawaError(
            f"The directory {root} has Koga's layout but no {MARKER}",
            code="store_unavailable",
            details={"reason": "no_marker", "path": str(root)},
            hint=f"Check it and run: koga store init --root {root}",
        )
    return RootCheck("conflict", "not_empty")


def read_root(root: Path) -> bool:
    """Check that ``root`` is Koga's store or a copy of it, for a command that reads.

    Parameters
    ----------
    root : pathlib.Path
        The absolute store root.

    Returns
    -------
    bool
        ``True`` for a copy (``koga-replica.json``, DAT-8.1).

    Raises
    ------
    InputDataError
        ``data_error`` (``invalid_marker``) when the marker is unreadable.
    SzkarpawaError
        ``not_found`` for a missing directory, ``store_unavailable`` (``no_marker``) for
        one that is no store.
    """
    if not root.is_dir():
        raise NotFoundError(
            f"The store root does not exist: {root}",
            details={"path": str(root)},
            hint="Give Koga's store with --root, or fetch a field: it creates one.",
        )
    if not (root / MARKER).is_file():
        raise SzkarpawaError(
            f"The directory {root} is not Koga's store: it has no {MARKER}",
            code="store_unavailable",
            details={"reason": "no_marker", "path": str(root)},
            hint="Give Koga's store with --root, or run koga store init to repair one.",
        )
    _read_marker(root)
    return (root / REPLICA).is_file()


def moment_text(value: dt.datetime) -> str:
    """Return a moment as Nogat writes it (DAT-3.1): RFC 3339 in UTC with ``Z``.

    Parameters
    ----------
    value : datetime.datetime
        An aware moment.

    Returns
    -------
    str
        The text.

    Examples
    --------
    >>> moment_text(dt.datetime.fromisoformat("2026-12-24T11:15:00+01:00"))
    '2026-12-24T10:15:00Z'
    """
    return value.astimezone(dt.UTC).isoformat().removesuffix("+00:00") + "Z"


def _atomic_json(path: Path, document: Mapping[str, Any]) -> None:
    temporary = path.with_name(f".{path.name}.{secrets.token_hex(4)}.tmp")
    try:
        temporary.write_text(
            json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        os.replace(temporary, path)
    finally:
        with contextlib.suppress(FileNotFoundError):
            temporary.unlink()


def write_marker(root: Path, *, version: str) -> Path:
    """Create the root and write its marker ``koga-store.json`` (DEV-19.13).

    Parameters
    ----------
    root : pathlib.Path
        The store root; created with its parents when missing.
    version : str
        Koga's version, the marker's ``producer_version``.

    Returns
    -------
    pathlib.Path
        The marker.

    Raises
    ------
    OSError
        If the directory or the file cannot be written.
    """
    root.mkdir(parents=True, exist_ok=True)
    marker = root / MARKER
    _atomic_json(
        marker,
        {
            "schema": STORE_SCHEMA,
            "tool": "koga",
            "created_at": moment_text(dt.datetime.now(dt.UTC)),
            "producer_version": version,
            "layout": list(LAYOUT),
        },
    )
    return marker


def ensure_store(root: Path, *, version: str) -> bool:
    """Make sure ``root`` is Koga's store, creating it on the first write.

    Parameters
    ----------
    root : pathlib.Path
        The absolute store root.
    version : str
        Koga's version, written into a new marker.

    Returns
    -------
    bool
        ``True`` when the store was created now.

    Raises
    ------
    ConflictError
        ``nested_store`` or ``not_empty`` (:meth:`RootCheck.error`).
    InputDataError, SzkarpawaError
        As :func:`inspect_root`.
    """
    check = inspect_root(root)
    if check.state == "conflict":
        raise check.error(root)
    if check.state == "store":
        return False
    write_marker(root, version=version)
    return True


def _remove_stale(parent: Path) -> None:
    now = time.time()
    for entry in parent.iterdir():
        with contextlib.suppress(OSError):
            if entry.is_dir() and now - entry.stat().st_mtime > _STALE_S:
                shutil.rmtree(entry, ignore_errors=True)


@contextlib.contextmanager
def staging(root: Path) -> Iterator[Path]:
    """Yield the staging directory of a run, ``<root>/.incoming/<host>_<pid>_<token>``.

    It lies on the file system of the store, so its files are linked into place; it is
    removed whatever the outcome, and the staging directories of other runs older than
    24 hours (a run that was killed) are removed when a new one is made.

    Parameters
    ----------
    root : pathlib.Path
        The store root, which must exist.

    Yields
    ------
    pathlib.Path
        The empty staging directory.
    """
    parent = root / INCOMING
    host = re.sub(r"[^\w.-]", "_", socket.gethostname()) or "host"
    directory = parent / f"{host}_{os.getpid()}_{secrets.token_hex(4)}"
    try:
        directory.mkdir(parents=True)
        _remove_stale(parent)
        yield directory
    finally:
        shutil.rmtree(directory, ignore_errors=True)
        with contextlib.suppress(OSError):
            parent.rmdir()


def sha256_file(path: Path) -> tuple[str, int]:
    """Return the SHA-256 of a file and its size in bytes.

    Parameters
    ----------
    path : pathlib.Path
        The file.

    Returns
    -------
    tuple of (str, int)
        64 lower-case hexadecimal digits and the size [B].
    """
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        while chunk := handle.read(_CHUNK):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def meta_document(
    *,
    version: str,
    dataset: str,
    country: str,
    provider: str,
    size_bytes: int,
    sha256: str,
    downloaded_at: dt.datetime,
    license: Mapping[str, Any],
    attribution: Sequence[str],
    request: Mapping[str, Any],
    extra: Mapping[str, Any],
) -> dict[str, Any]:
    """Build a sidecar ``koga-meta/1`` with the fields of DEV-19.16.

    Parameters
    ----------
    version : str
        Koga's version (``producer_version``).
    dataset : str
        The dataset key ``<scope>.<provider>.<name>``; also ``dataset_key``.
    country : str
        ``EU`` or ``GLOBAL`` (or an ISO 3166-1 alpha-2 code).
    provider : str
        The short name of the organisation that publishes the data.
    size_bytes : int
        The size of the file [B].
    sha256 : str
        The SHA-256 of the file.
    downloaded_at : datetime.datetime
        When the file was downloaded, aware, written in UTC.
    license : Mapping
        ``{id, attribution, url}``.
    attribution : sequence of str
        The provider's lines (Nogat DAT-7.2).
    request : Mapping
        The request that produced the file, in Koga's keys.
    extra : Mapping
        Koga's own details.

    Returns
    -------
    dict
        The sidecar document.
    """
    return {
        "schema": META_SCHEMA,
        "producer": "koga",
        "producer_version": version,
        "dataset": dataset,
        "dataset_key": dataset,
        "country": country,
        "provider": provider,
        "size_bytes": size_bytes,
        "sha256": sha256,
        "downloaded_at": moment_text(downloaded_at),
        "license": dict(license),
        "attribution": list(attribution),
        "request": dict(request),
        "extra": dict(extra),
    }


def _canonical(document: Mapping[str, Any]) -> str:
    return json.dumps(document, sort_keys=True, ensure_ascii=False)


@dataclass(frozen=True)
class Version:
    """A stored version of a file.

    Attributes
    ----------
    path : pathlib.Path
        The file, ``<unit>/versions/<label>_<sha8>/<file>``.
    sidecar : Mapping
        Its ``koga-meta/1`` document.
    downloaded_at : datetime.datetime
        When it was downloaded, aware.
    """

    path: Path
    sidecar: Mapping[str, Any]
    downloaded_at: dt.datetime

    @property
    def link(self) -> Path:
        """pathlib.Path: the standard path ``<unit>/<file>`` of the file."""
        return self.path.parents[2] / self.path.name


def _read_version(sidecar: Path) -> Version:
    try:
        document = json.loads(sidecar.read_text(encoding="utf-8"))
        downloaded_at = dt.datetime.fromisoformat(document["downloaded_at"])
        if downloaded_at.tzinfo is None:
            raise ValueError("downloaded_at has no zone")
        int(document["size_bytes"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise InputDataError(
            f"A sidecar of the store cannot be read: {sidecar}: {exc}",
            details={"reason": "invalid_sidecar", "path": str(sidecar)},
            hint="Nobody can tell the current version: restore the sidecar, or delete "
            "its version directory.",
        ) from exc
    return Version(
        sidecar.with_name(sidecar.name.removesuffix(META_SUFFIX)),
        document,
        downloaded_at,
    )


def current_version(unit: Path, name: str) -> Version | None:
    """Return the current version of a file: the one downloaded last (DAT-8.2).

    Two versions of one moment are told apart by their directories. The file's size is
    checked against its sidecar, its SHA-256 is not: a field has hundreds of megabytes.

    Parameters
    ----------
    unit : pathlib.Path
        The directory of the unit (``<root>/fields/<source>/<area>``).
    name : str
        The file name.

    Returns
    -------
    Version or None
        ``None`` when no version of the file is stored.

    Raises
    ------
    InputDataError
        ``data_error``: a sidecar of the file cannot be read (``invalid_sidecar``), or
        the current version has no file or one of another size (``broken_version``).
    """
    found = [
        _read_version(sidecar)
        for sidecar in (unit / "versions").glob(f"*/{name}{META_SUFFIX}")
    ]
    if not found:
        return None
    current = max(found, key=lambda item: (item.downloaded_at, item.path.as_posix()))
    expected = int(current.sidecar["size_bytes"])
    size = current.path.stat().st_size if current.path.is_file() else None
    if size != expected:
        raise InputDataError(
            f"The current version of {name} is broken: {current.path}",
            details={
                "reason": "broken_version",
                "path": str(current.path),
                "size_bytes": size,
                "expected_bytes": expected,
            },
            hint="Fetch it again with --force, or restore the file from a backup.",
        )
    return current


def current_versions(root: Path, source: str | None = None) -> list[Version]:
    """Return the current version of every file of a store, by path.

    Parameters
    ----------
    root : pathlib.Path
        The store root.
    source : str, optional
        Only the files of this source of :data:`koga.fields.sources.SOURCES`.

    Returns
    -------
    list of Version
        One per file.

    Raises
    ------
    InputDataError
        As :func:`current_version`, for the first file it concerns.
    """
    files = {
        (sidecar.parents[2], sidecar.name.removesuffix(META_SUFFIX))
        for sidecar in (root / "fields").glob(
            f"{source or '*'}/*/versions/*/*{META_SUFFIX}"
        )
    }
    found = (current_version(unit, name) for unit, name in sorted(files))
    return [version for version in found if version is not None]


def link_state(version: Version) -> Literal["ok", "stale", "missing"]:
    """Compare the link at the standard path with the current version (DAT-8.2).

    Parameters
    ----------
    version : Version
        The current version of its file.

    Returns
    -------
    {"ok", "stale", "missing"}
        ``ok``: the standard path holds this version, as a link or, in a copy made
        without hard links, as a file with the same sidecar and size; ``stale``: it
        holds another one; ``missing``: it or its sidecar does not exist.
    """
    link, meta = version.link, version.link.with_name(version.path.name + META_SUFFIX)
    if not link.is_file() or not meta.is_file():
        return "missing"
    same = (
        meta.read_bytes()
        == version.path.with_name(version.path.name + META_SUFFIX).read_bytes()
    )
    size = link.stat().st_size
    return "ok" if same and size == version.sidecar["size_bytes"] else "stale"


def find_version(unit: Path, name: str, request: Mapping[str, Any]) -> Version | None:
    """Return the current version of ``name`` when the same request produced it.

    Parameters
    ----------
    unit : pathlib.Path
        The directory of the unit (``<root>/fields/<source>/<area>``).
    name : str
        The file name.
    request : Mapping
        The request of the planned download (the sidecar's ``request``).

    Returns
    -------
    Version or None
        ``None`` when there is no version or the current one has another request.

    Raises
    ------
    InputDataError
        As :func:`current_version`.
    """
    current = current_version(unit, name)
    if current is None:
        return None
    same = _canonical(current.sidecar.get("request") or {}) == _canonical(request)
    return current if same else None


@dataclass(frozen=True)
class Published:
    """A file published into the store.

    Attributes
    ----------
    path : pathlib.Path
        The file in ``versions/<label>_<sha8>/``.
    current : pathlib.Path
        Its standard path, a hard link to it.
    sha256 : str
        The SHA-256 of the file.
    size_bytes : int
        Its size [B].
    status : {"new", "unchanged"}
        ``new`` for a new version; ``unchanged`` when a version already held the
        same bytes (DEV-19.19).
    """

    path: Path
    current: Path
    sha256: str
    size_bytes: int
    status: Literal["new", "unchanged"]

    def to_dict(self) -> dict[str, Any]:
        """Return the entry of ``files[]``: ``{path, size_bytes, sha256, status}``."""
        return {
            "path": str(self.path),
            "size_bytes": self.size_bytes,
            "sha256": self.sha256,
            "status": self.status,
        }


def _replace_link(source: Path, target: Path) -> None:
    """Make ``target`` a hard link to ``source``, replacing it atomically."""
    temporary = target.with_name(f".{target.name}.{secrets.token_hex(4)}.tmp")
    try:
        os.link(source, temporary)
        os.replace(temporary, target)
    finally:
        with contextlib.suppress(FileNotFoundError):
            temporary.unlink()


def link_version(version: Path) -> Path:
    """Point the standard path of a file, and of its sidecar, at one version.

    Parameters
    ----------
    version : pathlib.Path
        The file in ``versions/<label>_<sha8>/``.

    Returns
    -------
    pathlib.Path
        The standard path ``<unit>/<file>``.
    """
    unit = version.parents[2]
    for name in (version.name, version.name + META_SUFFIX):
        _replace_link(version.with_name(name), unit / name)
    return unit / version.name


def _is_current(target: Path) -> bool:
    """Whether a version is readable, whole by its size and the current one."""
    try:
        current = current_version(target.parents[2], target.name)
    except InputDataError:
        return False
    return current is not None and current.path == target


def publish(
    unit: Path,
    *,
    label: str,
    staged: Path,
    sha256: str,
    size_bytes: int,
    sidecar: Mapping[str, Any],
) -> Published:
    """Publish a staged file as a version of its unit and make it the current one.

    A version that already holds the same bytes stays. It takes the new sidecar when it
    was not the current one, since it is the version downloaded last now; a broken file
    or sidecar of it is replaced.

    Parameters
    ----------
    unit : pathlib.Path
        The directory of the unit, inside the store.
    label : str
        The label of the version (``2023-10``).
    staged : pathlib.Path
        The verified file in the run's staging directory.
    sha256 : str
        Its SHA-256.
    size_bytes : int
        Its size [B].
    sidecar : Mapping
        Its ``koga-meta/1`` document.

    Returns
    -------
    Published
        The version, its standard path and its status.

    Raises
    ------
    OSError
        If a link cannot be made (the store needs hard links, DEV-19.15).
    """
    name = staged.name
    target = unit / "versions" / f"{label}_{sha256[:8]}" / name
    held = target.is_file() and sha256_file(target)[0] == sha256
    if not held:
        target.parent.mkdir(parents=True, exist_ok=True)
        _replace_link(staged, target)
    if not held or not _is_current(target):
        staged_meta = staged.with_name(name + META_SUFFIX)
        staged_meta.write_text(
            json.dumps(dict(sidecar), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        _replace_link(staged_meta, target.with_name(name + META_SUFFIX))
    current = link_version(target)
    return Published(
        target, current, sha256, size_bytes, "unchanged" if held else "new"
    )
