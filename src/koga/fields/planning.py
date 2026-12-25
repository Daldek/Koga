"""The plan of a download: its units, their requests and their estimated sizes.

A call of ``fields download`` names a source, a period and, for ERA5, an area. It
becomes units, one file each:

* the Climate Data Store: a calendar month of the period (the days of the period in
  it), CERRA's month in two files, its analyses and its forecasts, GTSM-ERA5's whole
  months; the estimate is the values the file holds (points x time steps x
  variables), four bytes each, their size as uncompressed 32-bit floats;
* Copernicus Marine's bucket: a day's native file of the whole Baltic, or the one
  static file; the estimate is a file's typical size in the bucket;
* Zenodo: the files of the records that cover the period, whole; the estimate is the
  size the record gives, unknown for a record whose files are not published yet.

Planning reads no file and uses no network, so ``--check`` plans any call offline
(Nogat DEV-19.10). A record under embargo is checked against :func:`today`.
"""

from __future__ import annotations

import calendar
import datetime as dt
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import Any, Final

from szkarpawa import InvalidParameterError, SzkarpawaError

from koga.fields.sources import S3_BASE, FieldSource, Part, Record, RecordFile

__all__ = [
    "BYTES_PER_VALUE",
    "Area",
    "Plan",
    "Unit",
    "parse_day",
    "plan_units",
    "today",
]

BYTES_PER_VALUE: Final = 4
"""The bytes of one value in the estimate: an uncompressed 32-bit float."""


def today() -> dt.date:
    """Return today's date in UTC, against which an embargo is checked.

    Returns
    -------
    datetime.date
        The date.
    """
    return dt.datetime.now(dt.UTC).date()


def _number(value: float) -> str:
    text = f"{value:.4f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


@dataclass(frozen=True)
class Area:
    """A box of longitude and latitude [deg] (EPSG:4326).

    Attributes
    ----------
    west, south, east, north : float
        Its edges [deg].
    """

    west: float
    south: float
    east: float
    north: float

    @classmethod
    def from_bbox(cls, values: Sequence[float], option: str = "bbox") -> Area:
        """Read ``min_lon, min_lat, max_lon, max_lat`` [deg] (``--bbox``, AGI-3.4).

        Parameters
        ----------
        values : sequence of float
            Four numbers.
        option : str, optional
            The option that gave them, named by an error.

        Returns
        -------
        Area
            The box.

        Raises
        ------
        InvalidParameterError
            ``validation_error`` (``invalid_bbox``) for another count of values, a
            longitude outside -180..180, a latitude outside -90..90 or an empty box.

        Examples
        --------
        >>> Area.from_bbox([7.0, 53.0, 30.5, 66.0]).label
        'w7_s53_e30.5_n66'
        """
        problem = None
        if len(values) != 4:
            problem = (
                f"needs 4 values, min_lon,min_lat,max_lon,max_lat; got {len(values)}"
            )
        else:
            west, south, east, north = (float(value) for value in values)
            if not (-180 <= west <= 180 and -180 <= east <= 180):
                problem = "longitudes must lie within -180..180 degrees"
            elif not (-90 <= south <= 90 and -90 <= north <= 90):
                problem = "latitudes must lie within -90..90 degrees"
            elif not (west < east and south < north):
                problem = "the box is empty: min_lon < max_lon and min_lat < max_lat"
        if problem is not None:
            raise InvalidParameterError(
                f"Option {option!r}: {problem}",
                details={"option": option, "reason": "invalid_bbox", "value": values},
                hint="Give --bbox min_lon,min_lat,max_lon,max_lat [deg] (EPSG:4326).",
            )
        return cls(west, south, east, north)

    @property
    def label(self) -> str:
        """str: the area's part of a file name, ``w<W>_s<S>_e<E>_n<N>`` (4 decimals)."""
        return (
            f"w{_number(self.west)}_s{_number(self.south)}"
            f"_e{_number(self.east)}_n{_number(self.north)}"
        )

    def to_dict(self) -> dict[str, float]:
        """Return ``{"west", "south", "east", "north"}`` [deg]."""
        return {
            "west": self.west,
            "south": self.south,
            "east": self.east,
            "north": self.north,
        }


