"""The command line: Koga's own renderings in both languages and its exit codes."""

from __future__ import annotations

import json

import pytest

from koga.cli import main
from tests.conftest import BALTIC

ERA5 = [
    "fields",
    "download",
    "--product",
    "era5",
    "--bbox",
    "14,53.5,15,54.5",
    "--start",
    "2023-10-01",
    "--end",
    "2023-10-31",
]


@pytest.mark.parametrize("lang", ["pl", "en"])
@pytest.mark.parametrize(
    "line",
    [
        ["domain", "validate", "--config-file", str(BALTIC)],
        [*ERA5, "--check"],
        [
            "fields",
            "download",
            "--product",
            "gtsm",
            "--start",
            "2017-01-03",
            "--end",
            "2017-01-04",
            "--check",
        ],
        ["store", "init", "--check"],
    ],
    ids=["domain", "plan", "plan-widened", "store-plan"],
)
def test_human_output_renders_in_each_language(line, lang, capsys):
    assert main([*line, "--lang", lang]) == 0

    assert capsys.readouterr().out.strip()


def test_human_output_words_a_refused_store_root(tmp_path, capsys):
    (tmp_path / "obserwator-store.json").write_text("{}", encoding="utf-8")

    code = main([*ERA5, "--check", "--root", str(tmp_path / "koga"), "--lang", "en"])

    assert code == 0
    assert str(tmp_path) in capsys.readouterr().out


def test_json_output_is_one_envelope_and_an_error_exits_with_its_code(capsys):
    assert main(["commands", "list", "--json"]) == 0
    envelope = json.loads(capsys.readouterr().out)
    assert envelope["result"]["schema"] == "koga-command-list/1"

    code = main([*ERA5, "--json"])

    error = json.loads(capsys.readouterr().err.strip().splitlines()[-1])
    assert (code, error["code"], error["details"]["reason"]) == (
        12,
        "forbidden",
        "missing_credentials",
    )
