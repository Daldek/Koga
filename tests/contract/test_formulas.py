"""``docs/FORMULAS.md`` is what the declarations give (Nogat CMP-2.6)."""

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "generate_formulas.py"


def test_the_document_of_the_formulas_is_fresh():
    found = importlib.util.spec_from_file_location("generate_formulas", SCRIPT)
    assert found is not None and found.loader is not None
    module = importlib.util.module_from_spec(found)
    found.loader.exec_module(module)

    assert module.main(["--check"]) == 0
