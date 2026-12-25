"""The sources of Koga's fields: each declared once (ADR-001, decisions 6, 9 and 10).

A source is one product of a provider with the variables Koga needs from it, its
grid or files, its coverage in time and its licence. Koga fetches seven, through
three services, none of them a copyleft library (decided 2026-12-10):

=============  =========================================================  ===========
source         provider's data                                            service
=============  =========================================================  ===========
``era5``       CDS ``reanalysis-era5-single-levels``: hourly u10, v10,    ``cds``
               msl, 0.25°, cut to the area
``cerra``      CDS ``reanalysis-cerra-single-levels``: 10 m wind speed    ``cds``
               and direction and msl, the 3-hourly analyses and their
               1 h and 2 h forecasts, the whole grid (1069 x 1069)
``gtsm``       CDS ``sis-water-level-change-timeseries-cmip6``,           ``cds``
               reanalysis v3: total level and surge every 10 minutes,
               whole months, every output location
``cmems-phy``  Copernicus Marine ``cmems_mod_bal_phy_my_P1D-m_202303``:   ``s3``
               the daily native files of the whole Baltic (sla and
               every other variable)
``cmems-wav``  Copernicus Marine ``cmems_mod_bal_wav_my_PT1H-i_202411``:  ``s3``
               the daily native files of hourly waves (VHM0, VTPK,
               VTM10, VMDR and the rest)
``cmems-mdt``  Copernicus Marine ``cmems_mod_bal_phy_my_static_202303``:  ``s3``
               the mean dynamic topography, one static file
``ehype``      SMHI's E-HYPE on Zenodo, CC BY 4.0: v3.1.8 for             ``zenodo``
               1960-2018, FLOWS2C-EH (v4.3.2) for 2000-2024
=============  =========================================================  ===========

``cds`` needs the user's token (``CDSAPI_URL``, ``CDSAPI_KEY``) and the extra ``cds``;
``s3`` reads Copernicus Marine's public bucket anonymously, as Obserwator reads its
in situ files, and ``zenodo`` the open files of a record: both need neither
credentials nor an extra. The identifiers, coverage and the native files' names and
typical sizes are those of the providers' catalogues and buckets on 2026-12-10; a
dataset is pinned by its version, so a new version is a change of Koga.
"""

from __future__ import annotations

import datetime as dt
import math
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from typing import Any, Final, Literal

__all__ = [
    "S3_BASE",
    "SOURCES",
    "ZENODO_API",
    "Axis",
    "FieldSource",
    "Licence",
    "Native",
    "Part",
    "Record",
    "RecordFile",
    "credit_lines",
]

S3_BASE: Final = "https://s3.waw3-1.cloudferro.com"
"""Copernicus Marine's public S3 endpoint (its native files, read anonymously)."""
ZENODO_API: Final = "https://zenodo.org/api/records"
"""Zenodo's API of records."""
_C3S_DISCLAIMER: Final = (
    "Neither the European Commission nor ECMWF is responsible for any use that may "
    "be made of the Copernicus information or data it contains."
)
_CC_BY: Final = "https://creativecommons.org/licenses/by/4.0/"
_CMEMS_TERMS: Final = (
    "https://marine.copernicus.eu/user-corner/service-commitments-and-licence"
)


_MONTHS: Final = (
    *("JAN", "FEB", "MAR", "APR", "MAY", "JUN"),
    *("JUL", "AUG", "SEP", "OCT", "NOV", "DEC"),
)
_CREDIT_CMEMS: Final = (
    "Generated using E.U. Copernicus Marine Service Information; https://doi.org/{doi}"
)
_CREDIT_C3S: Final = (
    "Contains modified Copernicus Climate Change Service information {{years}}. "
    "Neither the European Commission nor ECMWF is responsible for any use that may be "
    "made of the Copernicus information or data it contains"
)
_CREDIT_CDS: Final = (
    "Źródło danych: {citation} (Accessed on {{accessed}}), licencja CC BY 4.0 "
    f"({_CC_BY})"
)
_CREDIT_SMHI: Final = (
    "Źródło danych: {citation}, Sveriges meteorologiska och hydrologiska institut "
    f"(SMHI), licencja CC BY 4.0 ({_CC_BY})"
)


