"""Koga's store and requests by Nogat's data model (DAT-3.1, DAT-7.2, DAT §8, §9)."""

from __future__ import annotations

import datetime as dt
import json
import shutil
from pathlib import Path
from typing import Any

import pytest
from szkarpawa import ConflictError, SzkarpawaError
from szkarpawa.schemas import vocabulary

from koga import __version__
from koga.fields import fetchers
from koga.fields.sources import SOURCES, credit_lines
from koga.provenance import PROVENANCE_FILE, add_entry
from koga.store import MARKER, REPLICA, sha256_file
from koga.tool import TOOL
from tests.conftest import NETCDF, http_error

ERA5: dict[str, Any] = {
    "product": "era5",
    "bbox": [14.0, 53.5, 15.0, 54.5],
    "start": "2023-10-01",
    "end": "2023-10-31",
}
PHY: dict[str, Any] = {
    "product": "cmems-phy",
    "start": "2017-01-01",
    "end": "2017-01-02",
}
CMEMS = (
    "Generated using E.U. Copernicus Marine Service Information; "
    "https://doi.org/10.48670/moi-00013"
)


def _download(root: Path, **options: Any) -> dict[str, Any]:
    call = {**ERA5, "root": str(root), **options}
    return TOOL.run_command("fields download", call).to_dict()


def _versions(root: Path, **options: Any) -> dict[str, Any]:
    call = {"root": str(root), **options}
    return TOOL.run_command("store versions", call).to_dict()


def _refused(command: str, **options: Any) -> SzkarpawaError:
    with pytest.raises(SzkarpawaError) as caught:
        TOOL.run_command(command, options)
    return caught.value


@pytest.fixture
def two(fake_cds, tmp_path) -> tuple[Path, dict[str, Any], dict[str, Any]]:
    """A store with two versions of one file: its root and the unit of each run."""
    root = tmp_path / "store"
    first = _download(root)["result"]["units"][0]
    fake_cds.payload = NETCDF + b"corrected"
    second = _download(root, force=True)["result"]["units"][0]
    return root, first, second


class TestTheSidecar:
    def test_it_has_the_lines_the_label_and_a_moment_in_utc(self, fake_cds, tmp_path):
        envelope = _download(tmp_path / "store")

        [unit] = envelope["result"]["units"]
        sidecar = json.loads(Path(f"{unit['path']}.meta.json").read_text("utf-8"))
        assert sidecar["extra"]["version"] == {
            "label": "2023-10",
            "label_source": "request",
        }
        assert "label" not in sidecar["extra"]
        assert sidecar["downloaded_at"].endswith("Z")
        assert dt.datetime.fromisoformat(sidecar["downloaded_at"]).tzinfo is not None
        assert sidecar["attribution"] == envelope["attribution"]
        assert len(sidecar["attribution"]) == 2

    def test_no_field_has_a_name_the_data_model_replaced(self, fake_cds, tmp_path):
        envelope = _download(tmp_path / "store")

        [unit] = envelope["result"]["units"]
        sidecar = json.loads(Path(f"{unit['path']}.meta.json").read_text("utf-8"))
        old = {name for item in vocabulary()["data_fields"] for name in item["old"]}
        assert not old & (set(sidecar) | set(sidecar["extra"]) | set(unit))


class TestTheLines:
    def test_era5_is_credited_as_nogat_writes_it(self):
        [programme, dataset] = credit_lines(
            SOURCES["era5"].credits, [dt.date(2026, 12, 10)]
        )

        assert programme == (
            "Contains modified Copernicus Climate Change Service information 2026. "
            "Neither the European Commission nor ECMWF is responsible for any use that "
            "may be made of the Copernicus information or data it contains"
        )
        assert dataset == (
            "Źródło danych: Hersbach, H., Bell, B., Berrisford, P., Biavati, G., "
            "Horányi, A., Muñoz Sabater, J., Nicolas, J., Peubey, C., Radu, R., Rozum, "
            "I., Schepers, D., Simmons, A., Soci, C., Dee, D., Thépaut, J-N. (2023): "
            "ERA5 hourly data on single levels from 1940 to present. Copernicus "
            "Climate Change Service (C3S) Climate Data Store (CDS), DOI: "
            "10.24381/cds.adbb2d47 (Accessed on 10-DEC-2026), licencja CC BY 4.0 "
            "(https://creativecommons.org/licenses/by/4.0/)"
        )

    def test_a_result_has_each_line_once_for_all_its_files(self, fake_http, tmp_path):
        envelope = _download(tmp_path / "store", **PHY, bbox=None)

        assert len(envelope["result"]["units"]) == 2
        assert envelope["attribution"] == [CMEMS]

    def test_stored_files_keep_the_day_of_their_download(self, fake_cds, tmp_path):
        root = tmp_path / "store"
        [unit] = _download(root)["result"]["units"]
        sidecar = Path(f"{unit['path']}.meta.json")
        document = json.loads(sidecar.read_text("utf-8"))
        document["downloaded_at"] = "2025-03-09T23:59:59Z"
        sidecar.write_text(json.dumps(document), encoding="utf-8")

        envelope = _download(root)

        assert envelope["result"]["units"][0]["status"] == "stored"
        assert "(Accessed on 09-MAR-2025)" in envelope["attribution"][1]

    def test_plain_files_have_the_lines_too(self, fake_http, tmp_path):
        options = {**PHY, "output_dir": str(tmp_path / "out")}

        envelope = TOOL.run_command("fields download", options).to_dict()

        assert envelope["attribution"] == [CMEMS]


