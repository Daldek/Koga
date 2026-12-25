"""The hint of a missing extra installs the Koga that runs (Nogat REL-5.1).

A release names its tag; a development version, which has none, the commit its installer
recorded, and a checkout synchronizes itself. Every other install command of the
repository is read by the contract suite (``test_tool_contract.py``).
"""

from __future__ import annotations

import json

import pytest

from koga import _install

COMMAND = 'uv tool install "koga[cds] @ git+https://github.com/Daldek/Koga.git'
END = '"'
CHECKOUT = "uv sync --all-extras"
COMMIT = "0123456789abcdef0123456789abcdef01234567"


class _Distribution:
    """An installed distribution with the record of its origin (PEP 610)."""

    def __init__(self, record: str | None) -> None:
        self.record = record

    def read_text(self, name: str) -> str | None:
        assert name == "direct_url.json"
        return self.record


@pytest.mark.parametrize(
    ("version", "record", "command"),
    [
        ("0.3.0", None, f"{COMMAND}@v0.3.0{END}"),
        (
            "0.3.0.dev0",
            json.dumps({"vcs_info": {"vcs": "git", "commit_id": COMMIT}}),
            f"{COMMAND}@{COMMIT}{END}",
        ),
        ("0.3.0.dev0", json.dumps({"dir_info": {"editable": True}}), CHECKOUT),
        ("0.3.0.dev0", None, CHECKOUT),
    ],
    ids=["release", "commit", "checkout", "no record"],
)
def test_the_command_names_what_is_installed(
    monkeypatch: pytest.MonkeyPatch, version: str, record: str | None, command: str
) -> None:
    monkeypatch.setattr(_install, "__version__", version)
    monkeypatch.setattr(_install, "distribution", lambda name: _Distribution(record))

    assert _install.install_command("cds") == command
