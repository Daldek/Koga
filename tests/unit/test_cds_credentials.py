"""The CDS credentials: their files in order and what stops a command (DEV-13.1)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest
from szkarpawa import SzkarpawaError

from koga.cli import main
from koga.tool import TOOL
from tests.conftest import CDS_KEY, CDS_URL, key_file

ERA5: dict[str, Any] = {
    "product": "era5",
    "bbox": [14.0, 53.5, 15.0, 54.5],
    "start": "2023-10-01",
    "end": "2023-10-31",
}
ERA5_LINE = [
    "fields",
    "download",
    *("--product", "era5", "--bbox", "14,53.5,15,54.5"),
    *("--start", "2023-10-01", "--end", "2023-10-31"),
]
OTHER_URL, OTHER_KEY = "https://other.example/api", "other-token-456"
VALUES = (CDS_URL, CDS_KEY, OTHER_URL, OTHER_KEY)
CREDENTIALS = [
    pytest.param("CDSAPI_URL", "koga-cdsapi-url.key", id="url"),
    pytest.param("CDSAPI_KEY", "koga-cdsapi-key.key", id="key"),
]


def _given(fake_cds, tmp_path: Path) -> tuple[str, str]:
    """Download a month and return the address and the key the client was given."""
    TOOL.run_command("fields download", {**ERA5, "root": str(tmp_path / "store")})
    (client,) = fake_cds.clients
    return client["url"], client["key"]


def _refused(tmp_path: Path, *, check: bool = False) -> SzkarpawaError:
    """Return the error of a download, which wrote nothing and shows no value."""
    root = tmp_path / "store"
    with pytest.raises(SzkarpawaError) as caught:
        TOOL.run_command("fields download", {**ERA5, "root": str(root), "check": check})
    error = caught.value
    shown = f"{error}{error.details}{error.hint}"
    assert not [value for value in VALUES if value in shown]
    assert not root.exists()
    return error


def _named(monkeypatch, tmp_path: Path) -> None:
    """Name two other files in ``CDSAPI_URL_FILE`` and ``CDSAPI_KEY_FILE``."""
    for variable, value in (("CDSAPI_URL", OTHER_URL), ("CDSAPI_KEY", OTHER_KEY)):
        path = key_file(tmp_path / "named" / variable, f"{value}\n")
        monkeypatch.setenv(f"{variable}_FILE", str(path))


def test_both_fixed_files_give_the_credentials(fake_cds, tmp_path):
    assert _given(fake_cds, tmp_path) == (CDS_URL, CDS_KEY)


def test_both_named_files_give_the_credentials_without_the_fixed_ones(
    fake_cds, cds_keys, monkeypatch, tmp_path
):
    for path in cds_keys.iterdir():
        path.unlink()
    _named(monkeypatch, tmp_path)

    assert _given(fake_cds, tmp_path) == (OTHER_URL, OTHER_KEY)


def test_the_fixed_files_win_over_the_named_ones(fake_cds, monkeypatch, tmp_path):
    _named(monkeypatch, tmp_path)

    assert _given(fake_cds, tmp_path) == (CDS_URL, CDS_KEY)


def test_each_credential_has_its_own_source(fake_cds, cds_keys, monkeypatch, tmp_path):
    (cds_keys / "koga-cdsapi-key.key").unlink()
    _named(monkeypatch, tmp_path)

    assert _given(fake_cds, tmp_path) == (CDS_URL, OTHER_KEY)


@pytest.mark.parametrize("check", [False, True], ids=["run", "check"])
@pytest.mark.parametrize(("variable", "file"), CREDENTIALS)
def test_a_value_in_the_environment_is_refused_beside_good_files(
    fake_cds, monkeypatch, tmp_path, variable, file, check
):
    monkeypatch.setenv(variable, OTHER_KEY)

    error = _refused(tmp_path, check=check)

    assert (error.code, error.details) == (
        "validation_error",
        {"reason": "credential_in_environment", "variable": variable},
    )
    assert file in str(error)
    assert f"{variable}_FILE" in str(error)
    assert fake_cds.clients == []


def test_a_value_in_the_environment_does_not_reach_the_command_line_output(
    fake_cds, monkeypatch, capsys
):
    monkeypatch.setenv("CDSAPI_KEY", OTHER_KEY)

    code = main([*ERA5_LINE, "--json"])

    shown = capsys.readouterr()
    error = json.loads(shown.err.strip().splitlines()[-1])
    assert (code, error["details"]["reason"]) == (2, "credential_in_environment")
    assert not [value for value in VALUES if value in shown.out + shown.err]


@pytest.mark.parametrize("check", [False, True], ids=["run", "check"])
@pytest.mark.parametrize(
    ("content", "code", "reason"),
    [
        (b"", "data_error", "key_file_malformed"),
        (b" \n", "data_error", "key_file_malformed"),
        (f"{CDS_KEY} {OTHER_KEY}\n".encode(), "data_error", "key_file_malformed"),
        (CDS_KEY.encode() + b"\xff\xfe", "io_error", "key_file_unreadable"),
    ],
    ids=["empty", "blank", "two-values", "not-text"],
)
def test_a_fixed_file_that_holds_no_credential_is_an_error_and_not_skipped(
    fake_cds, cds_keys, monkeypatch, tmp_path, content, code, reason, check
):
    _named(monkeypatch, tmp_path)
    path = cds_keys / "koga-cdsapi-key.key"
    path.write_bytes(content)

    error = _refused(tmp_path, check=check)

    assert (error.code, error.details) == (code, {"reason": reason, "path": str(path)})


def test_a_named_file_that_does_not_exist_is_an_error(monkeypatch, tmp_path):
    path = tmp_path / "gone"
    monkeypatch.setenv("CDSAPI_URL_FILE", str(path))

    error = _refused(tmp_path)

    assert (error.code, error.details) == (
        "io_error",
        {"reason": "key_file_unreadable", "path": str(path)},
    )


def test_a_broken_link_at_the_fixed_path_is_an_error(fake_cds, cds_keys, tmp_path):
    path = cds_keys / "koga-cdsapi-key.key"
    path.unlink()
    path.symlink_to(tmp_path / "gone")

    assert _refused(tmp_path).details["reason"] == "key_file_unreadable"


@pytest.mark.skipif(os.name != "posix", reason="POSIX modes")
def test_a_file_open_to_every_account_is_an_error_and_one_open_to_a_group_is_not(
    fake_cds, cds_keys, tmp_path
):
    path = cds_keys / "koga-cdsapi-key.key"
    path.chmod(0o644)

    error = _refused(tmp_path)

    assert (error.code, error.details["reason"]) == ("io_error", "key_file_open")
    path.chmod(0o640)
    assert _given(fake_cds, tmp_path) == (CDS_URL, CDS_KEY)


@pytest.mark.skipif(
    sys.platform == "win32" or os.geteuid() == 0, reason="needs POSIX modes that bind"
)
def test_a_directory_that_refuses_is_no_missing_credential(
    fake_cds, cds_keys, tmp_path
):
    cds_keys.chmod(0)
    try:
        assert _refused(tmp_path).details["reason"] == "key_file_unreadable"
    finally:
        cds_keys.chmod(0o700)


def test_a_missing_credential_names_its_files(tmp_path):
    error = _refused(tmp_path)

    assert (error.code, error.details) == (
        "forbidden",
        {
            "reason": "missing_credentials",
            "credentials": ["CDSAPI_URL", "CDSAPI_KEY"],
        },
    )
    for name in (
        "koga-cdsapi-url.key",
        "koga-cdsapi-key.key",
        "CDSAPI_URL_FILE",
        "CDSAPI_KEY_FILE",
    ):
        assert name in str(error.hint)


def test_the_plan_lists_each_credential_with_its_files_and_no_value(
    fake_cds, cds_keys, capsys
):
    (cds_keys / "koga-cdsapi-url.key").unlink()

    assert main([*ERA5_LINE, "--check", "--json"]) == 0

    out = capsys.readouterr().out
    assert json.loads(out)["result"]["credentials"] == [
        {
            "name": "CDSAPI_URL",
            "present": False,
            "files": ["keys/koga-cdsapi-url.key", "CDSAPI_URL_FILE"],
        },
        {
            "name": "CDSAPI_KEY",
            "present": True,
            "files": ["keys/koga-cdsapi-key.key", "CDSAPI_KEY_FILE"],
        },
    ]
    assert CDS_KEY not in out


def test_config_show_names_the_file_of_each_credential_and_no_value(
    fake_cds, cds_keys, monkeypatch, tmp_path, capsys
):
    (cds_keys / "koga-cdsapi-url.key").unlink()
    _named(monkeypatch, tmp_path)

    assert main(["config", "show", "--json"]) == 0

    out = capsys.readouterr().out
    shown = {
        entry["name"]: (entry["state"], entry["source"], entry["hidden"])
        for entry in json.loads(out)["result"]["credentials"]
        if entry["name"].startswith("CDSAPI_")
    }
    assert shown == {
        "CDSAPI_URL": ("present", "CDSAPI_URL_FILE", False),
        "CDSAPI_KEY": ("present", "keys/koga-cdsapi-key.key", True),
    }
    assert not [value for value in VALUES if value in out]


def test_a_blank_name_of_a_file_is_an_error_beside_good_files(
    fake_cds, monkeypatch, tmp_path
):
    monkeypatch.setenv("CDSAPI_KEY_FILE", "")

    error = _refused(tmp_path)

    assert (error.code, error.details) == (
        "validation_error",
        {"reason": "key_file_unnamed", "variable": "CDSAPI_KEY_FILE"},
    )
