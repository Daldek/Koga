"""The sources of Koga's fields: each declared once (ADR-001, decision 6).

A source is one product of a provider with the variables Koga needs from it, its
grid, its coverage in time and its licence. Koga fetches six:

=============  ===========================================================  ==========
source         provider's dataset                                           variables
=============  ===========================================================  ==========
``era5``       CDS ``reanalysis-era5-single-levels``, hourly, 0.25°         u10, v10,
                                                                            msl
``cerra``      CDS ``reanalysis-cerra-single-levels``, the 3-hourly         10 m wind
               analyses and the 1 h and 2 h forecasts of each cycle,        speed and
               hourly together, the whole grid (1069 x 1069, 5.5 km)        direction,
                                                                            msl
``gtsm``       CDS ``sis-water-level-change-timeseries-cmip6``,             total
               reanalysis v3, every 10 minutes, every output location      level,
                                                                            surge
``cmems-phy``  ``cmems_mod_bal_phy_my_P1D-m_202303`` (Baltic physics       sla
               reanalysis), daily means, about 1 nautical mile
``cmems-wav``  ``cmems_mod_bal_wav_my_PT1H-i_202411`` (Baltic wave          VHM0, VTPK,
               hindcast), hourly                                            VTM10, VMDR
``cmems-mdt``  ``cmems_mod_bal_phy_my_static_202303--ext--mdt``, static     mdt
=============  ===========================================================  ==========

The identifiers, grids and coverage are those of the Nogat plan ``2026-12-09-koga``
(``facts-web.md``, rows 2.1 to 3.4) and of the providers' catalogues on 2026-12-10;
a CMEMS dataset is pinned by its version, so a new version is a change of Koga.
"""

from __future__ import annotations

import datetime as dt
import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Final, Literal

__all__ = ["SOURCES", "Axis", "FieldSource", "Licence", "Part"]

_C3S_DISCLAIMER: Final = (
    "Neither the European Commission nor ECMWF is responsible for any use that may "
    "be made of the Copernicus information or data it contains."
)
_CC_BY: Final = "https://creativecommons.org/licenses/by/4.0/"
_CMEMS_TERMS: Final = (
    "https://marine.copernicus.eu/user-corner/service-commitments-and-licence"
)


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

    @property
    def last(self) -> float:
        """float: the last node [deg]."""
        return self.first + (self.count - 1) * self.step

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
        Time steps of each variable per day (for a static source, its one step).
    parameters : Mapping
        The request parameters of the part, added to those of the unit.
    """

    name: str | None
    steps_per_day: int
    parameters: Mapping[str, Any] = field(default_factory=dict)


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
    service : {"cds", "cmems"}
        The Copernicus Climate Data Store or the Copernicus Marine Service.
    provider : str
        The provider's short name (``C3S``, ``CMEMS``), the sidecar's ``provider``.
    dataset : str
        The dataset key ``<scope>.<provider>.<name>`` of the sidecars (DEV-19.16).
    country : str
        ``GLOBAL`` or ``EU``.
    provider_dataset : str
        The provider's identifier of the dataset.
    provider_title : str
        The provider's title of the dataset.
    doi : str
        The DOI of the dataset or product.
    licence : Licence
        Its licence.
    variables : tuple of str
        The variables Koga fetches, in the provider's names.
    parts : tuple of Part
        The files of a unit.
    first_day : datetime.date or None
        The first day the dataset covers; ``None`` for a static field.
    last_day : datetime.date or None
        The last day of a dataset that is no longer extended (GTSM-ERA5); ``None``
        for one the provider extends.
    lat, lon : Axis or None
        The grid of a source served by area.
    whole : int or None
        The points of a source served whole: every output location of GTSM, every
        point of the CERRA grid.
    coverage : str
        What a source served whole covers, for its notice.
    months_only : bool
        The provider serves whole calendar months.
    extension : str
        The file's extension, ``.nc`` (NetCDF) or ``.zip`` (a ZIP archive of NetCDF).
    cmems : Mapping or None
        ``dataset_id``, ``dataset_version`` and ``dataset_part`` of the toolbox.
    """

    id: str
    title: str
    service: Literal["cds", "cmems"]
    provider: str
    dataset: str
    country: str
    provider_dataset: str
    provider_title: str
    doi: str
    licence: Licence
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
    cmems: Mapping[str, str] | None = None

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
        f"Generated using E.U. Copernicus Marine Service Information; https://doi.org/{doi}",
    )


