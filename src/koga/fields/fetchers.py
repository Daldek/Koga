"""Fetch a unit from its service.

Three services (ADR-001, decisions 6, 9 and 10):

* ``cds``: the Copernicus Climate Data Store through ``cdsapi`` (Apache-2.0, the extra
  ``cds``), with the credentials ``CDSAPI_URL`` and ``CDSAPI_KEY`` (the personal access
  token of the user's CDS profile); the user must have accepted each dataset's licence
  there;
* ``s3``: Copernicus Marine's public bucket, its native files read anonymously over
  HTTPS, as Obserwator reads its in situ files;
* ``zenodo``: the open files of a Zenodo record over HTTPS.

Credentials come from key files only (:func:`szkarpawa.credential`, Nogat DEV-18.4):
they are passed to ``cdsapi`` explicitly, so it reads neither its variables nor
``~/.cdsapirc`` (or the datastores client's ``~/.ecmwfdatastoresrc``), and they are
never logged or put in an error. A missing extra is ``missing_dependency``, missing
credentials ``forbidden`` (``missing_credentials``), both before any request. The HTTPS
downloads introduce Koga and have a timeout; :mod:`koga.nogat_http` says which answer is
asked for again, after what pause and how often (Nogat DAT-9.3); a file shorter
than its ``Content-Length`` is refused, and a fetched file is checked to be what its
name says (NetCDF or ZIP) before it is published.
"""

from __future__ import annotations

import importlib
import importlib.util
import itertools
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from pathlib import Path
from types import ModuleType
from typing import Any, Final, Protocol, Self

from szkarpawa import (
    InputDataError,
    MissingDependencyError,
    SzkarpawaError,
    config_path,
    credential,
)

from koga import __version__
from koga._install import install_command as extra_command
from koga.fields.planning import Unit
from koga.nogat_http import pause_before_retry, user_agent

__all__ = [
    "CREDENTIALS",
    "EXTRAS",
    "cds_client",
    "credentials_report",
    "dependency_report",
    "fetch",
    "require_credentials",
    "require_dependency",
    "verify_container",
]

CREDENTIALS: Final[Mapping[str, tuple[str, ...]]] = {
    "cds": ("CDSAPI_URL", "CDSAPI_KEY"),
}
"""The credentials of each service (DEV-18.4), which :func:`szkarpawa.credential`
reads; the public bucket of Copernicus Marine and Zenodo need none."""
EXTRAS: Final[Mapping[str, tuple[str, str]]] = {"cds": ("cds", "cdsapi")}
"""Each service's extra of Koga and the module it brings; the others need none."""
_MAGIC: Final[Mapping[str, tuple[bytes, ...]]] = {
    ".nc": (b"CDF\x01", b"CDF\x02", b"CDF\x05", b"\x89HDF\r\n\x1a\n"),
    ".zip": (b"PK\x03\x04",),
}
_ERROR_CHARS: Final = 300
_TIMEOUT_S: Final = 60
_ADDRESS: Final = "https://github.com/Daldek/Koga"
"""Where a provider finds whom to write to (DAT-9.3)."""
_CHUNK: Final = 1 << 20
_SERVICES: Final[Mapping[str, str]] = {
    "cds": "Climate Data Store",
    "s3": "Copernicus Marine bucket",
    "zenodo": "Zenodo",
}


class _Response(Protocol):
    """What the downloads read of an HTTP response."""

    headers: Mapping[str, str]

    def read(self, size: int = -1) -> bytes: ...  # pragma: no cover - a protocol

    def __enter__(self) -> Self: ...  # pragma: no cover - a protocol

    def __exit__(self, *args: object) -> None: ...  # pragma: no cover - a protocol


def _open(url: str) -> _Response:
    """Open ``url`` for reading (the tests replace it)."""
    agent = user_agent("koga", __version__, _ADDRESS)
    request = urllib.request.Request(url, headers={"User-Agent": agent})
    response: _Response = urllib.request.urlopen(request, timeout=_TIMEOUT_S)
    return response


_pause: Callable[[float], None] = time.sleep
"""Waits between tries (the tests replace it)."""


def install_command(service: str) -> str:
    """Return the command that installs a service's extra.

    Parameters
    ----------
    service : str
        A service with an extra (``cds``).

    Returns
    -------
    str
        A ``uv tool install`` line of the version that runs, ``uv sync`` in a checkout.
    """
    return extra_command(EXTRAS[service][0])


def _key_files(name: str) -> list[str]:
    """Return the two places a credential is read from, in order (DEV-18.6)."""
    return [f"keys/koga-{name.lower().replace('_', '-')}.key", f"{name}_FILE"]


def _cds_hint() -> str:
    """Return where the credentials of the Climate Data Store belong."""
    keys = config_path({}).parent / "keys"  # NOGAT_CONFIG does not move the keys
    return (
        "Keep https://cds.climate.copernicus.eu/api in koga-cdsapi-url.key and the "
        "personal access token of your CDS profile in koga-cdsapi-key.key, both in "
        f"{keys} with mode 600, or name other files in CDSAPI_URL_FILE and "
        "CDSAPI_KEY_FILE."
    )


