"""Group ``fields``: the model fields Koga fetches itself (ADR-001, decision 6).

``fields download`` fetches one source of :data:`koga.fields.sources.SOURCES` for a
period (and, for ERA5, an area) into Koga's store (``root``, sidecars ``koga-meta/1``)
or as plain files (``output_dir``); ``check`` plans it offline, with each file's
request and estimated size.
"""

from __future__ import annotations

from typing import Final

from szkarpawa import Command, Option

__all__ = ["COMMANDS", "PRODUCT"]

_SOURCES: Final = (
    "era5",
    "cerra",
    "gtsm",
    "cmems-phy",
    "cmems-wav",
    "cmems-mdt",
    "ehype",
)
_MEANINGS: Final = {
    "era5": "ERA5: hourly 10 m wind (u, v) and mean sea level pressure, 0.25 deg",
    "cerra": "CERRA: hourly 10 m wind speed and direction and pressure, 5.5 km grid",
    "gtsm": "GTSM-ERA5: total water level and surge residual every 10 min, by months",
    "cmems-phy": "Baltic physics reanalysis: daily native files (sla), whole Baltic",
    "cmems-wav": "Baltic wave hindcast: daily native files of hourly waves",
    "cmems-mdt": "Baltic physics reanalysis: mean dynamic topography (static)",
    "ehype": "E-HYPE river discharge (SMHI): v3.1.8 1961-2019, FLOWS2C-EH 2000-2024",
}
_MEANINGS_PL: Final = {
    "era5": "ERA5: godzinowy wiatr na 10 m (u, v) i ciśnienie na poziomie morza, 0,25°",
    "cerra": "CERRA: godzinowa prędkość i kierunek wiatru na 10 m i ciśnienie, 5,5 km",
    "gtsm": "GTSM-ERA5: poziom całkowity i spiętrzenie co 10 min, całymi miesiącami",
    "cmems-phy": "Reanaliza fizyki Bałtyku: dobowe pliki źródłowe (sla), cały Bałtyk",
    "cmems-wav": "Reanaliza falowania Bałtyku: dobowe pliki źródłowe fal co godzinę",
    "cmems-mdt": "Reanaliza fizyki Bałtyku: średnia topografia dynamiczna (stała)",
    "ehype": "Przepływy rzek E-HYPE (SMHI): v3.1.8 1961-2019, FLOWS2C-EH 2000-2024",
}

PRODUCT: Final = Option(
    "product",
    "choice",
    "The field to fetch.",
    "Pole do pobrania.",
    required=True,
    choices=_SOURCES,
    meanings=_MEANINGS,
    meanings_pl=_MEANINGS_PL,
)
"""The field of a command."""

