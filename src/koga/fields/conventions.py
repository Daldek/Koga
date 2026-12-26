"""What a value in a provider's file stands for: its time, its gaps, its kind.

Koga stores the files of its sources as they come, so whatever reads them has to know
what the provider decided: whether a value is an instant, a mean or a sum, where the
file's time stands in the interval of a mean or a sum, and which code is a gap (Nogat
CMP-1.8, DAT-3.3). :data:`CONVENTIONS` says it once for each family of files, and
:func:`read_values` applies it to numbers as the file holds them. :data:`TIER_B`
declares the families for ``docs/FORMULAS.md``; each has a control case, a piece of a
provider's file with the result expected from it (``tests/fixtures/control``).

:data:`WITHOUT_CASE` names the sources whose files have not been seen yet.
"""

from __future__ import annotations

import datetime as dt
import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final, Literal

from szkarpawa import InputDataError
from szkarpawa.nogat_formulas import FormulaSpec, Source, TierBSpec, convert

__all__ = [
    "CONVENTIONS",
    "SPECS",
    "TIER_B",
    "WITHOUT_CASE",
    "Convention",
    "Reading",
    "read_values",
]

_DAY: Final = dt.timedelta(days=1)
_HOUR: Final = dt.timedelta(hours=1)
_TIME_UNITS: Final = re.compile(r"(second|minute|hour|day)s? since (.+)")
_UNIT: Final[Mapping[str, str]] = {
    "second": "s",
    "minute": "min",
    "hour": "h",
    "day": "d",
}
"""The unit of the units table (CMP-4.3) for a unit of time in CF."""


@dataclass(frozen=True)
class Convention:
    """How the values of one family of files are to be read.

    Attributes
    ----------
    kind : {"instant", "mean", "sum", "static"}
        A value at an instant, the mean or the sum over an interval, or a field
        without a time.
    interval : datetime.timedelta or None
        The length of the interval of a mean or a sum.
    time_at : {"start", "middle", "end"} or None
        Where the file's time stands in that interval; ``None`` when the file has no
        usable time or the provider does not say where its day begins.
    gap : float or None
        The number that stands for a missing value, as the file holds it; NaN always
        does.
    """

    kind: Literal["instant", "mean", "sum", "static"]
    interval: dt.timedelta | None = None
    time_at: Literal["start", "middle", "end"] | None = None
    gap: float | None = None


CONVENTIONS: Final[Mapping[str, Convention]] = {
    "era5": Convention("instant"),
    "era5-accumulated": Convention("sum", _HOUR, "end"),
    "gtsm": Convention("instant", gap=-999),
    "cmems-phy": Convention("mean", _DAY, "middle", gap=-999.0),
    "cmems-wav": Convention("instant", gap=-9999999.0),
    "cmems-mdt": Convention("static", gap=-999.0),
    "ehype": Convention("mean", _DAY),
}
"""The conventions by family: a source of :data:`koga.fields.sources.SOURCES`, and
``era5-accumulated`` for the precipitation and the fluxes of ERA5, which Koga does not
fetch yet."""

WITHOUT_CASE: Final[Mapping[str, str]] = {
    "cerra": "its files need the user's credentials, and none has been read yet",
}
"""The sources without a convention, each with the reason."""


@dataclass(frozen=True)
class Reading:
    """One value of a file and what it stands for.

    Attributes
    ----------
    day : datetime.date or None
        The day the value belongs to; ``None`` for a static field.
    start, end : datetime.datetime or None
        The interval of the value in UTC, equal for an instant; ``None`` for a static
        field and where the provider does not say when its day begins.
    value : float or None
        The value in the unit of the file; ``None`` for a gap.
    """

    day: dt.date | None
    start: dt.datetime | None
    end: dt.datetime | None
    value: float | None


def _moments(times: Sequence[float], units: str) -> list[dt.datetime]:
    """Return the moments in UTC of CF times, ``<unit>s since <moment>``."""
    found = _TIME_UNITS.fullmatch(units.strip())
    try:
        if found is None:
            raise ValueError(units)
        origin = dt.datetime.fromisoformat(found[2])
    except ValueError as exc:
        raise InputDataError(
            f"The file counts its time in {units!r}, not in seconds, minutes, hours "
            "or days since a moment",
            details={"reason": "unexpected_format", "units": units},
        ) from exc
    origin = origin.replace(tzinfo=dt.UTC) if origin.tzinfo is None else origin
    unit = _UNIT[found[1]]
    return [
        origin.astimezone(dt.UTC) + dt.timedelta(seconds=convert(float(t), unit, "s"))
        for t in times
    ]


