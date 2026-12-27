"""Contract tests of Koga's commands in the catalog (AGI-2, AGI-4, Nogat CMP-2.9).

Szkarpawa checks every declaration when the catalog is read; these tests check what
only Koga can: its commands' names and operations, their first computation version,
their examples, each run to the excerpt the catalog publishes, and a shipped schema
for every result document.
"""

from __future__ import annotations

from importlib import resources
from pathlib import Path
from typing import Any

import pytest
from szkarpawa import Command

from koga.tool import TOOL

ROOT = Path(__file__).resolve().parents[2]
SHIPPED = resources.files("koga") / "schemas"
COMMANDS = tuple(c for c in TOOL.commands() if c.function.startswith("koga."))
"""Koga's commands: the catalog without Szkarpawa's ``config`` and ``commands``."""
EXAMPLES = [
    pytest.param(command, number, id=f"{command.name}#{number}")
    for command in COMMANDS
    for number in range(len(command.examples))
]
STORE_EXAMPLE = "/srv/data/koga"
"""The store root of the examples, moved into the test's directory."""


def contains(actual: Any, excerpt: Any, path: str = "result") -> list[str]:
    """List how ``excerpt`` is not contained in ``actual`` (empty when it is).

    A mapping is contained when each of its keys is, a list when each of its items is
    contained in the item at the same position, anything else when it is equal.
    """
    if isinstance(excerpt, dict):
        if not isinstance(actual, dict):
            return [f"{path}: {actual!r} is not a mapping"]
        missing: list[str] = []
        for key, value in excerpt.items():
            if key not in actual:
                missing.append(f"{path}.{key}: missing")
            else:
                missing.extend(contains(actual[key], value, f"{path}.{key}"))
        return missing
    if isinstance(excerpt, list):
        if not isinstance(actual, list) or len(actual) < len(excerpt):
            return [f"{path}: {actual!r} does not hold {excerpt!r}"]
        return [
            problem
            for index, item in enumerate(excerpt)
            for problem in contains(actual[index], item, f"{path}[{index}]")
        ]
    return [] if actual == excerpt else [f"{path}: {actual!r} != {excerpt!r}"]


@pytest.fixture
def in_repository(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run from the repository root: examples name their files relative to it."""
    monkeypatch.chdir(ROOT)


def _example(command: Command, number: int, scratch: Path) -> dict[str, Any]:
    return {
        key: str(scratch / "koga") if value == STORE_EXAMPLE else value
        for key, value in command.examples[number].items()
    }


def test_the_commands_of_the_groups_are_found():
    assert {c.name for c in COMMANDS} == {
        "domain validate",
        "fields download",
        "store init",
        "store versions",
    }


@pytest.mark.parametrize("command", COMMANDS, ids=lambda command: command.name)
def test_the_names_follow_the_group_and_the_verb(command: Command):
    group, verb = command.name.split(" ")

    assert command.function == f"koga.operations.{group}.{group}_{verb}"
    assert command.result_schema == f"koga-{group}-{verb}/1"


@pytest.mark.parametrize("command", COMMANDS, ids=lambda command: command.name)
def test_the_computation_version_is_the_first(command: Command):
    """Nothing of Koga is released yet (Nogat CMP-2.9, REL-1.4)."""
    assert command.computation_version == 1


def test_every_result_document_has_a_shipped_schema():
    shipped = {entry.name for entry in SHIPPED.iterdir()}
    documents = {c.result_schema for c in COMMANDS} | {"koga-plan/1"}

    assert {d.replace("/", "-") + ".schema.json" for d in documents} <= shipped


@pytest.mark.usefixtures("in_repository")
@pytest.mark.parametrize(("command", "number"), EXAMPLES)
def test_every_example_is_a_valid_call(command: Command, number: int, tmp_path):
    example = _example(command, number, tmp_path)

    validated = TOOL.validate_command(command, example)

    assert {name: validated[name] for name in example} == example


@pytest.mark.usefixtures("in_repository")
@pytest.mark.parametrize(("command", "number"), EXAMPLES)
def test_the_example_runs_to_the_excerpt_the_catalog_publishes(
    command: Command, number: int, fake_cds, tmp_path
):
    if command.name == "store versions":
        download = {
            "product": "era5",
            "bbox": [14.0, 53.5, 15.0, 54.5],
            "start": "2023-10-01",
            "end": "2023-10-01",
            "root": str(tmp_path / "koga"),
        }
        TOOL.run_command("fields download", download)

    envelope = TOOL.run_command(command, _example(command, number, tmp_path)).to_dict()

    assert envelope["status"] == "ok"
    assert contains(envelope["result"], dict(command.example_results[number])) == []
