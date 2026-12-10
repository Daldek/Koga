"""Group ``fields``: the model fields Koga fetches itself (ADR-001, decision 6).

``fields download`` fetches one source of :data:`koga.fields.sources.SOURCES` for a
period and an area into Koga's store (``root``, sidecars ``koga-meta/1``) or as plain
files (``output_dir``); ``check`` plans it offline, with each file's request, values
and estimated size.
"""

from __future__ import annotations

from typing import Final

from szkarpawa import Command, Option

__all__ = ["COMMANDS"]

_SOURCES: Final = ("era5", "cerra", "gtsm", "cmems-phy", "cmems-wav", "cmems-mdt")
_MEANINGS: Final = {
    "era5": "ERA5: hourly 10 m wind (u, v) and mean sea level pressure, 0.25 deg",
    "cerra": "CERRA: hourly 10 m wind speed and direction and pressure, 5.5 km grid",
    "gtsm": "GTSM-ERA5: total water level and surge residual every 10 min, by months",
    "cmems-phy": "Baltic physics reanalysis: daily mean sea level (sla)",
    "cmems-wav": "Baltic wave hindcast: hourly Hm0, Tp, Tm-1,0 and mean direction",
    "cmems-mdt": "Baltic physics reanalysis: mean dynamic topography (static)",
}
_MEANINGS_PL: Final = {
    "era5": "ERA5: godzinowy wiatr na 10 m (u, v) i ciśnienie na poziomie morza, 0,25°",
    "cerra": "CERRA: godzinowa prędkość i kierunek wiatru na 10 m i ciśnienie, 5,5 km",
    "gtsm": "GTSM-ERA5: poziom całkowity i spiętrzenie co 10 min, całymi miesiącami",
    "cmems-phy": "Reanaliza fizyki Bałtyku: dobowy poziom morza (sla)",
    "cmems-wav": "Reanaliza falowania Bałtyku: godzinowe Hm0, Tp, Tm-1,0 i kierunek",
    "cmems-mdt": "Reanaliza fizyki Bałtyku: średnia topografia dynamiczna (stała)",
}

COMMANDS: Final = (
    Command(
        name="fields download",
        operation_id="koga_fields_download",
        summary=(
            "Fetch a model field (ERA5, CERRA, GTSM, Copernicus Marine) into the store"
        ),
        summary_pl=(
            "Pobierz pole modelowe (ERA5, CERRA, GTSM, Copernicus Marine) do magazynu"
        ),
        description=(
            "Fetches `source` for the days `start` to `end` over `bbox` or the extent "
            "of `domain_file`, one file per month, into the store (`root`, sidecars "
            "koga-meta/1) or `output_dir`. `check` plans it offline: files, requests, "
            "values, estimated sizes, credentials."
        ),
        description_pl=(
            "Pobiera `source` za dni od `start` do `end` dla `bbox` albo zasięgu "
            "`domain_file`, plik na miesiąc, do magazynu (`root`, pliki koga-meta/1) "
            "albo `output_dir`. `check` planuje bez sieci: pliki, żądania, liczby "
            "wartości, szacowane rozmiary, poświadczenia."
        ),
        function="koga.operations.fields.fields_download",
        options=(
            Option(
                "source",
                "choice",
                "The field to fetch.",
                "Pole do pobrania.",
                required=True,
                choices=_SOURCES,
                meanings=_MEANINGS,
                meanings_pl=_MEANINGS_PL,
            ),
            Option(
                "start",
                "string",
                "The first day, YYYY-MM-DD (UTC); none for cmems-mdt.",
                "Pierwszy dzień, RRRR-MM-DD (UTC); brak dla cmems-mdt.",
            ),
            Option(
                "end",
                "string",
                "The last day, YYYY-MM-DD (UTC), included.",
                "Ostatni dzień, RRRR-MM-DD (UTC), włącznie.",
            ),
            Option(
                "bbox",
                "number_list",
                "The area min_lon,min_lat,max_lon,max_lat [deg] (EPSG:4326); "
                "instead of domain_file.",
                "Obszar min_lon,min_lat,max_lon,max_lat [deg] (EPSG:4326); zamiast "
                "domain_file.",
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
                path_role="output",
            ),
            Option(
                "output_dir",
                "path",
                "Write plain files into this directory, without sidecars, instead of "
                "the store.",
                "Zapisz zwykłe pliki do tego katalogu, bez plików metadanych, zamiast "
                "do magazynu.",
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
                "Plan without effects or network: each file with its action, request, "
                "values and estimated size, and what the run still needs.",
                "Plan bez skutków i sieci: każdy plik z działaniem, żądaniem, liczbą "
                "wartości i szacowanym rozmiarem oraz czego brakuje do pobrania.",
                default=False,
            ),
        ),
        examples=(
            {
                "source": "era5",
                "domain_file": "configs/baltic.yaml",
                "start": "2023-10-01",
                "end": "2023-10-31",
                "check": True,
            },
            {
                "source": "gtsm",
                "start": "2023-10-01",
                "end": "2023-10-31",
                "check": True,
            },
            {
                "source": "cmems-phy",
                "bbox": [14.0, 53.9, 15.0, 54.5],
                "start": "2017-01-01",
                "end": "2017-01-31",
                "check": True,
            },
        ),
        example_results=(
            {"source": "era5", "mode": "store", "estimated_size_bytes": 45_898_848},
            {"source": "gtsm", "mode": "store", "estimated_size_bytes": 1_597_540_608},
            {"source": "cmems-phy", "mode": "store", "estimated_size_bytes": 160_704},
        ),
        result_schema="koga-fields-download/1",
        rules=(
            "Plan with check first: it needs no network, credentials or extra.",
            "Credentials come from the environment only, never from options.",
        ),
        rules_pl=(
            "Najpierw zaplanuj z check: nie wymaga sieci, poświadczeń ani dodatku.",
            "Poświadczenia pochodzą wyłącznie ze środowiska, nigdy z opcji.",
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
