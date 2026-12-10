"""Koga's store: its root, its marker and the versions of its files (Nogat DEV §19).

The store root is the first of the option ``root`` (``--root``), ``KOGA_ROOT``,
``[koga] root`` of ``nogat.toml`` and ``<data_dir>/koga`` (DEV-19.2); :func:`store_root`
resolves it and reads no store. The root holds the marker ``koga-store.json``
(``koga-store/1``, DEV-19.12) and Koga's layout (ADR-001, decision 3)::

    <root>/
    ├── koga-store.json
    ├── fields/<source>/<area>/<file>           the current version: a hard link
    │   └── versions/<label>_<sha8>/<file>      every version, beside <file>.meta.json
    ├── domains/  models/  runs/  exports/      (later steps)
    └── .incoming/<host>_<pid>_<token>/         the staging of a run

A file enters the store through ``.incoming/``, on the file system of the root: its
sidecar ``<file>.meta.json`` (``koga-meta/1``, DEV-19.16) is written beside it, both
are linked into ``versions/<label>_<sha8>/`` with :func:`os.link`, the sidecar last
(DEV-19.15), and the standard path ``<area>/<file>`` then becomes a link to that
version. A version is never overwritten: a fetched file whose bytes a version already
holds is ``unchanged``.

Before the first byte, :func:`inspect_root` decides what a root is: Koga's store, a
new store (a missing or empty directory, whose marker the first write creates,
DEV-19.13), or a conflict: ``nested_store`` (a marker of any tool above it, at it or,
for a directory that is not yet Koga's store, below it, DEV-19.14) and ``not_empty``
(other files). A directory with Koga's layout but no marker is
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
import tomllib
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, Literal

from szkarpawa import config_path, resolve_setting
from szkarpawa.exceptions import ConflictError, InputDataError, SzkarpawaError

__all__ = [
    "INCOMING",
    "KNOWN_MARKERS",
    "LAYOUT",
    "MARKER",
    "META_SCHEMA",
    "STORE_SCHEMA",
    "Published",
    "RootCheck",
    "StoreRoot",
    "ensure_store",
    "find_version",
    "inspect_root",
    "meta_document",
    "publish",
    "sha256_file",
    "staging",
    "store_around",
    "store_root",
    "write_marker",
]

MARKER: Final = "koga-store.json"
"""The marker of a store root (DEV-19.12)."""
STORE_SCHEMA: Final = "koga-store/1"
"""The schema of the marker."""
META_SCHEMA: Final = "koga-meta/1"
"""The schema of a sidecar ``<file>.meta.json`` (DEV-19.16)."""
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
ROOT_VARIABLE: Final = "KOGA_ROOT"
"""The environment variable of the store root (DEV-19.2)."""
_STALE_S: Final = 24 * 3600
_CHUNK: Final = 1 << 20

RootSource = Literal["option", "environment", "file", "default"]


@dataclass(frozen=True)
class StoreRoot:
    """A store root, where its path comes from and whether its marker exists.

    Attributes
    ----------
    path : pathlib.Path
        The absolute path of the root.
    source : {"option", "environment", "file", "default"}
        ``option`` for ``--root``, ``environment`` for ``KOGA_ROOT``, ``file`` for
        ``[koga] root`` of ``nogat.toml``, ``default`` for ``<data_dir>/koga``.
    detail : str
        The option, the variable or the key that gave the path (``--root``,
        ``KOGA_ROOT``, ``[koga] root``, ``data_dir``).
    marker : bool
        The root holds ``koga-store.json``.
    """

    path: Path
    source: RootSource
    detail: str
    marker: bool

    def to_dict(self) -> dict[str, Any]:
        """Return ``{"path", "source", "detail", "marker"}`` (JSON-native)."""
        return {
            "path": str(self.path),
            "source": self.source,
            "detail": self.detail,
            "marker": self.marker,
        }


def _absolute(text: str | os.PathLike[str]) -> Path:
    return Path(os.path.abspath(os.path.expanduser(os.fspath(text))))


def _file_root(environ: Mapping[str, str]) -> str | None:
    """Return ``[koga] root`` of ``nogat.toml``; an unusable file gives none."""
    try:
        with config_path(environ).open("rb") as handle:
            data = tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
        return None
    table = data.get("koga")
    value = table.get("root") if isinstance(table, Mapping) else None
    return value if isinstance(value, str) and value.strip() else None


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
    >>> found.source, found.detail, found.path.name
    ('option', '--root', 'koga-store-example')
    """
    source_env = os.environ if environ is None else environ
    source: RootSource
    if explicit is not None:
        path, source, detail = _absolute(explicit), "option", "--root"
    elif source_env.get(ROOT_VARIABLE, "").strip():
        path = _absolute(source_env[ROOT_VARIABLE].strip())
        source, detail = "environment", ROOT_VARIABLE
    elif (value := _file_root(source_env)) is not None:
        path, source, detail = _absolute(value.strip()), "file", "[koga] root"
    else:
        data_dir = resolve_setting("data_dir", tool="koga", environ=source_env).value
        path, source, detail = _absolute(data_dir) / "koga", "default", "data_dir"
    return StoreRoot(path, source, detail, (path / MARKER).is_file())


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
        For a conflict: ``nested_store`` or ``not_empty`` (DEV-19.20).
    store : pathlib.Path or None
        For ``nested_store``: the directory whose marker was found.
    """

    state: Literal["store", "new", "layout", "conflict"]
    reason: Literal["nested_store", "not_empty"] | None = None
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
            "created_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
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
        "downloaded_at": downloaded_at.astimezone(dt.UTC).isoformat(timespec="seconds"),
        "license": dict(license),
        "request": dict(request),
        "extra": dict(extra),
    }


def _canonical(document: Mapping[str, Any]) -> str:
    return json.dumps(document, sort_keys=True, ensure_ascii=False)


def find_version(unit: Path, name: str, request: Mapping[str, Any]) -> Path | None:
    """Return a stored version of ``name`` that the same request produced.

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
    pathlib.Path or None
        The newest such version (by its sidecar's ``downloaded_at``); ``None`` when
        no version has that request.

    Raises
    ------
    InputDataError
        ``data_error`` (``invalid_sidecar``) when a sidecar cannot be read.
    """
    wanted = _canonical(request)
    found: list[tuple[str, Path]] = []
    for sidecar in sorted((unit / "versions").glob(f"*/{name}.meta.json")):
        try:
            document = json.loads(sidecar.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise InputDataError(
                f"A sidecar of the store cannot be read: {sidecar}: {exc}",
                details={"reason": "invalid_sidecar", "path": str(sidecar)},
            ) from exc
        data = sidecar.with_name(name)
        if (
            isinstance(document, dict)
            and data.is_file()
            and _canonical(document.get("request") or {}) == wanted
        ):
            found.append((str(document.get("downloaded_at", "")), data))
    return max(found)[1] if found else None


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


def _link_current(source: Path, current: Path) -> None:
    """Point the standard path ``current`` at ``source``, replacing it atomically."""
    temporary = current.with_name(f".{current.name}.{secrets.token_hex(4)}.tmp")
    try:
        os.link(source, temporary)
        os.replace(temporary, current)
    finally:
        with contextlib.suppress(FileNotFoundError):
            temporary.unlink()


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
    version = unit / "versions" / f"{label}_{sha256[:8]}"
    target = version / name
    target_meta = version / f"{name}.meta.json"
    status: Literal["new", "unchanged"] = "unchanged"
    if not (target.is_file() and target_meta.is_file()):
        status = "new"
        staged_meta = staged.with_name(f"{name}.meta.json")
        staged_meta.write_text(
            json.dumps(dict(sidecar), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        version.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            os.link(staged, target)
        if not target_meta.exists():
            os.link(staged_meta, target_meta)
    current = unit / name
    _link_current(target, current)
    _link_current(target_meta, unit / f"{name}.meta.json")
    return Published(target, current, sha256, size_bytes, status)
