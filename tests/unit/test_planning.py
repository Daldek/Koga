"""The plan of a download: its units, their requests and their values."""

from __future__ import annotations

import datetime as dt

import pytest
from szkarpawa.exceptions import InvalidParameterError, SzkarpawaError

from koga.fields.planning import Area, parse_day, plan_units
from koga.fields.sources import SOURCES

BAY = Area(14.0, 53.5, 15.0, 54.5)


def _days(start: str, end: str) -> dict[str, dt.date]:
    return {"start": dt.date.fromisoformat(start), "end": dt.date.fromisoformat(end)}


def test_plan_units_splits_a_period_by_calendar_months():
    plan = plan_units(SOURCES["era5"], area=BAY, **_days("2023-10-15", "2023-12-31"))

    assert [unit.label for unit in plan.units] == [
        "2023-10-15_2023-10-31",
        "2023-11",
        "2023-12",
    ]
    assert plan.units[0].request["parameters"]["day"][0] == "15"
    assert plan.units[1].name == "koga_era5_w14_s53.5_e15_n54.5_2023-11.nc"
    assert plan.units[1].directory == "fields/era5/w14_s53.5_e15_n54.5"


def test_plan_units_asks_era5_for_its_area_north_west_south_east():
    plan = plan_units(SOURCES["era5"], area=BAY, **_days("2023-10-01", "2023-10-01"))

    parameters = plan.units[0].request["parameters"]

    assert parameters["area"] == [54.5, 14.0, 53.5, 15.0]
    assert len(parameters["time"]) == 24
    assert (parameters["data_format"], parameters["download_format"]) == (
        "netcdf",
        "unarchived",
    )
    assert plan.units[0].values == 5 * 5 * 24 * 3


def test_plan_units_makes_cerra_hourly_from_analyses_and_two_forecast_steps():
    plan = plan_units(SOURCES["cerra"], area=None, **_days("2017-01-01", "2017-01-02"))

    analysis, forecast = plan.units

    assert (analysis.label, forecast.label) == (
        "2017-01-01_2017-01-02_analysis",
        "2017-01-01_2017-01-02_forecast",
    )
    assert analysis.request["parameters"]["product_type"] == "analysis"
    assert forecast.request["parameters"]["leadtime_hour"] == ["1", "2"]
    per_day = (analysis.values + forecast.values) // (1069 * 1069 * 3 * 2)
    assert per_day == 24
    assert analysis.directory == "fields/cerra/whole"


def test_plan_units_widens_gtsm_to_whole_months():
    plan = plan_units(SOURCES["gtsm"], area=None, **_days("2017-01-20", "2017-02-03"))

    assert plan.widened
    assert (plan.start, plan.end) == (dt.date(2017, 1, 1), dt.date(2017, 2, 28))
    assert [unit.name for unit in plan.units] == [
        "koga_gtsm_2017-01.zip",
        "koga_gtsm_2017-02.zip",
    ]
    assert plan.units[0].request["parameters"]["version"] == ["v3"]
    assert plan.units[0].request["parameters"]["temporal_aggregation"] == ["10_min"]


@pytest.mark.parametrize(
    ("source", "days"),
    [("gtsm", ("2024-12-01", "2025-01-31")), ("era5", ("1939-12-31", "1940-01-02"))],
)
def test_plan_units_refuses_a_period_outside_the_coverage(source, days):
    area = BAY if SOURCES[source].by_area else None

    with pytest.raises(SzkarpawaError) as caught:
        plan_units(SOURCES[source], area=area, **_days(*days))

    assert (caught.value.code, caught.value.details["reason"]) == (
        "no_data",
        "outside_coverage",
    )


def test_plan_units_clips_an_area_to_the_baltic_grid():
    plan = plan_units(
        SOURCES["cmems-phy"],
        area=Area(0.0, 50.0, 14.0, 54.0),
        **_days("2017-01-01", "2017-01-01"),
    )

    assert plan.clipped
    assert plan.area is not None
    assert plan.area.west == pytest.approx(9.041542053222656)
    assert plan.units[0].request["parameters"]["minimum_latitude"] == pytest.approx(
        53.008296966552734
    )


def test_plan_units_refuses_an_area_outside_the_baltic_grid():
    with pytest.raises(SzkarpawaError) as caught:
        plan_units(
            SOURCES["cmems-wav"],
            area=Area(-10.0, 40.0, 0.0, 45.0),
            **_days("2017-01-01", "2017-01-01"),
        )

    assert caught.value.details["reason"] == "outside_extent"


def test_plan_units_fetches_the_static_topography_once_without_dates():
    plan = plan_units(SOURCES["cmems-mdt"], start=None, end=None, area=BAY)

    (unit,) = plan.units
    assert unit.label == "static"
    assert "start_datetime" not in unit.request["parameters"]
    assert unit.request["parameters"]["dataset_part"] == "mdt"


@pytest.mark.parametrize(
    ("source", "start", "end", "area", "option", "reason"),
    [
        ("cmems-mdt", dt.date(2017, 1, 1), None, BAY, "start", "not_applicable"),
        ("era5", dt.date(2017, 1, 1), None, BAY, "end", "required"),
        ("era5", dt.date(2017, 1, 2), dt.date(2017, 1, 1), BAY, "end", "order"),
        ("era5", dt.date(2017, 1, 1), dt.date(2017, 1, 1), None, "bbox", "required"),
    ],
)
def test_plan_units_refuses_an_incomplete_call(
    source, start, end, area, option, reason
):
    with pytest.raises(InvalidParameterError) as caught:
        plan_units(SOURCES[source], start=start, end=end, area=area)

    assert (caught.value.details["option"], caught.value.details["reason"]) == (
        option,
        reason,
    )


@pytest.mark.parametrize(
    "values",
    [
        [1.0, 2.0, 3.0],
        [15.0, 50.0, 14.0, 55.0],
        [10.0, 95.0, 20.0, 96.0],
        [200, 0, 210, 1],
    ],
)
def test_area_from_bbox_refuses_a_bad_box(values):
    with pytest.raises(InvalidParameterError) as caught:
        Area.from_bbox(values)

    assert caught.value.details["reason"] == "invalid_bbox"


@pytest.mark.parametrize("text", ["2023-1-5", "2023-13-01", "20231005", "yesterday"])
def test_parse_day_refuses_anything_but_a_day(text):
    with pytest.raises(InvalidParameterError) as caught:
        parse_day(text, "start")

    assert caught.value.details["reason"] == "invalid_date"