_HOURS: Final = tuple(f"{hour:02d}:00" for hour in range(24))
_CYCLES: Final = tuple(f"{hour:02d}:00" for hour in range(0, 24, 3))
_ERA5_TITLE: Final = "ERA5 hourly data on single levels from 1940 to present"
_CERRA_TITLE: Final = (
    "CERRA sub-daily regional reanalysis data for Europe on single levels from 1984 to "
    "present"
)
_GTSM_TITLE: Final = (
    "Global sea level change time series from 1950 to 2050 derived from reanalysis and "
    "high resolution CMIP6 climate projections"
)
_BAL_PHY: Final = (
    Axis(53.008296966552734, 0.016665839902179517, 774),
    Axis(9.041542053222656, 0.027776718139648438, 763),
)
_BAL_WAV: Final = (
    Axis(53.0082893371582, 0.016666003283912205, 775),
    Axis(9.013887405395508, 0.027777000617231016, 764),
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
            title="Baltic Sea physics reanalysis: daily mean sea level (sla)",
            service="cmems",
            provider="CMEMS",
            dataset="eu.cmems.bal_phy_reanalysis_daily",
            country="EU",
            provider_dataset="cmems_mod_bal_phy_my_P1D-m_202303",
            provider_title="Baltic Sea Physics Reanalysis",
            doi="10.48670/moi-00013",
            licence=_cmems("10.48670/moi-00013"),
            variables=("sla",),
            parts=(Part(None, 1),),
            first_day=dt.date(1993, 1, 1),
            lat=_BAL_PHY[0],
            lon=_BAL_PHY[1],
            cmems={
                "dataset_id": "cmems_mod_bal_phy_my_P1D-m",
                "dataset_version": "202303",
            },
        ),
        FieldSource(
            id="cmems-wav",
            title=(
                "Baltic Sea wave hindcast: hourly Hm0, peak period, Tm-1,0 and mean "
                "direction"
            ),
            service="cmems",
            provider="CMEMS",
            dataset="eu.cmems.bal_wav_reanalysis_hourly",
            country="EU",
            provider_dataset="cmems_mod_bal_wav_my_PT1H-i_202411",
            provider_title="Baltic Sea Wave Hindcast",
            doi="10.48670/moi-00014",
            licence=_cmems("10.48670/moi-00014"),
            variables=("VHM0", "VTPK", "VTM10", "VMDR"),
            parts=(Part(None, 24),),
            first_day=dt.date(1980, 1, 1),
            lat=_BAL_WAV[0],
            lon=_BAL_WAV[1],
            cmems={
                "dataset_id": "cmems_mod_bal_wav_my_PT1H-i",
                "dataset_version": "202411",
            },
        ),
        FieldSource(
            id="cmems-mdt",
            title="Baltic Sea physics reanalysis: mean dynamic topography",
            service="cmems",
            provider="CMEMS",
            dataset="eu.cmems.bal_phy_mdt",
            country="EU",
            provider_dataset="cmems_mod_bal_phy_my_static_202303--ext--mdt",
            provider_title="Baltic Sea Physics Reanalysis",
            doi="10.48670/moi-00013",
            licence=_cmems("10.48670/moi-00013"),
            variables=("mdt",),
            parts=(Part(None, 1),),
            first_day=None,
            lat=_BAL_PHY[0],
            lon=_BAL_PHY[1],
            cmems={
                "dataset_id": "cmems_mod_bal_phy_my_static",
                "dataset_version": "202303",
                "dataset_part": "mdt",
            },
        ),
    )
}
"""The sources by their name in Koga."""
