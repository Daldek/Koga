"""The configuration of a domain, koga-domain/1: what is accepted and what is not."""

from __future__ import annotations

import copy
import hashlib
from typing import Any

import pytest
from szkarpawa import InputDataError, InvalidParameterError, NotFoundError

from koga.catalog.domain import EXAMPLE_DOMAIN
from koga.domain import domain_problems, load_domain, parse_domain
from tests.conftest import BALTIC


def _example() -> dict[str, Any]:
    return copy.deepcopy(dict(EXAMPLE_DOMAIN))


def _locations(document: object) -> set[str]:
    return {problem.location for problem in domain_problems(document)}


def test_load_domain_reads_the_baltic_with_the_sha256_of_its_file():
    domain = load_domain(BALTIC)

    assert domain.id == "baltic"
    assert domain.sha256 == hashlib.sha256(BALTIC.read_bytes()).hexdigest()
    assert domain.extent == {"west": 6.5, "south": 53.0, "east": 30.5, "north": 66.0}
    assert set(domain.document["meshes"]) == {"fast", "fine"}


def test_domain_problems_accepts_the_inline_example():
    assert domain_problems(_example()) == []


def test_domain_problems_names_every_missing_and_unknown_key_at_once():
    document = _example()
    del document["vertical_crs"]
    del document["meshes"]
    document["engine"] = "dflowfm"

    messages = [problem.message for problem in domain_problems(document)]

    assert len(messages) == 3
    assert any("'vertical_crs'" in message for message in messages)
    assert any("'meshes'" in message for message in messages)
    assert any("'engine'" in message for message in messages)


@pytest.mark.parametrize(
    ("change", "location"),
    [
        (lambda d: d["extent"].update(west=20.0), "extent"),
        (
            lambda d: d["open_boundaries"][0]["points"].append([25.0, 54.9]),
            "open_boundaries[0].points[2]",
        ),
        (
            lambda d: d["open_boundaries"][0]["points"].insert(1, [18.4, 54.9]),
            "open_boundaries[0].points[1]",
        ),
        (
            lambda d: d["open_boundaries"].append(dict(d["open_boundaries"][0])),
            "open_boundaries",
        ),
        (
            lambda d: d["meshes"]["coarse"].update(
                refinements=[
                    {
                        "id": "bay",
                        "cell_size_m": 3000,
                        "polygon": [[18.5, 54.4], [19.0, 54.4], [19.0, 54.6]],
                    }
                ]
            ),
            "meshes.coarse.refinements[0].cell_size_m",
        ),
        (
            lambda d: d["meshes"]["coarse"].update(
                refinements=[
                    {
                        "id": "bay",
                        "cell_size_m": 500,
                        "polygon": [[18.5, 54.4], [19.0, 54.4], [18.5, 54.4]],
                    }
                ]
            ),
            "meshes.coarse.refinements[0].polygon",
        ),
        (
            lambda d: d.update(
                output={"points": [{"id": "Hel", "position": [18.8, 55.5]}]}
            ),
            "output.points[0].position",
        ),
        (
            lambda d: d.update(
                output={"curtain": {"coast": "PL", "isobath_m": [20, 15]}}
            ),
            "output.curtain.isobath_m",
        ),
        (
            lambda d: (d.update(vertical_crs="MSL"), d.pop("vertical_epoch")),
            "vertical_epoch",
        ),
        (lambda d: d.update(vertical_crs="PL-EVRF2007-NH"), "vertical_crs"),
    ],
    ids=[
        "empty-extent",
        "point-outside",
        "point-repeated",
        "name-twice",
        "refinement-coarser",
        "polygon-two-vertices",
        "output-point-outside",
        "curtain-band-empty",
        "mean-sea-level-without-years",
        "old-spelling-of-a-system",
    ],
)
def test_domain_problems_locate_a_broken_rule(change, location):
    document = _example()
    change(document)

    assert location in _locations(document)


def test_domain_problems_refuse_a_value_json_cannot_hold():
    document = _example()
    document["title"] = __import__("datetime").date(2026, 12, 10)

    problems = domain_problems(document)

    assert [problem.location for problem in problems] == ["title"]


def test_parse_domain_inline_is_a_validation_error_with_every_problem():
    document = _example()
    document["extent"]["north"] = 54.0
    document["vertical_epoch"] = 1500

    with pytest.raises(InvalidParameterError) as caught:
        parse_domain(document, option="config")

    assert caught.value.code == "validation_error"
    assert caught.value.details["option"] == "config"
    assert caught.value.details["reason"] == "invalid_domain"
    assert {entry["location"] for entry in caught.value.details["errors"]} == {
        "vertical_epoch"
    }


def test_load_domain_refuses_a_key_given_twice_with_its_line(tmp_path):
    path = tmp_path / "twice.yaml"
    path.write_text("schema: koga-domain/1\nid: a\nid: b\n", encoding="utf-8")

    with pytest.raises(InputDataError) as caught:
        load_domain(path)

    assert caught.value.details["reason"] == "invalid_yaml"
    assert caught.value.details["line"] == 3


def test_load_domain_reports_a_file_that_is_not_a_configuration(tmp_path):
    path = tmp_path / "list.yaml"
    path.write_text("- 1\n- 2\n", encoding="utf-8")

    with pytest.raises(InputDataError) as caught:
        load_domain(path)

    assert caught.value.code == "data_error"
    assert caught.value.details["reason"] == "invalid_domain"
    assert caught.value.details["path"] == str(path)


def test_load_domain_reports_an_empty_file(tmp_path):
    path = tmp_path / "empty.yaml"
    path.write_text("", encoding="utf-8")

    with pytest.raises(InputDataError) as caught:
        load_domain(path)

    assert caught.value.details["errors"][0]["location"] == ""


def test_load_domain_reports_a_missing_file_as_not_found(tmp_path):
    with pytest.raises(NotFoundError) as caught:
        load_domain(tmp_path / "missing.yaml", option="domain_file")

    assert caught.value.details == {
        "option": "domain_file",
        "path": str(tmp_path / "missing.yaml"),
        "reason": "path_missing",
    }


def test_load_domain_refuses_a_file_too_large(tmp_path, monkeypatch):
    path = tmp_path / "large.yaml"
    path.write_text("schema: koga-domain/1\n", encoding="utf-8")
    monkeypatch.setattr("koga.domain.MAX_BYTES", 8)

    with pytest.raises(InputDataError) as caught:
        load_domain(path)

    assert caught.value.details["reason"] == "too_large"


def test_load_domain_refuses_a_file_that_is_not_utf8(tmp_path):
    path = tmp_path / "latin.yaml"
    path.write_bytes("title: Gdańsk\n".encode("cp1250"))

    with pytest.raises(InputDataError) as caught:
        load_domain(path)

    assert caught.value.details["reason"] == "invalid_encoding"