def _placed(
    convention: Convention, moment: dt.datetime
) -> tuple[dt.date, dt.datetime, dt.datetime]:
    """Return the day and the interval of a value at the file's time ``moment``."""
    if convention.interval is None or convention.time_at is None:
        return moment.date(), moment, moment
    before = {"start": 0.0, "middle": 0.5, "end": 1.0}[convention.time_at]
    start = moment - before * convention.interval
    return start.date(), start, start + convention.interval


def read_values(
    family: str,
    values: Sequence[float],
    *,
    times: Sequence[float] | None = None,
    units: str = "",
    first_day: dt.date | None = None,
    scale: float = 1.0,
    offset: float = 0.0,
) -> tuple[Reading, ...]:
    """Return what the values of a file stand for.

    Parameters
    ----------
    family : str
        A key of :data:`CONVENTIONS`.
    values : sequence of float
        The numbers of one variable at one place, as the file holds them, in the
        file's order.
    times : sequence of float or None, optional
        The file's time of each value; none for a static field and for E-HYPE.
    units : str, optional
        The unit of ``times``, as the file writes it (CF).
    first_day : datetime.date or None, optional
        The day of the first value of a file whose place in the file is its day
        (E-HYPE).
    scale, offset : float, optional
        ``scale_factor`` and ``add_offset`` of a packed variable (CF).

    Returns
    -------
    tuple of Reading
        One for each value, in the same order.

    Raises
    ------
    InputDataError
        ``data_error`` (``unexpected_format``) for a time in another unit, for times
        that are not one for each value and for a file without the time its family
        needs.

    Examples
    --------
    An hourly sum of ERA5 at midnight belongs to the day before:

    >>> reading, = read_values(
    ...     "era5-accumulated", [0.5], times=[24], units="hours since 2023-10-19"
    ... )
    >>> reading.day.isoformat(), reading.start.hour, reading.value
    ('2023-10-19', 23, 0.5)
    """
    convention = CONVENTIONS[family]
    count = len(values)
    places: list[tuple[dt.date | None, dt.datetime | None, dt.datetime | None]]
    if convention.kind == "static":
        places = [(None, None, None)] * count
    elif convention.interval is not None and convention.time_at is None:
        if first_day is None:
            raise _untimed(family, "the day of its first value")
        places = [(first_day + i * _DAY, None, None) for i in range(count)]
    else:
        if times is None or len(times) != count:
            raise _untimed(family, "a time for each value")
        places = [_placed(convention, moment) for moment in _moments(times, units)]
    return tuple(
        Reading(day, start, end, _value(raw, convention.gap, scale, offset))
        for raw, (day, start, end) in zip(values, places, strict=True)
    )


def _value(raw: float, gap: float | None, scale: float, offset: float) -> float | None:
    return None if math.isnan(raw) or raw == gap else raw * scale + offset


def _untimed(family: str, needed: str) -> InputDataError:
    return InputDataError(
        f"The values of {family} need {needed}",
        details={"reason": "unexpected_format", "source": family},
    )


_READER: Final = "koga.fields.conventions.read_values"
_CMEMS: Final = "https://data.marine.copernicus.eu/product/"


def _spec(name: str, definition: str, convention: str, source: Source) -> TierBSpec:
    return TierBSpec(
        name=name,
        function=_READER,
        definition=definition,
        convention=convention,
        source=source,
    )


SPECS: Final[tuple[FormulaSpec, ...]] = ()
"""Koga has no Tier A formula yet."""

