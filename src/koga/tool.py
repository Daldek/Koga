"""The declaration of Koga as a tool on Szkarpawa (:data:`TOOL`).

Koga declares its catalog (one module per command group), its notices, credentials,
renderings and guide once; Szkarpawa makes from it the Python functions of AGI-2.1,
the command line (``koga``), the MCP server (``koga mcp``), the REST server (``koga
server``) and the agent guides. Every name it publishes carries the prefix ``koga``:
``koga-result/1``, ``koga_<group>_<verb>``, ``KOGA_*`` and ``[koga]`` of
``nogat.toml``.
"""

from __future__ import annotations

from typing import Final

from szkarpawa import Tool
from szkarpawa.tool import CONFIG_GROUP, META_GROUP

from koga import __version__
from koga._keys import credential_files
from koga._render import RENDERERS
from koga.catalog.notices import NOTICES
from koga.fields.fetchers import CREDENTIALS
from koga.guide import GUIDE

__all__ = ["TOOL"]

TOOL: Final = Tool(
    name="koga",
    title="Koga",
    version=__version__,
    package="koga",
    ref="koga.tool:TOOL",
    summary=(
        "A model of a sea on Hydraulik's engines, the Baltic first: the configuration "
        "of its domain, the fields that force and check it (ERA5, CERRA, GTSM-ERA5, "
        "Copernicus Marine, E-HYPE) and its store."
    ),
    summary_pl=(
        "Model morza na silnikach Hydraulika, najpierw Bałtyku: konfiguracja jego "
        "domeny, pola, które go wymuszają i sprawdzają (ERA5, CERRA, GTSM-ERA5, "
        "Copernicus Marine, E-HYPE), i jego magazyn."
    ),
    groups=(
        "koga.catalog.domain",
        "koga.catalog.fields",
        "koga.catalog.store",
        CONFIG_GROUP,
        META_GROUP,
    ),
    notices=NOTICES,
    # `config show` of Szkarpawa reports whether a variable is set: here those that
    # name a key file, since a credential's own variable is refused (DEV-13.1).
    credentials=tuple(credential_files(name)[1] for name in CREDENTIALS["cds"]),
    guide=GUIDE,
    renderers=RENDERERS,
    mcp_instructions=(
        "Koga fetches the model fields of a sea into its store: ERA5, CERRA and "
        "GTSM-ERA5 from the Copernicus Climate Data Store (credentials from the user's "
        "key files, never from a call), the native files of Copernicus "
        "Marine's Baltic reanalyses from its public bucket and SMHI's E-HYPE from "
        "Zenodo (no credentials). A domain is a koga-domain/1 YAML file. Plan every "
        "download with check first: it is offline and gives each file's request and "
        "estimated size. Times are UTC; positions are longitude and latitude in "
        "degrees (EPSG:4326)."
    ),
)
"""Koga."""