def credit_lines(credits: tuple[str, ...], days: Collection[dt.date]) -> list[str]:
    """Return the lines a provider requires with files downloaded on ``days``.

    Parameters
    ----------
    credits : tuple of str
        The lines of a source or a record (:attr:`FieldSource.credits`), with
        ``{years}`` and ``{accessed}`` for the days of the download.
    days : collection of datetime.date
        The days in UTC, at least one.

    Returns
    -------
    list of str
        The lines OM, CS and CD, or EH, of Nogat DEV §20.

    Examples
    --------
    >>> days = [dt.date(2026, 12, 10), dt.date(2027, 1, 2)]
    >>> credit_lines(("{years}", "{accessed}"), days)
    ['2026–2027', '10-DEC-2026 – 02-JAN-2027']
    """
    ends = sorted({min(days), max(days)})
    years = "–".join(str(year) for year in sorted({day.year for day in ends}))
    accessed = " – ".join(
        f"{day.day:02d}-{_MONTHS[day.month - 1]}-{day.year}" for day in ends
    )
    return [line.format(years=years, accessed=accessed) for line in credits]


@dataclass(frozen=True)
class Axis:
    """A regular axis of a grid: ``count`` nodes from ``first`` by ``step`` [deg].

    Attributes
    ----------
    first : float
        The first node [deg].
    step : float
        The distance between nodes [deg].
    count : int
        The number of nodes.
    """

    first: float
    step: float
    count: int

    def nodes(self, low: float, high: float) -> int:
        """Return the number of nodes inside ``[low, high]`` [deg].

        Parameters
        ----------
        low, high : float
            The interval [deg], ``low <= high``.

        Returns
        -------
        int
            The nodes ``first + i * step`` with ``0 <= i < count`` in the interval.

        Examples
        --------
        >>> Axis(-90.0, 0.25, 721).nodes(53.0, 66.0)
        53
        """
        start = max(0, math.ceil((low - self.first) / self.step - 1e-9))
        stop = min(self.count - 1, math.floor((high - self.first) / self.step + 1e-9))
        return max(0, stop - start + 1)


@dataclass(frozen=True)
class Licence:
    """The licence of a source and the credit its provider asks for.

    Attributes
    ----------
    id : str
        The licence's identifier (SPDX where it has one).
    url : str
        The terms.
    attribution : str
        The credit; ``{year}`` stands for the year of the download.
    """

    id: str
    url: str
    attribution: str

    def to_dict(self, year: int) -> dict[str, str]:
        """Return ``{id, attribution, url}`` of a sidecar (DEV-19.16).

        Parameters
        ----------
        year : int
            The year of the download, for the credit.

        Returns
        -------
        dict
            The licence object.
        """
        return {
            "id": self.id,
            "attribution": self.attribution.format(year=year),
            "url": self.url,
        }


@dataclass(frozen=True)
class Part:
    """One file of a unit: a source is fetched in one part, CERRA in two.

    Attributes
    ----------
    name : str or None
        ``analysis`` or ``forecast`` for CERRA; ``None`` for a source of one part.
    steps_per_day : int
        Time steps of each variable per day.
    parameters : Mapping
        The request parameters of the part, added to those of the unit.
    """

    name: str | None
    steps_per_day: int
    parameters: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Native:
    """The native files of a Copernicus Marine dataset in its public bucket.

    Attributes
    ----------
    bucket : str
        The bucket (``mdl-native-11``).
    prefix : str
        The dataset's directory in it.
    pattern : str
        A day's file below it, with ``{year}``, ``{month}`` and ``{day}``; for a
        static field its one file.
    size_bytes : int
        A file's size [B]: exact for a static field, else the typical size of a day's
        file in the bucket on 2026-12-10 (an estimate).
    """

    bucket: str
    prefix: str
    pattern: str
    size_bytes: int

    def key(self, day: dt.date | None) -> str:
        """Return the key of a day's file (``None`` for a static field's file)."""
        if day is None:
            return self.prefix + self.pattern
        return self.prefix + self.pattern.format(
            year=day.year, month=day.month, day=day.day
        )


