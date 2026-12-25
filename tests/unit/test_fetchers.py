"""The CDS client looks for no credentials: Koga gives it the address and the key."""

from __future__ import annotations

import pytest

from koga.fields.fetchers import cds_client

cdsapi = pytest.importorskip("cdsapi")


def test_cds_client_uses_the_given_key_and_no_file_or_variable_of_its_own(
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
    for prefix in ("CDSAPI", "ECMWF_DATASTORES"):
        monkeypatch.setenv(f"{prefix}_URL", "https://other.example/api")
        monkeypatch.setenv(f"{prefix}_KEY", "other-key")
    secrets = {
        "CDSAPI_URL": "https://cds.climate.copernicus.eu/api",
        "CDSAPI_KEY": "00000000-0000-0000-0000-000000000000",
    }

    client = cds_client(cdsapi, secrets)

    given = (secrets["CDSAPI_URL"], secrets["CDSAPI_KEY"])
    assert (client.url, client.key) == given
    assert (client.client.url, client.client.key) == given
    assert sorted(path.name for path in home.iterdir()) == [
        ".cdsapirc",
        ".ecmwfdatastoresrc",
    ]
