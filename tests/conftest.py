"""Pytest configuration and shared fixtures of Koga's tests.

Every test runs offline: the client of the Climate Data Store (``cdsapi``) and the
HTTPS downloads of Copernicus Marine's bucket and of Zenodo are replaced by fakes that
record each request and deliver a file of the format the provider delivers.
"""

from __future__ import annotations

import io
import os
import sys
import types
import urllib.error
from collections.abc import Callable
from dataclasses import dataclass, field
from email.message import Message
from pathlib import Path
from typing import Any

import pytest
from szkarpawa import config_path

NETCDF = b"\x89HDF\r\n\x1a\n" + b"koga test field"
"""The bytes of a fetched NetCDF-4 file: its HDF5 signature and a payload."""
ZIP = b"PK\x03\x04" + b"koga test archive"
"""The bytes of a fetched ZIP archive."""
CDS_URL = "https://cds.example/api"
CDS_KEY = "secret-token-123"
"""What the key files of the fake Climate Data Store hold."""
REPOSITORY = Path(__file__).resolve().parents[1]
BALTIC = REPOSITORY / "configs" / "baltic.yaml"


@pytest.fixture(autouse=True)
def _isolated_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Isolate every test from the settings and credentials of the machine.

    The variables of Koga, Nogat and the CDS credentials are removed,
    ``NOGAT_CONFIG`` names a file that does not exist, the key files are looked for in
    the test's own configuration directory and the default data directory is the
    test's, so the default store root is ``<tmp>/data/koga``.
    """
    # The key files. On Windows, Tuga reads LOCALAPPDATA and platformdirs asks the
    # system unless its own variable is set: both have to name the same directory.
    homes = ("XDG_CONFIG_HOME", "LOCALAPPDATA", "WIN_PD_OVERRIDE_LOCAL_APPDATA")
    for name in homes:
        monkeypatch.setenv(name, str(tmp_path / "config"))
    for name in list(os.environ):
        if name.startswith(("KOGA_", "NOGAT_", "CDSAPI_")):
            monkeypatch.delenv(name)
    monkeypatch.setenv("NOGAT_CONFIG", str(tmp_path / "absent.toml"))
    monkeypatch.setenv("NOGAT_DATA_DIR", str(tmp_path / "data"))


def key_file(path: Path, text: str) -> Path:
    """Write a key file only its owner can read."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(0o600)
    return path


@pytest.fixture
def cds_keys() -> Path:
    """Write both fixed key files of the CDS credentials; return their directory."""
    keys = config_path({}).parent / "keys"
    key_file(keys / "koga-cdsapi-url.key", f"{CDS_URL}\n")
    key_file(keys / "koga-cdsapi-key.key", f"{CDS_KEY}\n")
    return keys


@dataclass
class FakeService:
    """A fake service: it records each call and delivers ``payload``."""

    payload: bytes | Callable[[dict[str, Any]], bytes] = NETCDF
    error: BaseException | None = None
    calls: list[dict[str, Any]] = field(default_factory=list)
    clients: list[dict[str, Any]] = field(default_factory=list)

    def data(self, call: dict[str, Any]) -> bytes:
        self.calls.append(call)
        if self.error is not None:
            raise self.error
        return self.payload(call) if callable(self.payload) else self.payload


@pytest.fixture
def fake_cds(monkeypatch: pytest.MonkeyPatch, cds_keys: Path) -> FakeService:
    """Replace ``cdsapi`` and write the credentials of the Climate Data Store."""
    fake = FakeService()
    module = types.ModuleType("cdsapi")

    class Client:
        def __init__(self, **kwargs: Any) -> None:
            fake.clients.append(kwargs)

        def retrieve(self, name: str, request: dict[str, Any], target: str) -> None:
            Path(target).write_bytes(fake.data({"dataset": name, "request": request}))

    module.Client = Client  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "cdsapi", module)
    return fake


class _Response(io.BytesIO):
    def __init__(self, data: bytes, length: int | None) -> None:
        super().__init__(data)
        self.headers = {} if length is None else {"Content-Length": str(length)}


def http_error(code: int, retry_after: str | None = None) -> urllib.error.HTTPError:
    """Return the HTTP error of a status code."""
    headers = Message()
    if retry_after is not None:
        headers["Retry-After"] = retry_after
    return urllib.error.HTTPError("https://example/x", code, "error", headers, None)


@pytest.fixture
def fake_http(monkeypatch: pytest.MonkeyPatch) -> FakeService:
    """Replace the HTTPS downloads: a ``.zip`` address gets a ZIP, any other NetCDF.

    ``payload`` may be replaced; a call is ``{"url": ...}``; the pause between tries
    is skipped.
    """
    fake = FakeService(
        payload=lambda call: (
            ZIP
            if call["url"].lower().endswith(("zip", "zip/content", "files-archive"))
            else NETCDF
        )
    )

    def open_url(url: str) -> _Response:
        data = fake.data({"url": url})
        return _Response(data, len(data))

    monkeypatch.setattr("koga.fields.fetchers._open", open_url)
    monkeypatch.setattr("koga.fields.fetchers._pause", lambda seconds: None)
    return fake