@dataclass(frozen=True)
class RecordFile:
    """A file of a Zenodo record that Koga fetches.

    Attributes
    ----------
    label : str
        Its part of Koga's file name.
    key : str or None
        Its name in the record; ``None`` for the record's archive of every file
        (``files-archive``), when the names are not published yet.
    extension : str
        ``.zip`` or ``.nc``.
    size_bytes : int or None
        Its size in the record [B]; ``None`` when unknown.
    """

    label: str
    key: str | None
    extension: str
    size_bytes: int | None


@dataclass(frozen=True)
class Record:
    """A Zenodo record of a source served as whole files.

    Attributes
    ----------
    id : str
        Its name in Koga (``v3.1.8``, ``flows2c-eh``), its store directory.
    title : str
        The record's title.
    record : str
        Zenodo's identifier of the record.
    doi : str
        Its DOI.
    dataset : str
        The dataset key of its sidecars (DEV-19.16).
    first_day, last_day : datetime.date
        The days it covers.
    available_from : datetime.date or None
        The first day its files are open (the end of an embargo); ``None`` for an
        open record.
    citation : str
        The citation its licence asks for.
    credits : tuple of str
        The line a product with its data carries (EH of Nogat DEV §20).
    files : tuple of RecordFile
        The files Koga fetches.
    """

    id: str
    title: str
    record: str
    doi: str
    dataset: str
    first_day: dt.date
    last_day: dt.date
    available_from: dt.date | None
    citation: str
    credits: tuple[str, ...]
    files: tuple[RecordFile, ...]

    @property
    def licence(self) -> Licence:
        """Licence: CC BY 4.0 with the record's citation."""
        return Licence("CC-BY-4.0", _CC_BY, self.citation)

    def url(self, file: RecordFile) -> str:
        """Return the address of a file, or of the archive of every file."""
        if file.key is None:
            return f"{ZENODO_API}/{self.record}/files-archive"
        return f"{ZENODO_API}/{self.record}/files/{file.key}/content"


