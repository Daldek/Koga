"""``PROVENANCE.json`` beside plain files (Nogat DAT-7.1, ``nogat-provenance/1``).

A field in the store has its sidecar. A plain file has none, so the directory holds
one file that says of each: Koga made it, from which dataset, when and with which
lines of the provider. The entries of other files in it are kept, whoever wrote them.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Final

from szkarpawa import atomic_output

__all__ = ["PROVENANCE_FILE", "add_entry", "entries"]

PROVENANCE_FILE: Final = "PROVENANCE.json"
"""The file's name."""
_SCHEMA: Final = "nogat-provenance/1"


def entries(path: Path) -> dict[str, Any] | None:
    """Return the blocks of a ``PROVENANCE.json`` by file name.

    Parameters
    ----------
    path : pathlib.Path
        The file, which need not exist.

    Returns
    -------
    dict or None
        ``None`` for a file that is not there or not ``nogat-provenance/1``.
    """
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(document, dict) or document.get("schema") != _SCHEMA:
        return None
    files = document.get("files")
    return files if isinstance(files, dict) else None


def add_entry(path: Path, name: str, block: Mapping[str, Any]) -> None:
    """Write the block of one file, keeping those of the others.

    Parameters
    ----------
    path : pathlib.Path
        The ``PROVENANCE.json``.
    name : str
        The file's name in the same directory.
    block : Mapping
        ``producer``, ``inputs`` and the provider's ``attribution``.

    Raises
    ------
    OSError
        If it cannot be written.
    """
    files = {**(entries(path) or {}), name: dict(block)}
    document = {"schema": _SCHEMA, "files": dict(sorted(files.items()))}
    text = json.dumps(document, ensure_ascii=False, indent=2) + "\n"
    with atomic_output(path) as temporary:
        temporary.write_text(text, encoding="utf-8", newline="\n")
