"""The CDS client reads no credentials file: Koga gives it the address and the key."""

from __future__ import annotations

import pytest

from koga.fields.fetchers import cds_client

cdsapi = pytest.importorskip("cdsapi")


def test_cds_client_uses_the_given_key_and_reads_no_credentials_file(
    monkeypatch, tmp_path
):
    home = tmp_path / "home"
    home.mkdir()
    for name in (".cdsapirc", ".ecmwfdatastoresrc"):
        rc = home / name
        rc.write_text("url: https://other.example/api\nkey: other-key\n")
        rc.chmod(0)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CDSAPI_RC", str(home / ".cdsapirc"))
    secrets = {
        "CDSAPI_URL": "https://cds.climate.copernicus.eu/api",
        "CDSAPI_KEY": "00000000-0000-0000-0000-000000000000",
    }

    client = cds_client(cdsapi, secrets)

    assert (client.url, client.key) == (secrets["CDSAPI_URL"], secrets["CDSAPI_KEY"])
    assert sorted(path.name for path in home.iterdir()) == [
        ".cdsapirc",
        ".ecmwfdatastoresrc",
    ]
