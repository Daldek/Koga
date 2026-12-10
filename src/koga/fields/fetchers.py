"""Fetch a unit with its provider's client and the user's credentials.

Two services, each an extra of Koga (Nogat DEV-6.5):

* ``cds``: the Copernicus Climate Data Store through ``cdsapi`` (Apache-2.0), with
  ``CDSAPI_URL`` and ``CDSAPI_KEY`` (the personal access token of the user's CDS
  profile, ``https://cds.climate.copernicus.eu/api``); the user must have accepted
  each dataset's licence in that profile;
* ``cmems``: the Copernicus Marine Service through its toolbox ``copernicusmarine``
  (EUPL-1.2), with ``COPERNICUSMARINE_SERVICE_USERNAME`` and
  ``COPERNICUSMARINE_SERVICE_PASSWORD``.

Credentials come from the environment only (Nogat DEV-18.4) and are passed to the
client explicitly, so neither ``~/.cdsapirc`` nor the toolbox's credentials file is
read; they are never logged or put in an error. A missing extra is
``missing_dependency``, missing credentials ``forbidden`` (``missing_credentials``),
both before any request. A fetched file is checked to be what its name says (NetCDF
or ZIP) before it is published.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import sys
from collections.abc import Mapping
from pathlib import Path
from types import ModuleType
from typing import Any, Final

from szkarpawa.exceptions import InputDataError, MissingDependencyError, SzkarpawaError

from koga.fields.planning import Unit

__all__ = [
    "CREDENTIALS",
    "EXTRAS",
    "credentials_report",
    "dependency_report",
    "fetch",
    "require_credentials",
    "require_dependency",
    "verify_container",
]

CREDENTIALS: Final[Mapping[str, tuple[str, ...]]] = {
    "cds": ("CDSAPI_URL", "CDSAPI_KEY"),
    "cmems": ("COPERNICUSMARINE_SERVICE_USERNAME", "COPERNICUSMARINE_SERVICE_PASSWORD"),
}
"""The environment variables of each service's credentials (Nogat DEV-18.4)."""
EXTRAS: Final[Mapping[str, tuple[str, str]]] = {
    "cds": ("cds", "cdsapi"),
    "cmems": ("cmems", "copernicusmarine"),
}
"""Each service's extra of Koga and the module it brings."""
_INSTALL: Final = (
    'uv tool install "koga[{extra}] @ git+https://github.com/Daldek/Koga.git"'
)
_HINTS: Final[Mapping[str, str]] = {
    "cds": (
        "Set CDSAPI_URL=https://cds.climate.copernicus.eu/api and CDSAPI_KEY to the "
        "personal access token of your CDS profile."
    ),
    "cmems": (
        "Set COPERNICUSMARINE_SERVICE_USERNAME and COPERNICUSMARINE_SERVICE_PASSWORD "
        "to your Copernicus Marine account."
    ),
}
_MAGIC: Final[Mapping[str, tuple[bytes, ...]]] = {
    ".nc": (b"CDF\x01", b"CDF\x02", b"CDF\x05", b"\x89HDF\r\n\x1a\n"),
    ".zip": (b"PK\x03\x04",),
}
_ERROR_CHARS: Final = 300
_CMEMS_AUTH: Final = frozenset({"InvalidUsernameOrPassword", "CredentialsCannotBeNone"})
_CMEMS_CHANGED: Final = frozenset(
    {
        "DatasetNotFound",
        "DatasetVersionNotFound",
        "DatasetVersionPartNotFound",
        "ProductNotFound",
        "VariableDoesNotExistInTheDataset",
    }
)


def install_command(service: str) -> str:
    """Return the command that installs a service's extra.

    Parameters
    ----------
    service : str
        ``cds`` or ``cmems``.

    Returns
    -------
    str
        A ``uv tool install`` line.
    """
    return _INSTALL.format(extra=EXTRAS[service][0])


def credentials_report(
    service: str, environ: Mapping[str, str] | None = None
) -> list[dict[str, Any]]:
    """Return each credential variable of a service and whether it is set.

    Parameters
    ----------
    service : str
        ``cds`` or ``cmems``.
    environ : Mapping, optional
        The environment; ``os.environ`` by default.

    Returns
    -------
    list of dict
        ``{"name", "present"}``; never a value.
    """
    source = os.environ if environ is None else environ
    return [
        {"name": name, "present": bool(source.get(name, "").strip())}
        for name in CREDENTIALS[service]
    ]