def parse_day(text: str, option: str) -> dt.date:
    """Read a day ``YYYY-MM-DD`` of an option.

    Parameters
    ----------
    text : str
        The value.
    option : str
        The option, named by an error.

    Returns
    -------
    datetime.date
        The day.

    Raises
    ------
    InvalidParameterError
        ``validation_error`` (``invalid_date``) for anything else.
    """
    try:
        day = dt.date.fromisoformat(text)
        if len(text) != 10:
            raise ValueError(text)
    except ValueError as exc:
        raise InvalidParameterError(
            f"Option {option!r} must be a day YYYY-MM-DD, got {text!r}",
            details={"option": option, "reason": "invalid_date", "value": text},
        ) from exc
    return day


@dataclass(frozen=True, eq=False)
class Unit:
    """One file of a download.

    Attributes
    ----------
    source : FieldSource
        Its source.
    part : Part
        Its part (CERRA's analyses or forecasts).
    label : str
        Its label: ``YYYY-MM`` for a whole month, ``YYYY-MM-DD_YYYY-MM-DD`` for a
        part of one, ``YYYY-MM-DD`` for a day's native file, ``_analysis`` or
        ``_forecast`` after it for CERRA, ``static`` for a static field,
        ``<record>_<file>`` for a record's file.
    start, end : datetime.date or None
        Its days; ``None`` for a static field.
    area : Area or None
        Its area; ``None`` for a source served whole.
    name : str
        Its file name, ``koga_<source>[_<area>]_<label><extension>`` (DEV-19.21).
    directory : str
        Its directory in the store: ``fields/<source>/<area>``,
        ``fields/<source>/whole`` or ``fields/<source>/<record>``.
    request : dict
        ``{"service", "dataset", "parameters"}``: the provider's request.
    values : int or None
        The values it holds; ``None`` for a provider's whole file.
    size_bytes : int or None
        The size of a whole file, given or typical [B]; ``None`` when estimated
        from ``values`` or unknown.
    record : Record or None
        The Zenodo record of the file.
    url : str or None
        The address of a whole file.
    """

    source: FieldSource
    part: Part
    label: str
    start: dt.date | None
    end: dt.date | None
    area: Area | None
    name: str
    directory: str
    request: dict[str, Any]
    values: int | None
    size_bytes: int | None = None
    record: Record | None = None
    url: str | None = None

    @property
    def estimated_size_bytes(self) -> int | None:
        """Int or None: the file's size [B], or its values as 32-bit floats."""
        if self.size_bytes is not None:
            return self.size_bytes
        return None if self.values is None else self.values * BYTES_PER_VALUE

    def to_dict(self) -> dict[str, Any]:
        """Return the unit as a JSON-native document of the plan and the result."""
        return {
            "label": self.label,
            "start": None if self.start is None else self.start.isoformat(),
            "end": None if self.end is None else self.end.isoformat(),
            "file": self.name,
            "request": self.request,
            "values": self.values,
            "estimated_size_bytes": self.estimated_size_bytes,
        }


@dataclass(frozen=True)
class Plan:
    """The units of a call and how the call was adjusted to its source.

    Attributes
    ----------
    units : tuple of Unit
        The files, in order of time.
    start, end : datetime.date or None
        The period fetched: the call's, its whole months (GTSM-ERA5) or the days of
        the records (E-HYPE); ``None`` for a static field.
    widened : bool
        The period was widened to whole months.
    area : Area or None
        The area fetched; ``None`` for a source served whole.
    records : tuple of Record
        The records fetched whole.
    replaced : Record or None
        A record under embargo whose days another record gives.
    """

    units: tuple[Unit, ...]
    start: dt.date | None
    end: dt.date | None
    widened: bool
    area: Area | None
    records: tuple[Record, ...] = ()
    replaced: Record | None = None

    @property
    def estimated_size_bytes(self) -> int:
        """int: the estimated size of every unit whose size is known [B]."""
        return sum(unit.estimated_size_bytes or 0 for unit in self.units)


def _months(start: dt.date, end: dt.date) -> Iterator[tuple[dt.date, dt.date]]:
    """Yield the first and last day of each month that ``[start, end]`` touches."""
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        last = calendar.monthrange(year, month)[1]
        yield dt.date(year, month, 1), dt.date(year, month, last)
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)


def _days(start: dt.date, end: dt.date) -> Iterator[dt.date]:
    day = start
    while day <= end:
        yield day
        day += dt.timedelta(days=1)


