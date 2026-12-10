"""Group ``domain``: the configuration of a domain (``koga-domain/1``, ADR-001).

``domain validate`` checks a configuration, from a YAML or JSON file or inline, and
returns it with the file's SHA-256. The later commands of the group (``domain build``:
the domain's mesh and bathymetry from Kartograf's EMODnet, through Hydraulik) come
with the trial model.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from szkarpawa import Command, Option

__all__ = ["COMMANDS", "EXAMPLE_DOMAIN"]

EXAMPLE_DOMAIN: Final[Mapping[str, Any]] = {
    "schema": "koga-domain/1",
    "id": "gdansk-bay",
    "title": "The Gulf of Gdańsk, open to the north",
    "model_crs": "EPSG:4326",
    "extent": {"west": 18.4, "south": 54.3, "east": 19.7, "north": 54.9},
    "open_boundaries": [
        {
            "id": "north",
            "points": [[18.4, 54.9], [19.7, 54.9]],
            "quantity": "water_level",
            "source": "gtsm",
        }
    ],
    "meshes": {"coarse": {"cell_size_m": 2000}},
    "datum": {"name": "BSCD2000(PL-EVRF2007-NH)", "epoch": 2000.0},
}
"""A small valid configuration, the inline example of ``domain validate``."""

COMMANDS: Final = (
    Command(
        name="domain validate",
        operation_id="koga_domain_validate",
        summary="Check a domain configuration (koga-domain/1) and return it",
        summary_pl="Sprawdź konfigurację domeny (koga-domain/1) i zwróć ją",
        description=(
            "Reads `config_file` (YAML or JSON) or the inline `config` and checks it "
            "against the schema koga-domain/1 and the rules beyond it: a non-empty "
            "extent with every position inside, names given once, refinements finer "
            "than their mesh. Returns the configuration and the file's SHA-256."
        ),
        description_pl=(
            "Czyta `config_file` (YAML lub JSON) albo konfigurację `config` i sprawdza "
            "ją ze schematem koga-domain/1 i regułami spoza niego: niepusty zasięg z "
            "każdym punktem w środku, nazwy podane raz, zagęszczenia drobniejsze od "
            "ich siatki. Zwraca konfigurację i SHA-256 pliku."
        ),
        function="koga.operations.domain.domain_validate",
        options=(
            Option(
                "config_file",
                "path",
                "The domain's configuration file, YAML or JSON (koga-domain/1).",
                "Plik konfiguracji domeny, YAML lub JSON (koga-domain/1).",
                path_role="input",
            ),
            Option(
                "config",
                "object",
                "The configuration inline, a JSON object; instead of config_file.",
                "Konfiguracja wprost, obiekt JSON; zamiast config_file.",
            ),
        ),
        one_of=(("config_file",), ("config",)),
        examples=(
            {"config_file": "configs/baltic.yaml"},
            {"config": EXAMPLE_DOMAIN},
        ),
        example_results=(
            {"id": "baltic", "domain": {"model_crs": "EPSG:4326"}},
            {"id": "gdansk-bay", "path": None, "sha256": None},
        ),
        result_schema="koga-domain-validate/1",
        rules=("Fix every entry of details.errors at once, then check again.",),
        rules_pl=("Popraw od razu każdy wpis details.errors, potem sprawdź znowu.",),
        errors=("validation_error", "not_found", "data_error"),
        core=True,
    ),
)
"""The commands of the group ``domain``."""