def require_credentials(
    service: str, environ: Mapping[str, str] | None = None
) -> dict[str, str]:
    """Return a service's credentials from the environment.

    Parameters
    ----------
    service : str
        ``cds`` or ``cmems``.
    environ : Mapping, optional
        The environment; ``os.environ`` by default.

    Returns
    -------
    dict
        The value of each variable of :data:`CREDENTIALS`.

    Raises
    ------
    SzkarpawaError
        ``forbidden`` (``missing_credentials``) naming the variables that are not
        set.
    """
    source = os.environ if environ is None else environ
    missing = [
        entry["name"]
        for entry in credentials_report(service, source)
        if not entry["present"]
    ]
    if missing:
        raise SzkarpawaError(
            f"The download needs the credentials {', '.join(missing)}, which are not "
            "set in the environment",
            code="forbidden",
            details={"reason": "missing_credentials", "credentials": missing},
            hint=_HINTS[service],
        )
    return {name: source[name].strip() for name in CREDENTIALS[service]}


def _installed(package: str) -> bool:
    """Whether ``package`` can be imported, without importing it."""
    if sys.modules.get(package) is not None:
        return True
    try:
        return importlib.util.find_spec(package) is not None
    except (ImportError, ValueError):
        return False


def dependency_report(service: str) -> dict[str, Any]:
    """Return a service's extra, its module and whether it is installed.

    Parameters
    ----------
    service : str
        ``cds`` or ``cmems``.

    Returns
    -------
    dict
        ``{"extra", "package", "installed", "install"}``.
    """
    extra, package = EXTRAS[service]
    return {
        "extra": extra,
        "package": package,
        "installed": _installed(package),
        "install": install_command(service),
    }


def require_dependency(service: str) -> ModuleType:
    """Import a service's client.

    Parameters
    ----------
    service : str
        ``cds`` or ``cmems``.

    Returns
    -------
    module
        ``cdsapi`` or ``copernicusmarine``.

    Raises
    ------
    MissingDependencyError
        ``missing_dependency`` naming the extra and its install command.
    """
    extra, package = EXTRAS[service]
    try:
        return importlib.import_module(package)
    except ImportError as exc:
        raise MissingDependencyError(
            f"The download needs {package}, the extra {extra} of Koga",
            details={"extra": extra, "package": package},
            hint=f"Install it: {install_command(service)}",
        ) from exc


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
    service = (
        "Climate Data Store" if unit.source.service == "cds" else "Copernicus Marine"
    )
    hints = {
        "invalid_credentials": _HINTS[unit.source.service],
        "access_refused": (
            "Accept the dataset's licence in your CDS profile and check CDSAPI_KEY."
        ),
        "dataset_changed": "The provider changed the dataset: update Koga.",
        "outside_extent": "Give an area that overlaps the source's grid.",
    }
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
        client = cdsapi.Client(
            url=secrets["CDSAPI_URL"],
            key=secrets["CDSAPI_KEY"],
            quiet=True,
            progress=False,
            timeout=60,
            retry_max=5,
            sleep_max=60,
        )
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


def _fetch_cmems(unit: Unit, target: Path, secrets: Mapping[str, str]) -> None:
    copernicusmarine = require_dependency("cmems")
    try:
        copernicusmarine.subset(
            **unit.request["parameters"],
            username=secrets["COPERNICUSMARINE_SERVICE_USERNAME"],
            password=secrets["COPERNICUSMARINE_SERVICE_PASSWORD"],
            output_directory=str(target.parent),
            output_filename=target.name,
            overwrite=True,
            disable_progress_bar=True,
        )
    except Exception as exc:
        name = type(exc).__name__
        if name in _CMEMS_AUTH:
            raise _failure(
                unit, exc, secrets, code="forbidden", reason="invalid_credentials"
            ) from exc
        if name == "CoordinatesOutOfDatasetBounds":
            raise _failure(
                unit, exc, secrets, code="no_data", reason="outside_extent"
            ) from exc
        if name in _CMEMS_CHANGED:
            raise _failure(unit, exc, secrets, reason="dataset_changed") from exc
        raise _failure(unit, exc, secrets) from exc


def fetch(unit: Unit, target: Path, secrets: Mapping[str, str]) -> None:
    """Fetch one unit into ``target`` with its service's client.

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
        ``missing_dependency`` when the service's extra is not installed.
    SzkarpawaError
        ``forbidden`` (``invalid_credentials``, ``access_refused``), ``no_data``
        (``outside_extent``) or ``source_unavailable`` (``request_failed``,
        ``dataset_changed``) when the service fails; ``details.error`` names the
        client's exception.
    """
    if unit.source.service == "cds":
        _fetch_cds(unit, target, secrets)
    else:
        _fetch_cmems(unit, target, secrets)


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
