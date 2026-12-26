"""The agent guide of Koga: its texts, flows and the place of its templates.

Szkarpawa renders ``AGENTS.md``, ``llms.txt`` and the compact block for a consumer's
``AGENTS.md`` from the templates of ``koga/_data/agents`` and from the catalog
(``koga commands guide --format agents|llms|agents-md-block``); this module gives what
only Koga can say. The guides in the repository's root are derived files: regenerate
them, never edit them by hand.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final

from szkarpawa import Flow, Guide, Step

__all__ = ["GUIDE"]

_BALTIC: Final = "/srv/data/koga/baltic.yaml"
"""The Baltic's domain, ``configs/baltic.yaml`` of the repository."""
_ERA5: Final[Mapping[str, object]] = {
    "product": "era5",
    "domain_file": _BALTIC,
    "start": "2023-10-01",
    "end": "2023-10-31",
    "check": True,
}
_EXAMPLE: Final[tuple[str, Mapping[str, object]]] = ("fields download", _ERA5)

GUIDE: Final = Guide(
    templates=("koga", "_data", "agents"),
    group_titles={
        "domain": "The configuration of a domain",
        "fields": "The model fields Koga fetches",
        "store": "Koga's store",
        "config": "Effective settings",
        "commands": "The command catalog and this guide",
    },
    principles=(
        "**Discover, do not guess:** `{cmd:commands list}` lists the commands, "
        "`{cmd:commands schema}` (option `{opt:command}`) gives options, units, bounds "
        "and examples; in MCP use `tools/list`.",
        "**Plan before you fetch:** `{cmd:fields download}` with `{opt:check}` is "
        "offline and lists each file, its request and estimated size, and the "
        "credentials and extra the run still needs; a month of GTSM-ERA5 is over a "
        "gigabyte, a day of the wave hindcast's native files about 210 MB.",
        "**Credentials from key files only:** the Climate Data Store needs the user's "
        "koga-cdsapi-url.key and koga-cdsapi-key.key (`credentials[].files` of a "
        "plan); Copernicus Marine's public files and E-HYPE on Zenodo need none. "
        "Never put a key in options, files of a call or the environment, and never "
        "open a key file.",
        "**Conventions:** times are UTC; positions are longitude and latitude in "
        "degrees (EPSG:4326); a level names its system (`vertical_crs`) and epoch.",
        "**Errors by code:** decide by `code`, `details.option` and `details.reason` "
        "(or the exit code), fix the call as `hint` says and call again; never "
        "present an error as a result.",
        "**Absolute paths in allowed directories:** MCP refuses (`forbidden`) files "
        "outside `--allow-dir`, and a default store root outside them.",
        "**Read `notices`:** a period widened to whole months, an area not applied, a "
        "record served whole or under embargo, files already stored; pass them on.",
    ),
    error_advice={
        "validation_error": "wrong or missing option: fix `details.option` (`hint`)",
        "not_found": "a missing input file (`path_missing`)",
        "conflict": "a file or the store root is taken: see `details.reason`",
        "source_unavailable": "the provider failed: try again later (`details.error`)",
        "missing_dependency": "extra cds missing: install it (`hint`)",
        "data_error": "malformed file: see `details.path`, `details.errors`",
        "store_unavailable": "a root without its marker: `koga store init` (`hint`)",
        "io_error": "output not written or key file unusable: check `details.path`",
        "forbidden": "credentials missing or refused, or a path outside allowed dirs",
        "calculation_error": "valid input, no result: change the data",
        "no_data": "period or area outside the source: see `details.reason`",
        "unsupported": "the combination is not supported: change it",
        "cancelled": "interrupted (Ctrl+C): nothing half written; run again",
        "terminated": "ended by SIGTERM: nothing half written; run again",
        "internal_error": "bug in Koga: report command, options, version",
    },
    example=_EXAMPLE,
    block_commands=(
        ("commands list", {}),
        ("commands schema", {"command": "fields download"}),
        _EXAMPLE,
    ),
    flows=(
        Flow(
            "Check the configuration of a domain",
            "A domain is a koga-domain/1 YAML file (`configs/baltic.yaml` in Koga's "
            "repository): its extent, open boundaries, meshes, system of heights and "
            "output points.",
            (
                Step(
                    "the configuration as read with its `sha256`, or every problem "
                    "in `details.errors`.",
                    "domain validate",
                    {"config_file": _BALTIC},
                ),
            ),
        ),
        Flow(
            "Plan the forcing of a month, then fetch it",
            "ERA5's wind and pressure over the domain's extent, a file per month; "
            "the run, without check, needs the key files of CDSAPI_URL and CDSAPI_KEY "
            "and the extra cds.",
            (
                Step(
                    "each file with its request and estimated size (`units`, "
                    "`estimated_size_bytes`) and what the run needs (`credentials`, "
                    "`dependency`).",
                    "fields download",
                    dict(_ERA5),
                ),
            ),
        ),
        Flow(
            "Plan the boundary levels of GTSM-ERA5",
            "GTSM-ERA5 is served by whole months at every output location (about "
            "44,734 points worldwide), so a month is large; the baseline and the "
            "Skagerrak boundary read it.",
            (
                Step(
                    "the months fetched (`units`) and their size "
                    "(`estimated_size_bytes`).",
                    "fields download",
                    {
                        "product": "gtsm",
                        "start": "2017-01-01",
                        "end": "2017-01-31",
                        "check": True,
                    },
                ),
            ),
        ),
        Flow(
            "Prepare the store",
            "The store root comes from KOGA_ROOT, `[koga] root` of nogat.toml or "
            "`<data_dir>/koga`; a first download creates it, `store init` prepares "
            "it ahead.",
            (
                Step(
                    "the marker to write (`targets`).",
                    "store init",
                    {"root": "/srv/data/koga", "check": True},
                ),
            ),
        ),
    ),
)
"""The guide of Koga."""
