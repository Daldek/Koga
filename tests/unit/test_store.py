"""Koga's store: its root, what a root is, and how versions are published."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest
from szkarpawa import ConflictError, InputDataError, SzkarpawaError

from koga.store import (
    MARKER,
    current_version,
    ensure_store,
    find_version,
    inspect_root,
    link_state,
    meta_document,
    publish,
    sha256_file,
    staging,
    store_root,
    write_marker,
)

NAME = "koga_era5_area_2023-10.nc"


def _toml(tmp_path: Path, text: str) -> dict[str, str]:
    config = tmp_path / "nogat.toml"
    config.write_text(text, encoding="utf-8")
    return {"NOGAT_CONFIG": str(config)}


def test_store_root_takes_the_option_first(tmp_path):
    environ = {"KOGA_ROOT": str(tmp_path / "env")}

    found = store_root(tmp_path / "option", environ=environ)

    assert (found.path, found.source, found.name) == (
        tmp_path / "option",
        "option",
        "--root",
    )


def test_store_root_takes_the_environment_before_the_file(tmp_path):
    environ = {
        "KOGA_ROOT": str(tmp_path / "env"),
        **_toml(tmp_path, f"[koga]\nroot = '{tmp_path / 'file'}'\n"),
    }

    found = store_root(environ=environ)

    assert (found.path, found.source) == (tmp_path / "env", "env")


def test_store_root_takes_the_file_before_the_data_directory(tmp_path):
    environ = {
        "NOGAT_DATA_DIR": str(tmp_path / "data"),
        # A literal string: a Windows path's backslashes are escapes in a basic one.
        **_toml(tmp_path, f"[koga]\nroot = '{tmp_path / 'file'}'\n"),
    }

    found = store_root(environ=environ)

    assert (found.path, found.source, found.name) == (
        tmp_path / "file",
        "file",
        "[koga] root",
    )


def test_store_root_defaults_to_koga_in_the_data_directory(tmp_path):
    environ = {
        "NOGAT_DATA_DIR": str(tmp_path / "data"),
        **_toml(tmp_path, "[koga\nbroken"),
    }

    found = store_root(environ=environ)

    assert (found.path, found.source, found.marker) == (
        tmp_path / "data" / "koga",
        "default",
        False,
    )


def test_inspect_root_sees_a_missing_or_empty_directory_as_new(tmp_path):
    (tmp_path / "empty").mkdir()

    assert inspect_root(tmp_path / "missing").state == "new"
    assert inspect_root(tmp_path / "empty").state == "new"


def test_inspect_root_sees_its_marker_as_the_store(tmp_path):
    write_marker(tmp_path / "store", version="0.1.0")

    assert inspect_root(tmp_path / "store").state == "store"


@pytest.mark.parametrize("marker", ["kartograf-store.json", "koga-store.json"])
def test_inspect_root_refuses_a_root_inside_a_store(tmp_path, marker):
    (tmp_path / marker).write_text("{}", encoding="utf-8")

    check = inspect_root(tmp_path / "inner")

    assert (check.state, check.reason, check.store) == (
        "conflict",
        "nested_store",
        tmp_path,
    )


def test_inspect_root_refuses_a_directory_with_a_store_inside(tmp_path):
    (tmp_path / "root" / "deep" / "store").mkdir(parents=True)
    (tmp_path / "root" / "deep" / "store" / "obserwator-store.json").write_text("{}")

    check = inspect_root(tmp_path / "root")

    assert (check.reason, check.store) == ("nested_store", tmp_path / "root/deep/store")


def test_inspect_root_refuses_other_files_as_not_empty(tmp_path):
    (tmp_path / "notes.txt").write_text("x", encoding="utf-8")

    check = inspect_root(tmp_path)

    assert (check.state, check.reason) == ("conflict", "not_empty")
    with pytest.raises(ConflictError) as caught:
        ensure_store(tmp_path, version="0.1.0")
    assert caught.value.details == {"reason": "not_empty", "paths": [str(tmp_path)]}


def test_inspect_root_wants_store_init_for_a_layout_without_marker(tmp_path):
    (tmp_path / "fields").mkdir()
    (tmp_path / "runs").mkdir()

    with pytest.raises(SzkarpawaError) as caught:
        inspect_root(tmp_path)

    assert caught.value.code == "store_unavailable"
    assert caught.value.details["reason"] == "no_marker"
    assert inspect_root(tmp_path, init=True).state == "layout"


def test_inspect_root_refuses_an_unreadable_marker(tmp_path):
    (tmp_path / MARKER).write_text("{not json", encoding="utf-8")

    with pytest.raises(InputDataError) as caught:
        inspect_root(tmp_path)

    assert caught.value.details["reason"] == "invalid_marker"


def test_ensure_store_writes_the_marker_once(tmp_path):
    root = tmp_path / "store"

    assert ensure_store(root, version="0.1.0") is True
    assert ensure_store(root, version="0.1.0") is False
    marker = json.loads((root / MARKER).read_text(encoding="utf-8"))
    assert (marker["schema"], marker["tool"], marker["producer_version"]) == (
        "koga-store/1",
        "koga",
        "0.1.0",
    )


def _sidecar(data: bytes, request: dict[str, object], when: dt.datetime) -> dict:
    return meta_document(
        version="0.1.0",
        dataset="global.c3s.era5_single_levels",
        country="GLOBAL",
        provider="C3S",
        size_bytes=len(data),
        sha256="0" * 64,
        downloaded_at=when,
        license={"id": "CC-BY-4.0", "attribution": "x", "url": "u"},
        attribution=["x"],
        request=request,
        extra={},
    )


def _publish(root: Path, data: bytes, request: dict[str, object], day: int):
    unit = root / "fields" / "era5" / "area"
    with staging(root) as directory:
        staged = directory / NAME
        staged.write_bytes(data)
        digest, size = sha256_file(staged)
        when = dt.datetime(2026, 12, day, tzinfo=dt.UTC)
        return publish(
            unit,
            label="2023-10",
            staged=staged,
            sha256=digest,
            size_bytes=size,
            sidecar=_sidecar(data, request, when),
        )


def test_publish_keeps_every_version_and_links_the_current_one(tmp_path):
    write_marker(tmp_path, version="0.1.0")

    first = _publish(tmp_path, b"first", {"day": 1}, 1)
    second = _publish(tmp_path, b"second", {"day": 1}, 2)

    assert (first.status, second.status) == ("new", "new")
    assert first.path != second.path
    assert first.path.read_bytes() == b"first"
    assert second.current.read_bytes() == b"second"
    assert second.current.stat().st_ino == second.path.stat().st_ino
    assert Path(f"{second.current}.meta.json").is_file()
    assert not (tmp_path / ".incoming").exists()


def test_publish_finds_the_same_bytes_unchanged(tmp_path):
    write_marker(tmp_path, version="0.1.0")

    first = _publish(tmp_path, b"same", {"day": 1}, 1)
    again = _publish(tmp_path, b"same", {"day": 1}, 2)

    assert (again.status, again.path) == ("unchanged", first.path)


def test_find_version_returns_the_current_version_of_the_same_request(tmp_path):
    write_marker(tmp_path, version="0.1.0")
    unit = tmp_path / "fields" / "era5" / "area"
    _publish(tmp_path, b"old", {"day": 1}, 1)
    newest = _publish(tmp_path, b"new", {"day": 2}, 2)

    found = find_version(unit, NAME, {"day": 2})

    assert found is not None
    assert found.path == newest.path
    assert find_version(unit, NAME, {"day": 1}) is None


def test_the_current_version_is_the_one_downloaded_last(tmp_path):
    write_marker(tmp_path, version="0.1.0")
    _publish(tmp_path, b"newer", {"day": 1}, 3)
    older = _publish(tmp_path, b"older", {"day": 1}, 2)

    current = current_version(older.path.parents[2], NAME)

    assert current is not None
    assert current.path.read_bytes() == b"newer"


def test_older_bytes_fetched_again_are_the_current_version_again(tmp_path):
    write_marker(tmp_path, version="0.1.0")
    first = _publish(tmp_path, b"first", {"day": 1}, 1)
    _publish(tmp_path, b"second", {"day": 1}, 2)

    again = _publish(tmp_path, b"first", {"day": 1}, 3)

    current = current_version(first.path.parents[2], NAME)
    assert (again.status, again.path) == ("unchanged", first.path)
    assert current is not None
    assert (current.path, link_state(current)) == (first.path, "ok")


def test_a_broken_version_is_mended_by_the_same_bytes(tmp_path):
    write_marker(tmp_path, version="0.1.0")
    first = _publish(tmp_path, b"first", {"day": 1}, 1)
    first.path.unlink()
    first.path.write_bytes(b"cut")

    again = _publish(tmp_path, b"first", {"day": 1}, 2)

    current = current_version(first.path.parents[2], NAME)
    assert again.status == "new"
    assert current is not None
    assert current.path.read_bytes() == b"first"
