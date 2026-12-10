"""Pytest configuration and shared fixtures of Koga's tests.

Every test runs offline: the clients of the Climate Data Store (``cdsapi``) and of
Copernicus Marine (``copernicusmarine``) are replaced by fakes that record each
request and write a file of the format the provider delivers.
"""

from __future__ import annotations

import os
import sys
import types
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest

NETCDF = b"\x89HDF\r\n\x1a\n" + b"koga test field"
"""The bytes of a fetched NetCDF-4 file: its HDF5 signature and a payload."""
ZIP = b"PK\x03\x04" + b"koga test archive"
"""The bytes of a fetched ZIP archive."""
REPOSITORY = Path(__file__).resolve().parents[1]
BALTIC = REPOSITORY / "configs" / "baltic.yaml"


@pytest.fixture(autouse=True)
def _isolated_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Isolate every test from the settings and credentials of the machine.

    The variables of Koga, Nogat and the providers' credentials are removed,
    ``NOGAT_CONFIG`` names a file that does not exist and the default data directory
    is the test's, so the default store root is ``<tmp>/data/koga``.
    """
    for name in list(os.environ):
        if name.startswith(("KOGA_", "NOGAT_", "CDSAPI_", "COPERNICUSMARINE_")):
            monkeypatch.delenv(name)
    monkeypatch.setenv("NOGAT_CONFIG", str(tmp_path / "absent.toml"))
    monkeypatch.setenv("NOGAT_DATA_DIR", str(tmp_path / "data"))


@dataclass
class FakeService:
    """A fake client module: it records each call and writes ``payload``."""

    payload: bytes | Callable[[dict[str, Any]], bytes] = NETCDF
    error: BaseException | None = None
    calls: list[dict[str, Any]] = field(default_factory=list)
    clients: list[dict[str, Any]] = field(default_factory=list)

    def write(self, target: Path, call: dict[str, Any]) -> None:
        self.calls.append(call)
        if self.error is not None:
            raise self.error
        data = self.payload(call) if callable(self.payload) else self.payload
        target.write_bytes(data)


@pytest.fixture
def fake_cds(monkeypatch: pytest.MonkeyPatch) -> FakeService:
    """Replace ``cdsapi`` and set the credentials of the Climate Data Store."""
    fake = FakeService()
    module = types.ModuleType("cdsapi")

    class Client:
        def __init__(self, **kwargs: Any) -> None:
            fake.clients.append(kwargs)

        def retrieve(self, name: str, request: dict[str, Any], target: str) -> None:
            fake.write(Path(target), {"dataset": name, "request": request})

    module.Client = Client  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "cdsapi", module)
    monkeypatch.setenv("CDSAPI_URL", "https://cds.example/api")
    monkeypatch.setenv("CDSAPI_KEY", "secret-token-123")
    return fake


@pytest.fixture
def fake_cmems(monkeypatch: pytest.MonkeyPatch) -> FakeService:
    """Replace ``copernicusmarine`` and set the credentials of Copernicus Marine."""
    fake = FakeService()
    module = types.ModuleType("copernicusmarine")

    def subset(**kwargs: Any) -> None:
        target = Path(kwargs["output_directory"]) / kwargs["output_filename"]
        fake.write(target, kwargs)

    module.subset = subset  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "copernicusmarine", module)
    monkeypatch.setenv("COPERNICUSMARINE_SERVICE_USERNAME", "user")
    monkeypatch.setenv("COPERNICUSMARINE_SERVICE_PASSWORD", "secret-password-456")
    return fake
