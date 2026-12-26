"""The conventions of the providers' files against pieces of them (Nogat CMP-1.8).

``tests/fixtures/control/<spec>/case*.json`` holds a piece of a provider's file, where
it comes from, and what its values stand for. The expected values were worked out by
hand from the file and its description, never recorded from :func:`read_values`.
"""

from __future__ import annotations

import datetime as dt
import importlib
import json
from pathlib import Path
from typing import Any

import pytest
from szkarpawa import InputDataError

from koga.fields.conventions import CONVENTIONS, TIER_B, WITHOUT_CASE, read_values
from koga.fields.sources import SOURCES

CONTROL = Path(__file__).resolve().parents[1] / "fixtures" / "control"
CASES = sorted(CONTROL.glob("*/case*.json"))


def _load(path: Path) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return document


def _moment(text: str | None) -> dt.datetime | None:
    return None if text is None else dt.datetime.fromisoformat(text)


@pytest.mark.parametrize("path", CASES, ids=lambda p: f"{p.parent.name}-{p.stem}")
def test_a_piece_of_a_provider_s_file_gives_the_expected_values(path: Path):
    case = _load(path)
    spec = next(spec for spec in TIER_B if spec.name == case["spec"])
    module, _, name = case["function"].rpartition(".")
    arguments = dict(case["arguments"])
    if "first_day" in arguments:
        arguments["first_day"] = dt.date.fromisoformat(arguments["first_day"])

    found = getattr(importlib.import_module(module), name)(**arguments)

    assert spec.function == case["function"] and path.parent.name == case["spec"]
    assert {"url", "retrieved", "piece"} <= case["source"].keys()
    assert len(found) == len(case["expected"])
    for reading, expected in zip(found, case["expected"], strict=True):
        day = None if reading.day is None else reading.day.isoformat()
        assert day == expected["day"]
        assert reading.start == _moment(expected["start"])
        assert reading.end == _moment(expected["end"])
        if expected["value"] is None:
            assert reading.value is None
        else:
            assert reading.value == pytest.approx(expected["value"], rel=1e-10, abs=0)


def test_every_declaration_has_a_case_and_every_source_a_declaration():
    families = {_load(path)["arguments"]["family"] for path in CASES}

    assert {path.parent.name for path in CASES} == {spec.name for spec in TIER_B}
    assert families == set(CONVENTIONS)
    assert set(SOURCES) <= families | set(WITHOUT_CASE)
    assert not families & set(WITHOUT_CASE)


def test_nan_is_a_gap_of_every_family():
    reading = read_values(
        "era5", [float("nan")], times=[0], units="hours since 2023-10-20"
    )[0]

    assert reading.value is None and reading.day == dt.date(2023, 10, 20)


@pytest.mark.parametrize(
    "arguments",
    [
        {"family": "era5", "times": [20231020.0], "units": "day as %Y%m%d.%f"},
        {"family": "era5", "times": [0.0], "units": "months since 2023-10-20"},
        {"family": "era5", "times": [0.0, 1.0], "units": "hours since 2023-10-20"},
        {"family": "gtsm"},
        {"family": "ehype", "times": [0.0], "units": "hours since 2023-10-20"},
    ],
    ids=["ehype-time", "months", "count", "no-time", "no-first-day"],
)
def test_a_file_without_a_usable_time_is_refused(arguments: dict[str, Any]):
    with pytest.raises(InputDataError) as caught:
        read_values(values=[1.0], **arguments)

    assert caught.value.details["reason"] == "unexpected_format"