TIER_B: Final[tuple[TierBSpec, ...]] = (
    _spec(
        "era5_accumulated",
        "Precipitation and fluxes of ERA5 (hourly reanalysis on single levels)",
        "Day: UTC; the time of a value is the end of its hour, so the value at 00:00 "
        "belongs to the day before. Gaps: NaN, or the _FillValue the file declares. "
        "Sums: each value is the sum over its hour, and a day is the values of 01:00 "
        "to 00:00 of the next day. Order: the final data (expver 0001) replace the "
        "preliminary ones (expver 0005). Koga does not fetch these variables yet.",
        Source(
            citation="ECMWF, ERA5: data documentation",
            locator="Mean rates/fluxes and accumulations",
            url="https://confluence.ecmwf.int/display/CKB/ERA5%3A+data+documentation",
        ),
    ),
    _spec(
        "era5_instant",
        "Wind at 10 m and mean sea level pressure of ERA5 (hourly reanalysis on "
        "single levels)",
        "Day: UTC; a value holds at its time (GRIB_stepType instant). Gaps: NaN. "
        "Sums: none. Order: the final data (expver 0001) replace the preliminary ones "
        "(expver 0005), which the provider serves for the latest months.",
        Source(
            citation="ECMWF, ERA5: data documentation",
            locator="Table 1; Data update frequency",
            url="https://confluence.ecmwf.int/display/CKB/ERA5%3A+data+documentation",
        ),
    ),
    _spec(
        "gtsm_water_level",
        "Total water level and surge of GTSM-ERA5, every 10 minutes at the output "
        "locations",
        "Day: UTC; a value holds at its time. Gaps: the number -999 before the scale "
        "of 0.001, as the file declares. The code is also the height -0.999 m, so a "
        "single gap between two values near it is most likely that height. "
        "Sums: none. Order: none, one version (v3) is fetched.",
        Source(
            citation="Deltares, Global sea level change time series from 1950 to 2050 "
            "(GTSM v3), Climate Data Store",
            locator="the attributes of waterlevel and time in the files",
            url="https://doi.org/10.24381/cds.a6d42d60",
        ),
    ),
    _spec(
        "cmems_phy_daily",
        "The Baltic Sea physics reanalysis, a file for each day",
        "Day: UTC, from 00:00; the file's time is its middle, 12:00. Gaps: -999, on "
        "land and below the sea floor. Sums: each value is the mean of the model's "
        "steps of 90 s over the day. Order: none, one version (202303) is fetched.",
        Source(
            citation="Copernicus Marine Service, Baltic Sea Physics Reanalysis, "
            "BALTICSEA_MULTIYEAR_PHY_003_011",
            locator="the attributes online_operation, interval_write and "
            "interval_operation in the files",
            url=_CMEMS + "BALTICSEA_MULTIYEAR_PHY_003_011",
        ),
    ),
    _spec(
        "cmems_wav_hourly",
        "The Baltic Sea wave hindcast, a file for each day of 24 hours",
        "Day: UTC; a value holds at its time. The file of a day has the hours 01:00 "
        "to 00:00 of the next day, so 00:00 of a day is in the file before. Gaps: "
        "-9999999, on land. Sums: none; the title and the name of the dataset say "
        "instantaneous, though the variables carry cell_methods time: mean. Order: "
        "none, one version (202411) is fetched.",
        Source(
            citation="Copernicus Marine Service, Baltic Sea Wave Hindcast, "
            "BALTICSEA_MULTIYEAR_WAV_003_015",
            locator="the title and the time of the files",
            url=_CMEMS + "BALTICSEA_MULTIYEAR_WAV_003_015",
        ),
    ),
    _spec(
        "cmems_mdt_static",
        "The mean dynamic topography of the Baltic Sea physics reanalysis",
        "Day: none, the field has no time. Gaps: -999, on land. Sums: each value is a "
        "mean over the reanalysis. Order: none, one version (202303) is fetched.",
        Source(
            citation="Copernicus Marine Service, Baltic Sea Physics Reanalysis, "
            "BALTICSEA_MULTIYEAR_PHY_003_011",
            locator="the attributes of mdt in the file",
            url=_CMEMS + "BALTICSEA_MULTIYEAR_PHY_003_011",
        ),
    ),
    _spec(
        "ehype_daily",
        "Daily runoff of E-HYPE v3.1.8 on the grid of NEMO-Nordic, a file for each "
        "year",
        "Day: the place of the value in the file of its year, the first being 1 "
        "January; the file's own time is 0 throughout, and the provider does not say "
        "in which zone its day begins. Gaps: none; a cell without a river is 0, and "
        "nrivers tells it from a dry one. Sums: each value is the day's mean flux "
        "[kg/m2/s]; times the area of the cell it is the discharge [kg/s]. Order: "
        "FLOWS2C-EH (E-HYPE v4.3.2) wins from the year 2000 once its files are open, "
        "v3.1.8 until then.",
        Source(
            citation="Ruvalcaba Baroni (2024), Daily runoff and nutrient loads for "
            "the North Sea and the Baltic Sea",
            locator="E-HYPE DecVar documentation, Variables and units",
            url="https://doi.org/10.5281/zenodo.10185658",
        ),
    ),
)
"""One declaration for each family of files (Nogat CMP-1.8)."""