@dataclass(frozen=True)
class FieldSource:
    """A source of Koga's fields.

    Attributes
    ----------
    id : str
        The name of the source in Koga (``era5``), its store directory
        ``fields/<id>/``.
    title : str
        What Koga takes from it.
    service : {"cds", "s3", "zenodo"}
        The Climate Data Store, Copernicus Marine's public bucket or Zenodo.
    provider : str
        The provider's short name (``C3S``, ``CMEMS``, ``SMHI``).
    dataset : str
        The dataset key ``<scope>.<provider>.<name>`` of the sidecars (DEV-19.16);
        a source served by records gives each record's.
    country : str
        ``GLOBAL`` or ``EU``.
    provider_dataset : str
        The provider's identifier of the dataset.
    provider_title : str
        The provider's title of the dataset.
    doi : str
        The DOI of the dataset or product.
    licence : Licence
        Its licence (a record's own for a source served by records).
    credits : tuple of str
        The lines a product with its data carries (Nogat DEV §20), for
        :func:`credit_lines`; a record's own for a source served by records.
    variables : tuple of str
        The variables Koga uses, in the provider's names.
    parts : tuple of Part
        The files of a month (CERRA's analyses and forecasts).
    first_day : datetime.date or None
        The first day the source covers; ``None`` for a static field.
    last_day : datetime.date or None
        The last day of a source that is no longer extended; ``None`` for one the
        provider extends.
    lat, lon : Axis or None
        The grid of a source cut to an area (ERA5).
    whole : int or None
        The points of a source served whole; ``None`` for one cut to an area.
    coverage : str
        What a source served whole covers, for its notice.
    months_only : bool
        The provider serves whole calendar months (GTSM-ERA5).
    extension : str
        The file's extension, ``.nc`` (NetCDF) or ``.zip`` (a ZIP archive).
    native : Native or None
        The native files of a Copernicus Marine dataset.
    records : tuple of Record
        The Zenodo records of a source served by records, oldest first.
    from_first_hour : bool
        A day's native file holds the hours 01:00 to 00:00 of the next day, so 00:00
        of a day is in the file of the day before (the Baltic wave hindcast).
    """

    id: str
    title: str
    service: Literal["cds", "s3", "zenodo"]
    provider: str
    dataset: str
    country: str
    provider_dataset: str
    provider_title: str
    doi: str
    licence: Licence
    credits: tuple[str, ...]
    variables: tuple[str, ...]
    parts: tuple[Part, ...]
    first_day: dt.date | None
    last_day: dt.date | None = None
    lat: Axis | None = None
    lon: Axis | None = None
    whole: int | None = None
    coverage: str = ""
    months_only: bool = False
    extension: str = ".nc"
    native: Native | None = None
    records: tuple[Record, ...] = ()
    from_first_hour: bool = False

    @property
    def static(self) -> bool:
        """bool: the field has no time (a mean dynamic topography)."""
        return self.first_day is None

    @property
    def by_area(self) -> bool:
        """bool: the request takes an area; ``False`` for a source served whole."""
        return self.whole is None


def _c3s(title: str, doi: str) -> Licence:
    return Licence(
        "CC-BY-4.0",
        _CC_BY,
        "Generated using Copernicus Climate Change Service information {year}; "
        f"{title}, Copernicus Climate Change Service (C3S) Climate Data Store (CDS), "
        f"DOI: {doi}. {_C3S_DISCLAIMER}",
    )


def _cmems(doi: str) -> Licence:
    return Licence(
        "Copernicus-Marine-Service",
        _CMEMS_TERMS,
        "Generated using E.U. Copernicus Marine Service Information; "
        f"https://doi.org/{doi}",
    )


def _c3s_credits(citation: str) -> tuple[str, ...]:
    return (_CREDIT_C3S.format(), _CREDIT_CDS.format(citation=citation))


def _cmems_credits(doi: str) -> tuple[str, ...]:
    return (_CREDIT_CMEMS.format(doi=doi),)