def credentials_report(service: str) -> list[dict[str, Any]]:
    """Return each credential of a service, whether it is there and its files.

    Parameters
    ----------
    service : str
        ``cds``, ``s3`` or ``zenodo``.

    Returns
    -------
    list of dict
        ``{"name", "present", "files"}``, never a value; ``files`` are the two places
        it is read from, in order; empty for a service without credentials.

    Raises
    ------
    SzkarpawaError
        A credential in the environment or a key file that cannot be used
        (:func:`szkarpawa.credential`).
    """
    return [
        {
            "name": name,
            "present": credential("koga", name) is not None,
            "files": _key_files(name),
        }
        for name in CREDENTIALS.get(service, ())
    ]


def require_credentials(service: str) -> dict[str, str]:
    """Return a service's credentials from their key files.

    Parameters
    ----------
    service : str
        ``cds``, ``s3`` or ``zenodo``.

    Returns
    -------
    dict
        The value of each credential of :data:`CREDENTIALS`; empty for a service
        without credentials.

    Raises
    ------
    SzkarpawaError
        ``forbidden`` (``missing_credentials``) naming the credentials without a key
        file; a credential in the environment or a key file that cannot be used
        (:func:`szkarpawa.credential`).
    """
    found: dict[str, str] = {}
    missing: list[str] = []
    for name in CREDENTIALS.get(service, ()):
        value = credential("koga", name)
        if value is None:
            missing.append(name)
        else:
            found[name] = value
    if missing:
        raise SzkarpawaError(
            f"The download needs the credentials {', '.join(missing)}, which have no "
            "key file",
            code="forbidden",
            details={"reason": "missing_credentials", "credentials": missing},
            hint=_cds_hint(),
        )
    return found


def _installed(package: str) -> bool:
    """Whether ``package`` can be imported, without importing it."""
    if sys.modules.get(package) is not None:
        return True
    try:
        return importlib.util.find_spec(package) is not None
    except (ImportError, ValueError):
        return False


def dependency_report(service: str) -> dict[str, Any] | None:
    """Return a service's extra, its module and whether it is installed.

    Parameters
    ----------
    service : str
        ``cds``, ``s3`` or ``zenodo``.

    Returns
    -------
    dict or None
        ``{"extra", "package", "installed", "install"}``; ``None`` for a service that
        needs no extra.
    """
    if service not in EXTRAS:
        return None
    extra, package = EXTRAS[service]
    return {
        "extra": extra,
        "package": package,
        "installed": _installed(package),
        "install": install_command(service),
    }


def require_dependency(service: str) -> ModuleType | None:
    """Import a service's client.

    Parameters
    ----------
    service : str
        ``cds``, ``s3`` or ``zenodo``.

    Returns
    -------
    module or None
        ``cdsapi``; ``None`` for a service that needs no extra.

    Raises
    ------
    MissingDependencyError
        ``missing_dependency`` naming the extra and its install command.
    """
    if service not in EXTRAS:
        return None
    extra, package = EXTRAS[service]
    try:
        return importlib.import_module(package)
    except ImportError as exc:
        raise MissingDependencyError(
            f"The download needs {package}, the extra {extra} of Koga",
            details={"extra": extra, "package": package},
            hint=f"Install it: {install_command(service)}",
        ) from exc


def cds_client(cdsapi: ModuleType, secrets: Mapping[str, str]) -> Any:
    """Return a CDS client of the given credentials, which looks for no others.

    ``cdsapi`` reads ``CDSAPI_URL``, ``CDSAPI_KEY`` and ``~/.cdsapirc`` (or the file
    ``CDSAPI_RC`` names) only when the address or the key is not given, and writes no
    file; both are always given here.

    Parameters
    ----------
    cdsapi : module
        The ``cdsapi`` module.
    secrets : Mapping
        ``CDSAPI_URL`` and ``CDSAPI_KEY``.

    Returns
    -------
    object
        The client (``cdsapi.Client`` or its datastores successor).
    """
    return cdsapi.Client(
        url=secrets["CDSAPI_URL"],
        key=secrets["CDSAPI_KEY"],
        verify=True,
        quiet=True,
        progress=False,
        timeout=_TIMEOUT_S,
        retry_max=5,
        sleep_max=60,
    )


def _scrubbed(exc: BaseException, secrets: Mapping[str, str]) -> str:
    text = f"{type(exc).__name__}: {exc}"
    for value in secrets.values():
        if value:
            text = text.replace(value, "[redacted]")
    return text if len(text) <= _ERROR_CHARS else text[:_ERROR_CHARS] + "..."