class TestPlainFiles:
    @staticmethod
    def _plain(out: Path, **options: Any) -> dict[str, Any]:
        call = {"output_dir": str(out), **options}
        return TOOL.run_command("fields download", call).to_dict()

    def test_each_has_its_origin_beside_it(self, fake_http, tmp_path):
        out = tmp_path / "out"

        envelope = self._plain(out, **PHY)

        document = json.loads((out / PROVENANCE_FILE).read_text("utf-8"))
        names = [unit["file"] for unit in envelope["result"]["units"]]
        assert document["schema"] == "nogat-provenance/1"
        assert sorted(document["files"]) == sorted(names)
        block = document["files"][names[0]]
        [origin] = block["inputs"]
        assert block["producer"] == {"tool": "koga", "version": __version__}
        assert block["attribution"] == [CMEMS]
        assert (origin["provider"], origin["dataset"]) == (
            "CMEMS",
            "eu.cmems.bal_phy_reanalysis_daily",
        )
        assert origin["sha256"] == sha256_file(out / names[0])[0]
        assert origin["downloaded_at"].endswith("Z")
        written = [Path(item["path"]).name for item in envelope["result"]["files"]]
        assert written == [*names, PROVENANCE_FILE]

    def test_the_entries_of_other_files_stay(self, fake_http, fake_cds, tmp_path):
        out = tmp_path / "out"
        out.mkdir()
        block = {"producer": {"tool": "oceanolog", "version": "0.5.0"}, "inputs": []}
        document = {"schema": "nogat-provenance/1", "files": {"msl.csv": block}}
        (out / PROVENANCE_FILE).write_text(json.dumps(document), encoding="utf-8")

        self._plain(out, **ERA5)
        self._plain(out, **PHY)

        files = json.loads((out / PROVENANCE_FILE).read_text("utf-8"))["files"]
        assert files["msl.csv"] == block
        assert len(files) == 4

    @pytest.mark.parametrize("force", [False, True])
    def test_a_file_of_another_kind_is_a_conflict_before_any_request(
        self, fake_http, tmp_path, force
    ):
        (tmp_path / PROVENANCE_FILE).write_text("[]", encoding="utf-8")
        call = {**PHY, "output_dir": str(tmp_path), "force": force}

        error = _refused("fields download", **call)
        plan = TOOL.check_command("fields download", call).to_dict()["result"]

        assert (error.code, error.details["reason"]) == ("conflict", "output_exists")
        assert error.details["paths"] == [str(tmp_path / PROVENANCE_FILE)]
        assert "--force does not" in error.hint
        assert plan["targets"][-1]["action"] == "conflict"
        assert fake_http.calls == []
        assert (tmp_path / PROVENANCE_FILE).read_text("utf-8") == "[]"

    def test_a_file_that_came_during_the_download_is_not_replaced(self, tmp_path):
        path = tmp_path / PROVENANCE_FILE
        path.write_text('{"schema": "other/1"}', encoding="utf-8")

        with pytest.raises(ConflictError):
            add_entry(path, "a.nc", {"inputs": []})

        assert path.read_text("utf-8") == '{"schema": "other/1"}'