_HOURS: Final = tuple(f"{hour:02d}:00" for hour in range(24))
_CYCLES: Final = tuple(f"{hour:02d}:00" for hour in range(0, 24, 3))
_CDS: Final = "Copernicus Climate Change Service (C3S) Climate Data Store (CDS)"
_ERA5_TITLE: Final = "ERA5 hourly data on single levels from 1940 to present"
_CERRA_TITLE: Final = (
    "CERRA sub-daily regional reanalysis data for Europe on single levels from 1984 to "
    "present"
)
_GTSM_TITLE: Final = (
    "Global sea level change time series from 1950 to 2050 derived from reanalysis and "
    "high resolution CMIP6 climate projections"
)
_BAL_PHY: Final = "native/BALTICSEA_MULTIYEAR_PHY_003_011/"
_BAL_WAV: Final = "native/BALTICSEA_MULTIYEAR_WAV_003_015/"
_BALTIC: Final = "the whole Baltic grid of the reanalysis (its native files)"
_V318: Final = Record(
    id="v3.1.8",
    title=(
        "Daily runoff and nutrient loads for the North Sea and the Baltic Sea based on "
        "modelling and observations for the period 1961 to 2019 and adapted to "
        "NEMO-SCOBI"
    ),
    record="10185658",
    doi="10.5281/zenodo.10185658",
    dataset="eu.smhi.ehype_runoff_nemo_nordic",
    # The years of its files; the description on Zenodo says 1961 to 2019.
    first_day=dt.date(1960, 1, 1),
    last_day=dt.date(2018, 12, 31),
    available_from=None,
    citation=(
        "Ruvalcaba Baroni, I. (2024). Daily runoff and nutrient loads for the North "
        "Sea and the Baltic Sea based on modelling and observations for the period "
        "1961 to 2019 and adapted to NEMO-SCOBI (Version 0.1) [Data set]. Zenodo. "
        "https://doi.org/10.5281/zenodo.10185658"
    ),
    credits=(
        _CREDIT_SMHI.format(
            citation=(
                "Ruvalcaba Baroni, I. (2024): Daily runoff and nutrient loads for the "
                "North Sea and the Baltic Sea based on modelling and observations for "
                "the period 1961 to 2019 and adapted to NEMO-SCOBI (0.1). Zenodo, "
                "DOI: 10.5281/zenodo.10185658"
            )
        ),
    ),
    files=(
        RecordFile("runoff-loads", "zip_eypeDecVar.zip", ".zip", 902_198_171),
        RecordFile("nemo-nordic-grid", "area_NEMO-Nordic.nc", ".nc", 2_590_772),
    ),
)
_FLOWS2C: Final = Record(
    id="flows2c-eh",
    title=(
        "FLOWS2C-EH: E-HYPE (v4.3.2) dataset 2000-2024 - daily river water, nutrient, "
        "sediment flows and water temperature at Europe's coastal outlets"
    ),
    record="21874531",
    doi="10.5281/zenodo.21874531",
    dataset="eu.smhi.ehype_flows2c_eh",
    first_day=dt.date(2000, 1, 1),
    last_day=dt.date(2024, 12, 31),
    available_from=dt.date(2027, 1, 1),
    citation=(
        "Terskii, P., Bartosova, A., Du, Y., & Pechlivanidis, I. (2026). FLOWS2C-EH: "
        "E-HYPE (v4.3.2) dataset 2000-2024 - daily river water, nutrient, sediment "
        "flows and water temperature at Europe's coastal outlets (Version 4.3.2) "
        "[Data set]. Zenodo. https://doi.org/10.5281/zenodo.21874531"
    ),
    credits=(
        _CREDIT_SMHI.format(
            citation=(
                "Terskii, P., Bartosova, A., Du, Y., Pechlivanidis, I. (2026): "
                "FLOWS2C-EH: E-HYPE (v4.3.2) dataset 2000-2024 - daily river water, "
                "nutrient, sediment flows and water temperature at Europe's coastal "
                "outlets (4.3.2). Zenodo, DOI: 10.5281/zenodo.21874531"
            )
        ),
    ),
    files=(RecordFile("all-files", None, ".zip", None),),
)

