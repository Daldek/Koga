"""Group ``store``: Koga's store (Nogat DEV §19, ADR-001, decision 3).

``store init`` makes a directory Koga's store by writing its marker
``koga-store.json``: a new or empty directory, or one that holds only Koga's layout
and lost its marker (Nogat DEV-19.13). A write creates the store by itself; ``store
init`` is for a root chosen ahead and for the repair that ``store_unavailable`` names.
``store versions`` names the current version of every stored file (Nogat DAT-8.2).
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from szkarpawa import Command, Option

from koga.catalog.fields import PRODUCT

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
                path_role="root",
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
    Command(
        name="store versions",
        operation_id="koga_store_versions",
        summary="Name the current version of every file in Koga's store",
        summary_pl="Podaj bieżącą wersję każdego pliku w magazynie Kogi",
        description=(
            "Lists each stored file with its current version, the one downloaded last: "
            "the directory below the root, the dataset, the SHA-256 and the moment of "
            "download. The path without a version is only a link; `link` says whether "
            "it holds the current version. Works on a read-only copy of a store too. "
            "A broken current version is `data_error`."
        ),
        description_pl=(
            "Podaje każdy plik magazynu z jego bieżącą wersją, czyli pobraną ostatnio: "
            "katalog poniżej katalogu magazynu, zbiór danych, SHA-256 i chwilę "
            "pobrania. Ścieżka bez wersji jest tylko dowiązaniem; `link` mówi, czy "
            "wskazuje bieżącą wersję. Działa także na kopii magazynu tylko do odczytu. "
            "Uszkodzona bieżąca wersja to `data_error`."
        ),
        function="koga.operations.store.store_versions",
        options=(
            replace(
                PRODUCT,
                required=False,
                description="Only the files of this field.",
                description_pl="Tylko pliki tego pola.",
            ),
            Option(
                "root",
                "path",
                "The store root; by default KOGA_ROOT, [koga] root of nogat.toml, then "
                "<data_dir>/koga.",
                "Katalog magazynu; domyślnie KOGA_ROOT, [koga] root z nogat.toml, "
                "potem <data_dir>/koga.",
                path_role="input",
            ),
        ),
        examples=({"root": "/srv/data/koga", "product": "era5"},),
        example_results=(
            {
                "versions": [
                    {
                        "provider": "C3S",
                        "dataset": "global.c3s.era5_single_levels",
                        "link": "ok",
                    }
                ]
            },
        ),
        result_schema="koga-store-versions/1",
        rules=("Read the file under `version`, not the link under `slot`.",),
        rules_pl=("Czytaj plik z `version`, nie dowiązanie ze `slot`.",),
        errors=(
            "validation_error",
            "not_found",
            "data_error",
            "store_unavailable",
            "forbidden",
        ),
        served=False,
    ),
)
"""The commands of the group ``store``."""
