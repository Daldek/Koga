"""``fields download``: the store, plain files, the plan and the refusals.

The providers' clients are the fakes of ``tests.conftest``: a run goes through Koga's
whole path (planning, credentials, staging, verification, publication) without the
network.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest
from szkarpawa.exceptions import SzkarpawaError

from koga.store import MARKER
from koga.tool import TOOL
from tests.conftest import BALTIC, NETCDF, ZIP

ERA5: dict[str, Any] = {
    "source": "era5",
    "bbox": [14.0, 53.5, 15.0, 54.5],
    "start": "2023-10-01",
    "end": "2023-10-31",
}


def _run(**options: Any) -> dict[str, Any]:
    return TOOL.run_command("fields download", options).to_dict()


def _error(**options: Any) -> SzkarpawaError:
    with pytest.raises(SzkarpawaError) as caught:
        TOOL.run_command("fields download", options)
    return caught.value


def test_download_into_the_store_publishes_a_version_with_its_sidecar(
    fake_cds, tmp_path
):
    root = tmp_path / "store"

    result = _run(**ERA5, root=str(root))["result"]

    (unit,) = result["units"]
    assert unit["status"] == "new"
    path = Path(unit["path"])
    assert path.read_bytes() == NETCDF
    assert path.parent.parent.name == "versions"
    assert Path(unit["current"]).read_bytes() == NETCDF
    assert (root / MARKER).is_file()
    sidecar = json.loads(Path(f"{path}.meta.json").read_text(encoding="utf-8"))
    assert sidecar["schema"] == "koga-meta/1"
    assert sidecar["sha256"] == result["files"][0]["sha256"]
    assert sidecar["request"] == unit["request"]
    assert sidecar["license"]["id"] == "CC-BY-4.0"
    assert fake_cds.calls[0]["dataset"] == "reanalysis-era5-single-levels"
    assert fake_cds.clients[0]["key"] == "secret-token-123"


def test_download_fetches_a_stored_file_only_with_force(fake_cds, tmp_path):
    root = str(tmp_path / "store")
    _run(**ERA5, root=root)

    again = _run(**ERA5, root=root)
    forced = _run(**ERA5, root=root, force=True)

    assert len(fake_cds.calls) == 2
    assert again["result"]["units"][0]["status"] == "stored"
    assert [notice["code"] for notice in again["notices"]] == ["already_stored"]
    assert forced["result"]["units"][0]["status"] == "unchanged"


def test_download_with_new_bytes_makes_a_new_current_version(fake_cds, tmp_path):
    root = str(tmp_path / "store")
    first = _run(**ERA5, root=root)["result"]["units"][0]
    fake_cds.payload = NETCDF + b" revised"

    second = _run(**ERA5, root=root, force=True)["result"]["units"][0]

    assert second["status"] == "new"
    assert second["path"] != first["path"]
    assert Path(first["path"]).read_bytes() == NETCDF
    assert Path(second["current"]).read_bytes() == NETCDF + b" revised"


def test_download_takes_the_area_of_a_domain_file(fake_cds, tmp_path):
    result = _run(
        source="era5",
        domain_file=str(BALTIC),
        start="2023-10-01",
        end="2023-10-02",
        root=str(tmp_path / "store"),
    )["result"]

    assert result["area"] == {"west": 6.5, "south": 53.0, "east": 30.5, "north": 66.0}
    assert result["domain"]["id"] == "baltic"
    sidecar = json.loads(
        Path(f"{result['units'][0]['path']}.meta.json").read_text(encoding="utf-8")
    )
    assert sidecar["extra"]["domain"]["id"] == "baltic"


def test_download_of_gtsm_keeps_the_zip_it_is_served_in(fake_cds, tmp_path):
    fake_cds.payload = ZIP

    envelope = _run(
        source="gtsm",
        start="2017-01-01",
        end="2017-01-31",
        bbox=[14.0, 53.5, 15.0, 54.5],
        root=str(tmp_path / "store"),
    )

    assert envelope["result"]["units"][0]["file"] == "koga_gtsm_2017-01.zip"
    assert [notice["code"] for notice in envelope["notices"]] == ["area_not_subset"]


def test_download_of_copernicus_marine_names_the_pinned_dataset(fake_cmems, tmp_path):
    result = _run(
        source="cmems-mdt", bbox=[14.0, 53.5, 15.0, 54.5], root=str(tmp_path / "s")
    )["result"]

    (call,) = fake_cmems.calls
    assert (call["dataset_id"], call["dataset_version"], call["dataset_part"]) == (
        "cmems_mod_bal_phy_my_static",
        "202303",
        "mdt",
    )
    assert call["password"] == "secret-password-456"
    assert result["units"][0]["status"] == "new"


def test_download_as_plain_files_writes_no_sidecar(fake_cds, tmp_path):
    out = tmp_path / "out"

    envelope = _run(**ERA5, output_dir=str(out))

    assert sorted(path.name for path in out.iterdir()) == [
        "koga_era5_w14_s53.5_e15_n54.5_2023-10.nc"
    ]
    assert envelope["result"]["files"][0]["status"] == "written"


def test_download_as_plain_files_replaces_only_with_force(fake_cds, tmp_path):
    out = str(tmp_path / "out")
    _run(**ERA5, output_dir=out)

    refused = _error(**ERA5, output_dir=out)
    replaced = _run(**ERA5, output_dir=out, force=True)

    assert (refused.code, refused.details["reason"]) == ("conflict", "output_exists")
    assert replaced["result"]["files"][0]["status"] == "replaced"
    assert len(fake_cds.calls) == 2


def test_download_refuses_plain_files_inside_a_store_before_any_request(
    fake_cds, tmp_path
):
    root = tmp_path / "store"
    _run(**ERA5, root=str(root))

    error = _error(**ERA5, output_dir=str(root / "exports"))

    assert (error.code, error.details["reason"]) == ("conflict", "output_in_store")
    assert len(fake_cds.calls) == 1


def test_download_needs_the_credentials_before_any_request(
    fake_cds, monkeypatch, tmp_path
):
    monkeypatch.delenv("CDSAPI_KEY")

    error = _error(**ERA5, root=str(tmp_path / "store"))

    assert (error.code, error.details) == (
        "forbidden",
        {"reason": "missing_credentials", "credentials": ["CDSAPI_KEY"]},
    )
    assert fake_cds.calls == []
    assert not (tmp_path / "store").exists()


def test_download_needs_its_extra(monkeypatch, tmp_path):
    monkeypatch.setitem(sys.modules, "copernicusmarine", None)

    error = _error(
        source="cmems-phy",
        bbox=[14.0, 53.5, 15.0, 54.5],
        start="2017-01-01",
        end="2017-01-01",
        root=str(tmp_path / "store"),
    )

    assert (error.code, error.details["extra"]) == ("missing_dependency", "cmems")


def test_download_reports_refused_credentials_without_the_key(fake_cds, tmp_path):
    class Refused(Exception):
        response = type("Response", (), {"status_code": 401})()

    fake_cds.error = Refused("401 for token secret-token-123")

    error = _error(**ERA5, root=str(tmp_path / "store"))

    assert (error.code, error.details["reason"]) == ("forbidden", "invalid_credentials")
    assert "secret-token-123" not in str(error)


def test_download_reports_a_failing_provider_as_unavailable(fake_cmems, tmp_path):
    fake_cmems.error = TimeoutError("read timed out")

    error = _error(
        source="cmems-wav",
        bbox=[14.0, 53.5, 15.0, 54.5],
        start="2017-01-01",
        end="2017-01-01",
        root=str(tmp_path / "store"),
    )

    assert (error.code, error.details["error"]) == (
        "source_unavailable",
        "TimeoutError",
    )


def test_download_refuses_a_file_that_is_not_what_its_name_says(fake_cds, tmp_path):
    fake_cds.payload = b"<html>maintenance</html>"
    root = tmp_path / "store"

    error = _error(**ERA5, root=str(root))

    assert (error.code, error.details["reason"]) == ("data_error", "unexpected_format")
    assert not list(root.glob("fields/**/*.nc"))


def test_check_plans_offline_with_what_the_run_needs(tmp_path):
    envelope = TOOL.check_command(
        "fields download", {**ERA5, "root": str(tmp_path / "store")}
    ).to_dict()

    plan = envelope["result"]
    assert envelope["check"] is True
    assert plan["schema"] == "koga-plan/1"
    assert plan["targets"][0]["action"] == "write"
    assert plan["units"][0]["status"] == "fetch"
    assert {entry["name"] for entry in plan["credentials"]} == {
        "CDSAPI_URL",
        "CDSAPI_KEY",
    }
    assert "credentials_missing" in [notice["code"] for notice in envelope["notices"]]
    assert not (tmp_path / "store").exists()


def test_check_shows_a_refused_root_in_a_successful_plan(tmp_path):
    (tmp_path / "kartograf-store.json").write_text("{}", encoding="utf-8")

    plan = TOOL.check_command(
        "fields download", {**ERA5, "root": str(tmp_path / "koga")}
    ).to_dict()["result"]

    assert plan["targets"] == [
        {"option": "root", "path": str(tmp_path / "koga"), "action": "conflict"}
    ]
    assert plan["root_conflict"] == {"reason": "nested_store", "store": str(tmp_path)}


def test_download_with_allowed_directories_refuses_a_default_root_outside(tmp_path):
    allowed = tmp_path / "allowed"
    allowed.mkdir()

    with pytest.raises(SzkarpawaError) as caught:
        TOOL.run_command(
            "fields download", {**ERA5, "check": True}, allowed_dirs=[allowed]
        )

    assert (caught.value.code, caught.value.details["option"]) == ("forbidden", "root")


@pytest.mark.parametrize(
    ("extra", "option"),
    [
        ({"domain_file": str(BALTIC)}, "domain_file"),
        ({"output_dir": "out", "root": "store"}, "root"),
    ],
)
def test_download_refuses_two_exclusive_options(extra, option):
    error = _error(**ERA5, **extra)

    assert (error.code, error.details["reason"]) == ("validation_error", "one_of")
    assert option in error.details["given"]