def _failure(
    unit: Unit,
    exc: BaseException,
    secrets: Mapping[str, str],
    *,
    code: str = "source_unavailable",
    reason: str = "request_failed",
) -> SzkarpawaError:
    hints = {
        "invalid_credentials": _cds_hint(),
        "access_refused": (
            "Accept the dataset's licence in your CDS profile and check the token in "
            "the key file of CDSAPI_KEY."
            if unit.source.service == "cds"
            else "The provider refused the file: check its address in the request."
        ),
        "missing_file": "The provider has no such file: check the period (a gap?).",
    }
    service = _SERVICES[unit.source.service]
    return SzkarpawaError(
        f"The {service} did not deliver {unit.name}: {_scrubbed(exc, secrets)}",
        code=code,  # type: ignore[arg-type]
        details={
            "reason": reason,
            "source": unit.source.id,
            "unit": unit.label,
            "error": type(exc).__name__,
        },
        hint=hints.get(reason, "Try again later; the request may be retried as is."),
    )


def _fetch_cds(unit: Unit, target: Path, secrets: Mapping[str, str]) -> None:
    cdsapi = require_dependency("cds")
    try:
        client = cds_client(cdsapi, secrets)  # type: ignore[arg-type]
        client.retrieve(
            unit.request["dataset"], dict(unit.request["parameters"]), str(target)
        )
    except Exception as exc:
        status = getattr(getattr(exc, "response", None), "status_code", None)
        if status == 401:
            raise _failure(
                unit, exc, secrets, code="forbidden", reason="invalid_credentials"
            ) from exc
        if status == 403:
            raise _failure(
                unit, exc, secrets, code="forbidden", reason="access_refused"
            ) from exc
        raise _failure(unit, exc, secrets) from exc


def _copy(response: _Response, target: Path) -> int:
    written = 0
    with target.open("wb") as handle:
        while chunk := response.read(_CHUNK):
            handle.write(chunk)
            written += len(chunk)
    return written


def _fetch_https(unit: Unit, target: Path) -> None:
    """Download a whole file over HTTPS, again after a passing failure."""
    if unit.url is None:
        raise ValueError(f"{unit.name} has no address")
    for attempt in itertools.count(1):
        try:
            with _open(unit.url) as response:
                written = _copy(response, target)
                expected = response.headers.get("Content-Length")
            if expected is not None and written != int(expected):
                raise InputDataError(
                    f"{unit.name} ended after {written} of {expected} bytes",
                    details={
                        "reason": "truncated",
                        "path": str(target),
                        "size_bytes": written,
                        "expected_bytes": int(expected),
                    },
                    hint="Run the download again.",
                )
            return
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                raise _failure(
                    unit, exc, {}, code="no_data", reason="missing_file"
                ) from exc
            if exc.code in (401, 403):
                raise _failure(
                    unit, exc, {}, code="forbidden", reason="access_refused"
                ) from exc
            pause = pause_before_retry(attempt, exc.code, exc.headers["Retry-After"])
            if pause is None:
                raise _failure(unit, exc, {}) from exc
        except OSError as exc:  # no answer: also URLError and TimeoutError
            pause = pause_before_retry(attempt, None)
            if pause is None:
                raise _failure(unit, exc, {}) from exc
        _pause(pause)


def fetch(unit: Unit, target: Path, secrets: Mapping[str, str]) -> None:
    """Fetch one unit into ``target`` from its service.

    Parameters
    ----------
    unit : Unit
        The unit.
    target : pathlib.Path
        The file to write, in a staging directory; its name is the unit's.
    secrets : Mapping
        The service's credentials (:func:`require_credentials`).

    Raises
    ------
    MissingDependencyError
        ``missing_dependency`` when the extra ``cds`` is not installed.
    InputDataError
        ``data_error`` (``truncated``) for a file shorter than announced.
    SzkarpawaError
        ``forbidden`` (``invalid_credentials``, ``access_refused``), ``no_data``
        (``missing_file``) or ``source_unavailable`` (``request_failed``) when the
        service fails; ``details.error`` names the exception.
    """
    if unit.source.service == "cds":
        _fetch_cds(unit, target, secrets)
    else:
        _fetch_https(unit, target)


def verify_container(path: Path, extension: str) -> None:
    """Check that a fetched file is what its extension says: NetCDF or ZIP.

    Parameters
    ----------
    path : pathlib.Path
        The fetched file.
    extension : str
        ``.nc`` or ``.zip``.

    Raises
    ------
    InputDataError
        ``data_error``: no file (``missing_file``), an empty one (``empty_file``) or
        another format (``unexpected_format``, with ``expected``).
    """
    if not path.is_file():
        raise InputDataError(
            f"The client reported no error but wrote no file {path.name}",
            details={"reason": "missing_file", "path": str(path)},
        )
    with path.open("rb") as handle:
        head = handle.read(8)
    if not head:
        raise InputDataError(
            f"The fetched file {path.name} is empty",
            details={"reason": "empty_file", "path": str(path)},
        )
    if not any(head.startswith(magic) for magic in _MAGIC[extension]):
        expected = "NetCDF" if extension == ".nc" else "ZIP"
        raise InputDataError(
            f"The fetched file {path.name} is not {expected}",
            details={
                "reason": "unexpected_format",
                "path": str(path),
                "expected": expected,
            },
            hint="The provider changed what it delivers: report it with the request.",
        )