def _check_period(source: FieldSource, start: dt.date, end: dt.date) -> None:
    first, last = source.first_day, source.last_day
    if (first is not None and start < first) or (last is not None and end > last):
        raise SzkarpawaError(
            f"{source.id} has no data for the whole period {start} to {end}: it covers "
            f"{first} to {last or 'the present'}",
            code="no_data",
            details={
                "reason": "outside_coverage",
                "source": source.id,
                "first": None if first is None else first.isoformat(),
                "last": None if last is None else last.isoformat(),
            },
            hint="Give a period within the source's coverage.",
        )


def _cds_parameters(
    source: FieldSource, part: Part, start: dt.date, end: dt.date, area: Area | None
) -> dict[str, Any]:
    days = [f"{day:02d}" for day in range(start.day, end.day + 1)]
    common = {"year": [f"{start.year}"], "month": [f"{start.month:02d}"]}
    if source.id == "gtsm":
        return {
            "variable": list(source.variables),
            "experiment": "reanalysis",
            "temporal_aggregation": ["10_min"],
            **common,
            "version": ["v3"],
        }
    if source.id == "cerra":
        return {
            "variable": list(source.variables),
            "level_type": "surface_or_atmosphere",
            "data_type": ["reanalysis"],
            **common,
            "day": days,
            **part.parameters,
            "data_format": "netcdf",
        }
    if area is None:
        raise ValueError("ERA5 is fetched by area")
    return {
        "product_type": ["reanalysis"],
        "variable": list(source.variables),
        **common,
        "day": days,
        **part.parameters,
        "area": [area.north, area.west, area.south, area.east],
        "data_format": "netcdf",
        "download_format": "unarchived",
    }


def _cds_unit(
    source: FieldSource,
    part: Part,
    start: dt.date,
    end: dt.date,
    area: Area | None,
    whole_month: bool,
) -> Unit:
    label = (
        f"{start:%Y-%m}" if whole_month else f"{start.isoformat()}_{end.isoformat()}"
    )
    if part.name is not None:
        label = f"{label}_{part.name}"
    if area is None or not source.by_area:
        place, points = "whole", source.whole or 0
        name = f"koga_{source.id}_{label}{source.extension}"
        area = None
    else:
        if source.lat is None or source.lon is None:
            raise ValueError(f"{source.id} has no grid")
        place = area.label
        points = source.lat.nodes(area.south, area.north) * source.lon.nodes(
            area.west, area.east
        )
        name = f"koga_{source.id}_{place}_{label}{source.extension}"
    steps = part.steps_per_day * ((end - start).days + 1)
    return Unit(
        source=source,
        part=part,
        label=label,
        start=start,
        end=end,
        area=area,
        name=name,
        directory=f"fields/{source.id}/{place}",
        request={
            "service": "cds",
            "dataset": source.provider_dataset,
            "parameters": _cds_parameters(source, part, start, end, area),
        },
        values=points * steps * len(source.variables),
    )


def _native_unit(source: FieldSource, day: dt.date | None) -> Unit:
    native = source.native
    if native is None:
        raise ValueError(f"{source.id} has no native files")
    key = native.key(day)
    label = "static" if day is None else day.isoformat()
    return Unit(
        source=source,
        part=source.parts[0],
        label=label,
        start=day,
        end=day,
        area=None,
        name=f"koga_{source.id}_{label}{source.extension}",
        directory=f"fields/{source.id}/whole",
        request={
            "service": "s3",
            "dataset": source.provider_dataset,
            "parameters": {"bucket": native.bucket, "key": key},
        },
        values=None,
        size_bytes=native.size_bytes,
        url=f"{S3_BASE}/{native.bucket}/{key}",
    )


def _record_unit(source: FieldSource, record: Record, file: RecordFile) -> Unit:
    label = f"{record.id}_{file.label}"
    parameters: dict[str, Any] = {"record": record.record}
    if file.key is None:
        parameters["archive"] = True
    else:
        parameters["file"] = file.key
    return Unit(
        source=source,
        part=source.parts[0],
        label=label,
        start=record.first_day,
        end=record.last_day,
        area=None,
        name=f"koga_{source.id}_{label}{file.extension}",
        directory=f"fields/{source.id}/{record.id}",
        request={"service": "zenodo", "dataset": record.doi, "parameters": parameters},
        values=None,
        size_bytes=file.size_bytes,
        record=record,
        url=record.url(file),
    )


