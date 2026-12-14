"""Group ``store``: Koga's store (Nogat DEV §19, ADR-001, decision 3).

``store init`` makes a directory Koga's store by writing its marker
``koga-store.json``: a new or empty directory, or one that holds only Koga's layout
and lost its marker (Nogat DEV-19.13). A write creates the store by itself; ``store
init`` is for a root chosen ahead and for the repair that ``store_unavailable`` names.
"""

from __future__ import annotations

from typing import Final

from szkarpawa import Command, Option

__all__ = ["COMMANDS"]

COMMANDS: Final = (
    Command(
        name="store init",
        operation_id="koga_store_init",
        summary="Make a directory Koga's store: check it and write koga-store.json",
        summary_pl="Uczyń katalog magazynem Kogi: sprawdź go i zapisz koga-store.json",
        description=(
            "Writes the marker into `root` (by default the store root of the "
            "settings) when it is new, empty or holds only Koga's layout; refuses a "
            "directory with other files or with another tool's store around or inside "
            "it. A root that is already Koga's store stays unchanged."
        ),
        description_pl=(
            "Zapisuje znacznik w `root` (domyślnie katalog magazynu z ustawień), gdy "
            "jest nowy, pusty albo ma tylko układ Kogi; odrzuca katalog z innymi "
            "plikami albo z magazynem innego narzędzia wokół lub wewnątrz. Katalog, "
            "który już jest magazynem Kogi, zostaje bez zmian."
        ),
        function="koga.operations.store.store_init",
        options=(
            Option(
                "root",
                "path",
                "The store root; by default KOGA_ROOT, [koga] root of nogat.toml, then "
                "<data_dir>/koga.",
                "Katalog magazynu; domyślnie KOGA_ROOT, [koga] root z nogat.toml, "
                "potem <data_dir>/koga.",
                path_role="output",
            ),
            Option(
                "check",
                "boolean",
                "Plan without effects: the marker and its action.",
                "Plan bez skutków: znacznik i jego działanie.",
                default=False,
            ),
        ),
        examples=({"root": "/srv/data/koga", "check": True},),
        example_results=({"targets": [{"option": "root", "action": "write"}]},),
        result_schema="koga-store-init/1",
        rules=("Plan with check first.",),
        rules_pl=("Najpierw zaplanuj z check.",),
        errors=("validation_error", "conflict", "data_error", "io_error", "forbidden"),
        served=False,
    ),
)
"""The commands of the group ``store``."""
