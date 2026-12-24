"""A domain in the old and in the present field names is read alike (DAT-1.1)."""

from __future__ import annotations

import copy
import json
from importlib import resources
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from szkarpawa.schemas import vocabulary

from koga.catalog.domain import EXAMPLE_DOMAIN
from koga.domain import load_domain
from koga.tool import TOOL

SYSTEM = {"vertical_crs": "BSCD2000", "vertical_epoch": 2000.0}


def _domain(**system: Any) -> dict[str, Any]:
    document = copy.deepcopy(dict(EXAMPLE_DOMAIN))
    for name in SYSTEM:
        del document[name]
    return document | system


def _schema() -> dict[str, Any]:
    path = resources.files("koga") / "schemas" / "koga-domain-1.schema.json"
    schema: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return schema


@pytest.mark.parametrize(
    ("given", "read"),
    [
        (SYSTEM, SYSTEM),
        ({"datum": {"name": "BSCD2000", "epoch": 2000.0}}, SYSTEM),
        ({"datum": {"name": "BSCD2000(PL-EVRF2007-NH)", "epoch": 2000.0}}, SYSTEM),
        (
            {"datum": {"name": "PL-EVRF2007-NH", "epoch": 2000.0}},
            {"vertical_crs": "EPSG:9651", "vertical_epoch": 2000.0},
        ),
        ({"datum": {"name": "PL-KRON86-NH", "epoch": 1960.0}, **SYSTEM}, SYSTEM),
        (
            {"vertical_crs": "MSL", "vertical_epoch": "1986-2005"},
            {"vertical_crs": "MSL", "vertical_epoch": "1986-2005"},
        ),
        ({"vertical_crs": "EPSG:9651"}, {"vertical_crs": "EPSG:9651"}),
    ],
    ids=["present", "old", "old-spelling", "old-code", "both", "years", "no-epoch"],
)
def test_the_system_of_heights_of_a_domain(tmp_path, given, read):
    path = tmp_path / "domain.json"
    path.write_text(json.dumps(_domain(**given)), encoding="utf-8")

    result = TOOL.run_command("domain validate", {"config_file": str(path)})

    Draft202012Validator(_schema()).validate(_domain(**given))
    domain = result.to_dict()["result"]["domain"]
    assert {k: v for k, v in domain.items() if k.startswith("vertical")} == read
    assert "datum" not in domain
    assert result.notices == ()
    assert load_domain(path).document == domain


def test_a_domain_needs_one_of_the_names():
    assert not Draft202012Validator(_schema()).is_valid(_domain())


def test_the_schema_knows_every_system_of_heights_of_the_vocabulary():
    declared = Draft202012Validator(_schema()["properties"]["vertical_crs"])

    for system in vocabulary()["height_systems"]:
        assert declared.is_valid(system["key"]), system["key"]
        assert not any(declared.is_valid(old) for old in system["old"])


def test_an_unknown_key_is_passed_over_and_named_with_its_place():
    document = _domain(**SYSTEM, engine="dflowfm")
    document["meshes"]["coarse"]["refinemnts"] = []
    document["open_boundaries"][0]["depth"] = 20

    result = TOOL.run_command("domain validate", {"config": document})

    assert [(n.code, n.details) for n in result.notices] == [
        (
            "unknown_field",
            {
                "fields": [
                    "engine",
                    "meshes.coarse.refinemnts",
                    "open_boundaries[0].depth",
                ]
            },
        )
    ]