class TestTheCurrentVersion:
    def test_the_command_names_the_one_downloaded_last(self, two):
        root, _first, second = two

        envelope = _versions(root)

        [version] = envelope["result"]["versions"]
        path = root / version["version"] / version["file"]
        assert str(path) == second["path"]
        assert str(root / version["slot"]) == second["current"]
        assert (version["provider"], version["link"]) == ("C3S", "ok")
        assert envelope["result"]["replica"] is False
        assert envelope.get("notices", []) == []

    def test_a_field_is_asked_for_by_its_name(self, two):
        root = two[0]

        assert _versions(root, product="gtsm")["result"]["versions"] == []
        assert len(_versions(root, product="era5")["result"]["versions"]) == 1

    def test_a_stale_link_is_told_and_the_next_download_mends_it(self, two):
        root, first, second = two
        for ending in ("", ".meta.json"):
            link = Path(second["current"] + ending)
            link.unlink()
            link.hardlink_to(first["path"] + ending)

        envelope = _versions(root)
        _download(root)

        [version] = envelope["result"]["versions"]
        assert version["link"] == "stale"
        assert (root / version["version"]).name in second["path"]
        assert [item["code"] for item in envelope["notices"]] == ["link_not_current"]
        assert _versions(root)["result"]["versions"][0]["link"] == "ok"
        assert Path(second["current"]).samefile(second["path"])

    @pytest.mark.parametrize("break_it", ["gone", "cut"])
    def test_a_broken_one_is_an_error_and_never_the_one_before(self, two, break_it):
        root, _first, second = two
        Path(second["path"]).unlink()
        if break_it == "cut":
            Path(second["path"]).write_bytes(NETCDF)

        for command, options in (
            ("store versions", {}),
            ("fields download", ERA5),
            ("fields download", {**ERA5, "check": True}),
        ):
            error = _refused(command, root=str(root), **options)
            assert (error.code, error.details["reason"]) == (
                "data_error",
                "broken_version",
            )
            assert error.details["path"] == second["path"]

    def test_force_mends_a_broken_one(self, two):
        root, _first, second = two
        Path(second["path"]).write_bytes(b"cut")

        [unit] = _download(root, force=True)["result"]["units"]

        assert unit["path"] == second["path"]
        assert Path(unit["path"]).read_bytes() == NETCDF + b"corrected"
        assert _versions(root)["result"]["versions"][0]["link"] == "ok"

    def test_a_directory_that_is_no_store_is_an_error(self, tmp_path):
        (tmp_path / "files").mkdir()

        error = _refused("store versions", root=str(tmp_path / "files"))

        assert (error.code, error.details["reason"]) == (
            "store_unavailable",
            "no_marker",
        )


class TestAReplica:
    @pytest.fixture
    def replica(self, two, tmp_path) -> Path:
        """A copy of the store without its hard links, marked as one."""
        copy = tmp_path / "copy"
        shutil.copytree(two[0], copy)
        (copy / REPLICA).write_text("{}\n", encoding="utf-8")
        return copy

    def test_it_is_read(self, replica):
        result = _versions(replica)["result"]

        assert result["replica"] is True
        assert [item["link"] for item in result["versions"]] == ["ok"]

    @pytest.mark.parametrize(
        ("command", "options"),
        [
            ("fields download", ERA5),
            ("fields download", {**ERA5, "force": True}),
            ("store init", {}),
        ],
        ids=["download", "force", "init"],
    )
    def test_every_command_that_writes_refuses_it(
        self, replica, fake_cds, command, options
    ):
        before = sorted(replica.rglob("*"))
        calls = len(fake_cds.calls)

        error = _refused(command, root=str(replica), **options)
        plan = TOOL.check_command(command, {**options, "root": str(replica)}).to_dict()

        assert (error.code, error.details["reason"]) == ("conflict", "replica")
        assert plan["result"]["root_conflict"]["reason"] == "replica"
        assert len(fake_cds.calls) == calls
        assert sorted(replica.rglob("*")) == before

    def test_a_copy_without_the_stores_marker_is_refused_too(self, replica):
        (replica / MARKER).unlink()

        error = _refused("store init", root=str(replica))

        assert error.details["reason"] == "replica"


class TestTheRequest:
    def test_a_429_is_asked_again_after_the_pause_it_names(
        self, fake_http, monkeypatch, tmp_path
    ):
        pauses: list[float] = []
        answers = [http_error(429, "7"), http_error(429), None, None]
        payload = fake_http.payload

        def answer(call: dict[str, Any]) -> bytes:
            error = answers.pop(0)
            if error is not None:
                raise error
            return payload(call)

        fake_http.payload = answer
        monkeypatch.setattr(fetchers, "_pause", pauses.append)

        result = _download(tmp_path / "store", **PHY, bbox=None)["result"]

        assert [unit["status"] for unit in result["units"]] == ["new", "new"]
        assert pauses == [7.0, 4.0]

    def test_it_introduces_koga_and_its_address(self, monkeypatch):
        sent = []
        monkeypatch.setattr(
            "urllib.request.urlopen", lambda request, timeout: sent.append(request)
        )

        fetchers._open("https://example/x")

        assert sent[0].get_header("User-agent") == (
            f"koga/{__version__} (+https://github.com/Daldek/Koga)"
        )
