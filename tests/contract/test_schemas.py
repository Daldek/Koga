"""The JSON Schemas Koga ships (AGI-4.1): valid, named, and true of its documents.

The schemas are package data, read through :mod:`importlib.resources` as an installed
package reads them (DEV-5.4). Every document Koga writes or returns is checked against
its schema: the results of the catalog's examples, the result of a download into the
store and as plain files, the sidecar and the marker of the store.
"""

from __future__ import annotations

import json
from importlib import resources
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from koga.store import MARKER, write_marker
from koga.tool import TOOL
from tests.conftest import BALTIC

SHIPPED = resources.files("koga") / "schemas"
NAMES = sorted(
    entry.name for entry in SHIPPED.iterdir() if entry.name.endswith(".json")
)
ROOT = Path(__file__).resolve().parents[2]


def _schema(document_id: str) -> dict[str, Any]:
    name = document_id.replace("/", "-") + ".schema.json"
    loaded: dict[str, Any] = json.loads((SHIPPED / name).read_text(encoding="utf-8"))
    return loaded


def _violations(document: dict[str, Any]) -> list[str]:
    validator = Draft202012Validator(_schema(document["schema"]))
    return [error.message for error in validator.iter_errors(document)]


@pytest.mark.parametrize("name", NAMES)
def test_each_schema_is_valid_and_names_itself(name):
    schema = json.loads((SHIPPED / name).read_text(encoding="utf-8"))

    Draft202012Validator.check_schema(schema)
    identifier = name.removesuffix(".schema.json")
    document_id = identifier[: identifier.rindex("-")] + "/" + identifier.split("-")[-1]
    assert schema["title"] == document_id
    assert schema["$id"].endswith(f"/src/koga/schemas/{name}")
    assert schema["properties"]["schema"] == {"const": document_id}


@pytest.mark.parametrize(
    ("command", "number"),
    [
        (command, number)
        for command in TOOL.commands()
        if command.function.startswith("koga.")
        for number in range(len(command.examples))
    ],
    ids=lambda value: getattr(value, "name", str(value)),
)
def test_the_examples_results_follow_their_schemas(
    command, number, monkeypatch, tmp_path
):
    monkeypatch.chdir(ROOT)
    options = {
        key: str(tmp_path / "koga") if value == "/srv/data/koga" else value
        for key, value in command.examples[number].items()
    }

    if command.name == "store versions":
        write_marker(tmp_path / "koga", version="0.1.0")

    result = TOOL.run_command(command, options).to_dict()["result"]

    assert _violations(result) == []


def test_a_download_its_sidecar_and_the_marker_follow_their_schemas(fake_cds, tmp_path):
    root = tmp_path / "store"
    options = {
        "product": "era5",
        "domain_file": str(BALTIC),
        "start": "2023-10-30",
        "end": "2023-11-01",
        "root": str(root),
    }

    result = TOOL.run_command("fields download", options).to_dict()["result"]

    assert _violations(result) == []
    for unit in result["units"]:
        sidecar = json.loads(Path(f"{unit['path']}.meta.json").read_text("utf-8"))
        assert _violations(sidecar) == []
    versions = TOOL.run_command("store versions", {"root": str(root)}).to_dict()
    assert len(versions["result"]["versions"]) == len(result["units"])
    assert _violations(versions["result"]) == []
    marker = json.loads((root / MARKER).read_text(encoding="utf-8"))
    assert _violations(marker) == []


def test_plain_files_and_store_init_follow_their_schemas(fake_cds, tmp_path):
    plain = TOOL.run_command(
        "fields download",
        {
            "product": "era5",
            "bbox": [14.0, 53.5, 15.0, 54.5],
            "start": "2023-10-01",
            "end": "2023-10-01",
            "output_dir": str(tmp_path / "out"),
        },
    ).to_dict()["result"]
    initialised = TOOL.run_command(
        "store init", {"root": str(tmp_path / "store")}
    ).to_dict()["result"]

    assert _violations(plain) == []
    assert _violations(initialised) == []


def test_the_baltic_follows_the_domain_schema():
    import yaml

    document = yaml.safe_load(BALTIC.read_text(encoding="utf-8"))

    assert _violations(document) == []