def _records(source: FieldSource, start: dt.date, end: dt.date) -> Plan:
    """Choose the records of a period; a record under embargo yields to an older one."""
    early, late = source.records
    chosen: list[Record] = []
    replaced = None
    if start < late.first_day:
        chosen.append(early)
    if end >= late.first_day:
        opens = late.available_from
        if opens is None or today() >= opens:
            chosen.append(late)
        elif end <= early.last_day:
            replaced = late
            if early not in chosen:
                chosen.append(early)
        else:
            uncovered = early.last_day + dt.timedelta(days=1)
            raise SzkarpawaError(
                f"{late.title} ({late.doi}) is under embargo on Zenodo until "
                f"{opens - dt.timedelta(days=1)}; its files open on {opens}, and no "
                f"other record of {source.id} covers {uncovered} to {end}",
                code="no_data",
                details={
                    "reason": "embargoed",
                    "source": source.id,
                    "record": late.doi,
                    "available_from": opens.isoformat(),
                },
                hint=(
                    f"Give a period that ends by {early.last_day} ({early.doi} "
                    f"covers {early.first_day.year}-{early.last_day.year}), or wait "
                    f"until {opens}."
                ),
            )
    units = tuple(
        _record_unit(source, record, file) for record in chosen for file in record.files
    )
    return Plan(
        units,
        min(record.first_day for record in chosen),
        max(record.last_day for record in chosen),
        False,
        None,
        tuple(chosen),
        replaced,
    )


def plan_units(
    source: FieldSource,
    *,
    start: dt.date | None,
    end: dt.date | None,
    area: Area | None,
) -> Plan:
    """Split a call into units, one file each.

    Parameters
    ----------
    source : FieldSource
        The source.
    start, end : datetime.date or None
        The first and last day, both or none (a static field takes none).
    area : Area or None
        The area; needed by a source cut to an area (ERA5), unused by the others.

    Returns
    -------
    Plan
        The units and the period and area fetched.

    Raises
    ------
    InvalidParameterError
        ``validation_error``: a period for a static field (``not_applicable``), none
        for another (``required``), ``start`` after ``end`` (``order``), no area for a
        source cut to an area (``required``).
    SzkarpawaError
        ``no_data``: a period outside the source's coverage (``outside_coverage``)
        or only in a record under embargo (``embargoed``).

    Examples
    --------
    >>> from koga.fields.sources import SOURCES
    >>> plan = plan_units(
    ...     SOURCES["era5"], start=dt.date(2023, 10, 30), end=dt.date(2023, 11, 2),
    ...     area=Area(14.0, 53.5, 15.0, 54.5),
    ... )
    >>> [unit.label for unit in plan.units]
    ['2023-10-30_2023-10-31', '2023-11-01_2023-11-02']
    >>> plan.units[0].values  # 5 x 5 points, 48 hours, 3 variables
    3600
    """
    if source.static:
        if start is not None or end is not None:
            raise InvalidParameterError(
                f"{source.id} is a static field: it takes no start or end",
                details={
                    "option": "start" if start is not None else "end",
                    "reason": "not_applicable",
                },
                hint="Leave out --start and --end.",
            )
        return Plan((_native_unit(source, None),), None, None, False, None)
    if start is None or end is None:
        missing = "start" if start is None else "end"
        raise InvalidParameterError(
            f"{source.id} needs the period: give start and end",
            details={"option": missing, "reason": "missing_option"},
            hint="Give --start YYYY-MM-DD and --end YYYY-MM-DD.",
        )
    if start > end:
        raise InvalidParameterError(
            f"The period starts after it ends: {start} > {end}",
            details={"option": "end", "reason": "order", "value": end.isoformat()},
        )
    if source.by_area and area is None:
        raise InvalidParameterError(
            f"{source.id} is fetched by area: give bbox or domain_file",
            details={"option": "bbox", "reason": "missing_option"},
            hint="Give --bbox min_lon,min_lat,max_lon,max_lat or --domain-file FILE.",
        )
    _check_period(source, start, end)
    if source.records:
        return _records(source, start, end)
    if source.native is not None:
        units = tuple(_native_unit(source, day) for day in _days(start, end))
        return Plan(units, start, end, False, None)
    kept = area if source.by_area else None
    widened = False
    if source.months_only:
        first = start.replace(day=1)
        last = end.replace(day=calendar.monthrange(end.year, end.month)[1])
        widened = (first, last) != (start, end)
        start, end = first, last
    units = tuple(
        _cds_unit(
            source,
            part,
            max(start, month_first),
            min(end, month_last),
            kept,
            start <= month_first and month_last <= end,
        )
        for month_first, month_last in _months(start, end)
        for part in source.parts
    )
    return Plan(units, start, end, widened, kept)