SOURCES: Final[Mapping[str, FieldSource]] = {
    source.id: source
    for source in (
        FieldSource(
            id="era5",
            title="ERA5: hourly 10 m wind and mean sea level pressure",
            service="cds",
            provider="C3S",
            dataset="global.c3s.era5_single_levels",
            country="GLOBAL",
            provider_dataset="reanalysis-era5-single-levels",
            provider_title=_ERA5_TITLE,
            doi="10.24381/cds.adbb2d47",
            licence=_c3s(_ERA5_TITLE, "10.24381/cds.adbb2d47"),
            credits=_c3s_credits(
                "Hersbach, H., Bell, B., Berrisford, P., Biavati, G., Horányi, A., "
                "Muñoz Sabater, J., Nicolas, J., Peubey, C., Radu, R., Rozum, I., "
                "Schepers, D., Simmons, A., Soci, C., Dee, D., Thépaut, J-N. (2023): "
                f"{_ERA5_TITLE}. {_CDS}, DOI: 10.24381/cds.adbb2d47"
            ),
            variables=(
                "10m_u_component_of_wind",
                "10m_v_component_of_wind",
                "mean_sea_level_pressure",
            ),
            parts=(Part(None, 24, {"time": list(_HOURS)}),),
            first_day=dt.date(1940, 1, 1),
            lat=Axis(-90.0, 0.25, 721),
            lon=Axis(-180.0, 0.25, 1441),
        ),
        FieldSource(
            id="cerra",
            title=(
                "CERRA: hourly 10 m wind speed and direction and mean sea level "
                "pressure from the 3-hourly analyses and their 1 h and 2 h forecasts"
            ),
            service="cds",
            provider="C3S",
            dataset="eu.c3s.cerra_single_levels",
            country="EU",
            provider_dataset="reanalysis-cerra-single-levels",
            provider_title=_CERRA_TITLE,
            doi="10.24381/cds.622a565a",
            licence=_c3s(_CERRA_TITLE, "10.24381/cds.622a565a"),
            credits=_c3s_credits(
                "Schimanke S., Ridal M., Le Moigne P., Berggren L., Undén P., "
                "Randriamampianina R., Andrea U., Bazile E., Bertelsen A., Brousseau "
                "P., Dahlgren P., Edvinsson L., El Said A., Glinton M., Hopsch S., "
                "Isaksson L., Mladek R., Olsson E., Verrelle A., Wang Z.Q., (2021): "
                f"{_CERRA_TITLE}. {_CDS}, DOI: 10.24381/cds.622a565a"
            ),
            variables=(
                "10m_wind_speed",
                "10m_wind_direction",
                "mean_sea_level_pressure",
            ),
            parts=(
                Part(
                    "analysis",
                    8,
                    {"product_type": "analysis", "time": list(_CYCLES)},
                ),
                Part(
                    "forecast",
                    16,
                    {
                        "product_type": "forecast",
                        "time": list(_CYCLES),
                        "leadtime_hour": ["1", "2"],
                    },
                ),
            ),
            first_day=dt.date(1984, 9, 1),
            whole=1069 * 1069,
            coverage="the whole CERRA grid, 1069 x 1069 points of 5.5 km",
        ),
        FieldSource(
            id="gtsm",
            title=(
                "GTSM-ERA5: total water level and storm surge residual every 10 "
                "minutes (reanalysis, v3)"
            ),
            service="cds",
            provider="C3S",
            dataset="global.c3s.gtsm_water_level",
            country="GLOBAL",
            provider_dataset="sis-water-level-change-timeseries-cmip6",
            provider_title=_GTSM_TITLE,
            doi="10.24381/cds.a6d42d60",
            licence=_c3s(_GTSM_TITLE, "10.24381/cds.a6d42d60"),
            credits=_c3s_credits(
                "Sanne Muis, Maialen Irazoqui Apecechea, José Antonio Álvarez, Martin "
                "Verlaan, Kun Yan, Job Dullaart, Jeroen Aerts, Trang Duong, Rosh "
                "Ranasinghe, Dewi le Bars, Rein Haarsma, Malcolm Roberts, (2022): "
                f"{_GTSM_TITLE}. {_CDS}. DOI: 10.24381/cds.a6d42d60"
            ),
            variables=("total_water_level", "storm_surge_residual"),
            parts=(Part(None, 144),),
            first_day=dt.date(1950, 1, 1),
            last_day=dt.date(2024, 12, 31),
            whole=44_734,
            coverage="every output location of GTSM, about 44,734 points worldwide",
            months_only=True,
            extension=".zip",
        ),
        FieldSource(
            id="cmems-phy",
            title=(
                "Baltic Sea physics reanalysis: the daily native files (daily mean "
                "sea level sla and the other variables)"
            ),
            service="s3",
            provider="CMEMS",
            dataset="eu.cmems.bal_phy_reanalysis_daily",
            country="EU",
            provider_dataset="cmems_mod_bal_phy_my_P1D-m_202303",
            provider_title="Baltic Sea Physics Reanalysis",
            doi="10.48670/moi-00013",
            licence=_cmems("10.48670/moi-00013"),
            credits=_cmems_credits("10.48670/moi-00013"),
            variables=("sla",),
            parts=(Part(None, 1),),
            first_day=dt.date(1993, 1, 1),
            whole=774 * 763,
            coverage=_BALTIC,
            native=Native(
                "mdl-native-11",
                _BAL_PHY + "cmems_mod_bal_phy_my_P1D-m_202303/",
                "{year:04d}/{month:02d}/BAL-MYP-NEMO_PHY-DailyMeans-"
                "{year:04d}{month:02d}{day:02d}.nc",
                46_000_000,
            ),
        ),
        FieldSource(
            id="cmems-wav",
            title=(
                "Baltic Sea wave hindcast: the daily native files of hourly waves "
                "(Hm0, peak period, Tm-1,0, mean direction and the rest)"
            ),
            service="s3",
            provider="CMEMS",
            dataset="eu.cmems.bal_wav_reanalysis_hourly",
            country="EU",
            provider_dataset="cmems_mod_bal_wav_my_PT1H-i_202411",
            provider_title="Baltic Sea Wave Hindcast",
            doi="10.48670/moi-00014",
            licence=_cmems("10.48670/moi-00014"),
            credits=_cmems_credits("10.48670/moi-00014"),
            variables=("VHM0", "VTPK", "VTM10", "VMDR"),
            parts=(Part(None, 24),),
            first_day=dt.date(1980, 1, 1),
            whole=775 * 764,
            coverage=_BALTIC,
            native=Native(
                "mdl-native-11",
                _BAL_WAV + "cmems_mod_bal_wav_my_PT1H-i_202411/",
                "{year:04d}/{month:02d}/CMEMS_BAL_WAV_MY_{year:04d}{month:02d}{day:02d}01.nc",
                210_000_000,
            ),
            from_first_hour=True,
        ),
        FieldSource(
            id="cmems-mdt",
            title="Baltic Sea physics reanalysis: mean dynamic topography",
            service="s3",
            provider="CMEMS",
            dataset="eu.cmems.bal_phy_mdt",
            country="EU",
            provider_dataset="cmems_mod_bal_phy_my_static_202303--ext--mdt",
            provider_title="Baltic Sea Physics Reanalysis",
            doi="10.48670/moi-00013",
            licence=_cmems("10.48670/moi-00013"),
            credits=_cmems_credits("10.48670/moi-00013"),
            variables=("mdt",),
            parts=(Part(None, 1),),
            first_day=None,
            whole=774 * 763,
            coverage=_BALTIC,
            native=Native(
                "mdl-native-11",
                _BAL_PHY + "cmems_mod_bal_phy_my_static_202303/",
                "BAL-MFC_003_011_mdt.nc",
                2_390_163,
            ),
        ),
        FieldSource(
            id="ehype",
            title=(
                "E-HYPE: daily river discharge at the coastal outlets (SMHI), "
                "v3.1.8 for 1960-2018, FLOWS2C-EH for 2000-2024"
            ),
            service="zenodo",
            provider="SMHI",
            dataset="eu.smhi.ehype",
            country="EU",
            provider_dataset="E-HYPE",
            provider_title="E-HYPE (SMHI)",
            doi="10.5281/zenodo.21874531",
            licence=_FLOWS2C.licence,
            credits=_FLOWS2C.credits,
            variables=("runoff",),
            parts=(Part(None, 1),),
            first_day=dt.date(1960, 1, 1),
            last_day=dt.date(2024, 12, 31),
            whole=0,
            coverage="every coastal outlet of the record",
            records=(_V318, _FLOWS2C),
        ),
    )
}
"""The sources by their name in Koga."""