COMMANDS: Final = (
    Command(
        name="fields download",
        operation_id="koga_fields_download",
        summary=("Fetch a model field (ERA5, CERRA, GTSM, Copernicus Marine, E-HYPE)"),
        summary_pl=(
            "Pobierz pole modelowe (ERA5, CERRA, GTSM, Copernicus Marine, E-HYPE)"
        ),
        description=(
            "Fetches `product` for the days `start` to `end` (ERA5 over `bbox` or the "
            "extent of `domain_file`), a file per month, day or record, into the store "
            "(`root`, sidecars koga-meta/1) or `output_dir`. `check` plans offline: "
            "files, requests, estimated sizes, credentials."
        ),
        description_pl=(
            "Pobiera `product` za dni od `start` do `end` (ERA5 dla `bbox` albo "
            "zasięgu `domain_file`), plik na miesiąc, dzień lub rekord, do magazynu "
            "(`root`, pliki koga-meta/1) albo `output_dir`. `check` planuje bez sieci: "
            "pliki, żądania, szacowane rozmiary, poświadczenia."
        ),
        function="koga.operations.fields.fields_download",
        options=(
            PRODUCT,
            Option(
                "start",
                "string",
                "The first day, YYYY-MM-DD (UTC); none for cmems-mdt.",
                "Pierwszy dzień, RRRR-MM-DD (UTC); brak dla cmems-mdt.",
                format="date",
            ),
            Option(
                "end",
                "string",
                "The last day, YYYY-MM-DD (UTC), included.",
                "Ostatni dzień, RRRR-MM-DD (UTC), włącznie.",
                format="date",
            ),
            Option(
                "bbox",
                "number_list",
                "The area of ERA5, min_lon,min_lat,max_lon,max_lat [deg] (EPSG:4326); "
                "the other products are served whole. Not with domain_file.",
                "Obszar ERA5, min_lon,min_lat,max_lon,max_lat [deg] (EPSG:4326); "
                "pozostałe produkty są w całości. Nie z domain_file.",
                unit="deg",
            ),
            Option(
                "domain_file",
                "path",
                "A domain configuration (koga-domain/1) whose extent is the area; "
                "instead of bbox.",
                "Konfiguracja domeny (koga-domain/1), której zasięg jest obszarem; "
                "zamiast bbox.",
                path_role="input",
            ),
            Option(
                "root",
                "path",
                "The store root; by default KOGA_ROOT, [koga] root of nogat.toml, then "
                "<data_dir>/koga. Not with output_dir.",
                "Katalog magazynu; domyślnie KOGA_ROOT, [koga] root z nogat.toml, "
                "potem <data_dir>/koga. Nie z output_dir.",
                path_role="root",
            ),
            Option(
                "output_dir",
                "path",
                "Write plain files into this directory instead of the store; "
                "PROVENANCE.json beside them says where each comes from.",
                "Zapisz zwykłe pliki do tego katalogu zamiast do magazynu; "
                "PROVENANCE.json obok mówi, skąd pochodzi każdy z nich.",
                path_role="output",
            ),
            Option(
                "force",
                "boolean",
                "Store: fetch the stored files again (a new version or unchanged); "
                "plain: replace existing files.",
                "Magazyn: pobierz zapisane pliki ponownie (nowa wersja albo bez "
                "zmian); zwykłe pliki: zastąp istniejące.",
                default=False,
            ),
            Option(
                "check",
                "boolean",
                "Plan without effects or network: each file with its action, request "
                "and estimated size, and what the run still needs.",
                "Plan bez skutków i sieci: każdy plik z działaniem, żądaniem i "
                "szacowanym rozmiarem oraz czego brakuje do pobrania.",
                default=False,
            ),
        ),
        at_most_one=(("bbox", "domain_file"),),
        examples=(
            {
                "product": "era5",
                "domain_file": "configs/baltic.yaml",
                "start": "2023-10-01",
                "end": "2023-10-31",
                "check": True,
            },
            {
                "product": "gtsm",
                "start": "2023-10-01",
                "end": "2023-10-31",
                "check": True,
            },
            {
                "product": "cmems-phy",
                "start": "2017-01-01",
                "end": "2017-01-03",
                "check": True,
            },
            {
                "product": "ehype",
                "start": "1990-01-01",
                "end": "1990-12-31",
                "check": True,
            },
        ),
        example_results=(
            {"source": "era5", "mode": "store", "estimated_size_bytes": 45_898_848},
            {"source": "gtsm", "mode": "store", "estimated_size_bytes": 1_597_540_608},
            {
                "source": "cmems-phy",
                "mode": "store",
                "estimated_size_bytes": 138_000_000,
            },
            {"source": "ehype", "mode": "store", "estimated_size_bytes": 904_788_943},
        ),
        result_schema="koga-fields-download/1",
        rules=(
            "Plan with check first: it needs no network, credentials or extra.",
            "Credentials come from key files only, never from options or environment "
            "values.",
        ),
        rules_pl=(
            "Najpierw zaplanuj z check: nie wymaga sieci, poświadczeń ani dodatku.",
            "Poświadczenia pochodzą wyłącznie z plików kluczy, nigdy z opcji ani "
            "wartości w środowisku.",
        ),
        errors=(
            "validation_error",
            "not_found",
            "conflict",
            "source_unavailable",
            "missing_dependency",
            "data_error",
            "store_unavailable",
            "io_error",
            "forbidden",
            "no_data",
        ),
        network=True,
        served=False,
    ),
)
"""The commands of the group ``fields``."""
