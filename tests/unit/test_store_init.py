"""``store init``: a new store, an existing one, a repaired one and refusals."""

from __future__ import annotations

import pytest
from szkarpawa.exceptions import ConflictError

from koga.store import MARKER
from koga.tool import TOOL


def _init(**options: object) -> dict[str, object]:
    return TOOL.run_command("store init", options).to_dict()["result"]


def test_store_init_creates_the_default_root(tmp_path):
    result = _init()

    root = tmp_path / "data" / "koga"
    assert (result["root"], result["root_source"], result["status"]) == (
        str(root),
        "default",
        "created",
    )
    assert (root / MARKER).is_file()
    assert _init()["status"] == "unchanged"


def test_store_init_repairs_a_layout_that_lost_its_marker(tmp_path):
    (tmp_path / "fields" / "era5").mkdir(parents=True)

    result = _init(root=str(tmp_path))

    assert result["status"] == "created"
    assert (tmp_path / MARKER).is_file()


def test_store_init_refuses_a_directory_of_other_files(tmp_path):
    (tmp_path / "photo.jpg").write_bytes(b"\xff\xd8")

    with pytest.raises(ConflictError) as caught:
        _init(root=str(tmp_path))

    assert caught.value.details["reason"] == "not_empty"
    assert not (tmp_path / MARKER).exists()


def test_store_init_plans_the_marker_without_writing_it(tmp_path):
    plan = TOOL.check_command("store init", {"root": str(tmp_path / "new")}).to_dict()

    assert plan["result"]["targets"] == [
        {"option": "root", "path": str(tmp_path / "new" / MARKER), "action": "write"}
    ]
    assert not (tmp_path / "new").exists()
