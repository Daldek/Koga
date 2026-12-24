"""Generate ``docs/FORMULAS.md`` from the declarations of the formulas (Nogat CMP-2.6).

Koga has no Tier A formula yet: the document lists the conventions of its providers'
files, the ``TIER_B`` of ``koga.fields.conventions``.
``tests/contract/test_formulas.py`` compares the file with this output (DEV-10.4).

Usage::

    uv run scripts/generate_formulas.py            # write the file
    uv run scripts/generate_formulas.py --check    # fail when it is stale
"""

import argparse
import sys
from pathlib import Path

from szkarpawa.nogat_formulas import formulas_markdown

from koga.tool import TOOL

DOCUMENT = Path(__file__).resolve().parent.parent / "docs" / "FORMULAS.md"


def document() -> str:
    """Return the text of ``docs/FORMULAS.md``."""
    return formulas_markdown(
        TOOL.formula_specs(), TOOL.tier_b(), title="Formulas of Koga"
    )


def main(argv: list[str] | None = None) -> int:
    """Write the file, or with ``--check`` fail when it is stale."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="do not write")
    if parser.parse_args(argv).check:
        fresh = DOCUMENT.is_file() and DOCUMENT.read_text("utf-8") == document()
        if not fresh:
            print("docs/FORMULAS.md is stale: run scripts/generate_formulas.py")
        return 0 if fresh else 1
    DOCUMENT.write_text(document(), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
