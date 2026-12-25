"""The guides for AI agents of Koga: AGENTS.md, llms.txt and the block.

``AGENTS.md`` and ``llms.txt`` in the repository root are derived files: these tests
compare their bytes with Szkarpawa's generator run on Koga's templates and guide. The
rest checks what only this repository can: the size budgets (DOC-1.7), that the block
is delimited by its markers, that the links of ``llms.txt`` point at files of the
repository, and that the typical flows run offline and name result fields that exist.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from szkarpawa.guide import agent_guide, block_markers

from koga.guide import GUIDE
from koga.tool import TOOL
from tests.conftest import BALTIC

REPOSITORY = Path(__file__).resolve().parents[2]
RAW = "https://raw.githubusercontent.com/Daldek/Koga/main/"
GUIDES = {"AGENTS.md": "agents", "llms.txt": "llms"}


@pytest.mark.parametrize(("name", "format"), GUIDES.items())
def test_repository_guides_are_the_bytes_of_the_generator(name, format):
    committed = (REPOSITORY / name).read_bytes()

    assert committed == agent_guide(TOOL, format).encode("utf-8"), (
        f"{name} is stale: run `koga commands guide --format {format} "
        f"--output {name} --force`"
    )


@pytest.mark.parametrize(("name", "format"), GUIDES.items())
def test_the_documented_command_regenerates_the_repository_file(name, format, tmp_path):
    output = tmp_path / name

    TOOL.run_command("commands guide", {"format": format, "output": str(output)})

    assert output.read_bytes() == (REPOSITORY / name).read_bytes()


def test_agents_md_stays_within_its_budget():
    text = (REPOSITORY / "AGENTS.md").read_text(encoding="utf-8")

    assert len(text.splitlines()) <= 200
    assert len(text.encode("utf-8")) <= 16 * 1024


def test_llms_txt_stays_within_its_budget_before_the_first_list():
    text = (REPOSITORY / "llms.txt").read_text(encoding="utf-8")

    assert len(text.split("\n## ", 1)[0]) <= 8000


def test_the_block_is_delimited_by_its_markers_and_stays_within_its_budget():
    block = agent_guide(TOOL, "agents-md-block")
    begin, end = block_markers("koga")

    lines = block.splitlines()

    assert (lines[0], lines[-1]) == (begin, end)
    assert len(lines) <= 60


def test_llms_txt_links_point_at_files_of_the_repository():
    text = (REPOSITORY / "llms.txt").read_text(encoding="utf-8")
    links = re.findall(r"\]\((https://[^)\s]+)\)", text)

    assert links
    for link in links:
        assert link.startswith(RAW), link
        assert (REPOSITORY / link.removeprefix(RAW)).is_file(), link


def _offline(options: dict[str, Any], scratch: Path) -> dict[str, Any]:
    """The step's options with the example paths moved to the repository and tmp."""
    moved = {
        "/srv/data/koga/baltic.yaml": str(BALTIC),
        "/srv/data/koga": str(scratch / "koga"),
    }
    return {
        key: moved.get(value, value) if isinstance(value, str) else value
        for key, value in options.items()
    }


def _named_anywhere(document: Any, name: str) -> bool:
    if isinstance(document, dict):
        return name in document or any(
            _named_anywhere(value, name) for value in document.values()
        )
    if isinstance(document, list):
        return any(_named_anywhere(item, name) for item in document)
    return False


STEPS = [
    pytest.param(step, id=f"flow{number}-step{index}")
    for number, flow in enumerate(GUIDE.flows, start=1)
    for index, step in enumerate(flow.steps, start=1)
    if step.command is not None
]


@pytest.mark.parametrize("step", STEPS)
def test_every_flow_step_runs_offline_and_names_fields_of_its_result(step, tmp_path):
    envelope = TOOL.run_command(step.command, _offline(dict(step.options), tmp_path))
    document = envelope.to_dict()

    assert document["status"] == "ok"
    fields = re.findall(r"`([a-z_][a-z0-9_]*)`", step.note)
    assert fields, step.note
    for name in fields:
        assert _named_anywhere(document["result"], name), (step.command, name)
