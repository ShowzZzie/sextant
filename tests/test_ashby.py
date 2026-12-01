import datetime
import json
import pathlib

import pytest

from sextant.adapters.ashby import parse
from sextant.models import (
    EmploymentType,
    NormalizedRecord,
    SalaryPeriod,
    SalarySource,
    WorkType,
)

SEEN_AT = datetime.datetime(2026, 11, 1, 12, 0, tzinfo=datetime.UTC)

WORK_TYPE_DATA = [
    ("fc5bbc77-a30c-4e7a-9acc-8a2e748545b4", WorkType.HYBRID),
    ("988016e1-de50-42be-925a-438b97291c5d", None),
    ("c414f15f-60c4-40b5-a896-d2ad6c7f4415", WorkType.REMOTE),
    ("9dfe4c27-84c0-4150-9ebe-8d4f12a95404", None),
    ("621bb104-9daa-4c9e-949a-03d5730334e8", None),
    ("dbd5ae8a-7c01-4f17-be39-b8caa8fd95d5", WorkType.HYBRID),
    ("3f99bfef-5b1a-48ea-aed0-2dbd57b12722", WorkType.ONSITE),
]

SALARY_PERIOD_DATA = [
    ("fc5bbc77-a30c-4e7a-9acc-8a2e748545b4", SalaryPeriod.YEARLY),
    ("988016e1-de50-42be-925a-438b97291c5d", None),
    ("c414f15f-60c4-40b5-a896-d2ad6c7f4415", SalaryPeriod.YEARLY),
    ("9dfe4c27-84c0-4150-9ebe-8d4f12a95404", SalaryPeriod.HOURLY),
    ("621bb104-9daa-4c9e-949a-03d5730334e8", SalaryPeriod.YEARLY),
    ("dbd5ae8a-7c01-4f17-be39-b8caa8fd95d5", SalaryPeriod.HOURLY),
    ("3f99bfef-5b1a-48ea-aed0-2dbd57b12722", SalaryPeriod.YEARLY),
]


@pytest.fixture()
def load_ashby() -> list[NormalizedRecord]:
    tests_dir = pathlib.Path(__file__).resolve().parent

    with open(tests_dir / "fixtures" / "ashby_board.json", "r") as file:
        data = json.load(file)
        return parse(data, "test_Openai", SEEN_AT)


def test_parse_all_jobs_ashby(load_ashby: list[NormalizedRecord]) -> None:
    recs = load_ashby
    assert len(recs) == 7


def test_run_fields_ashby(load_ashby: list[NormalizedRecord]) -> None:
    recs = load_ashby
    assert all(isinstance(rec, NormalizedRecord) for rec in recs)
    assert all(rec.company == "test_Openai" for rec in recs)
    assert all(rec.first_seen == SEEN_AT for rec in recs)
    assert all(rec.last_seen == SEEN_AT for rec in recs)
    assert all(isinstance(rec.external_id, str) for rec in recs)


def test_published_at_is_utc_ashby(load_ashby: list[NormalizedRecord]) -> None:
    recs = load_ashby
    test_listing = next(
        rec for rec in recs if rec.external_id == "fc5bbc77-a30c-4e7a-9acc-8a2e748545b4"
    )
    # "publishedAt": "2023-09-26T22:34:48.884+00:00",
    assert test_listing.published_at == datetime.datetime(
        2023, 9, 26, 22, 34, 48, 884000, tzinfo=datetime.UTC
    )


@pytest.mark.parametrize("ashby_id, expected_work_type", WORK_TYPE_DATA)
def test_work_type_ashby(
    load_ashby: list[NormalizedRecord],
    ashby_id: str,
    expected_work_type: WorkType | None,
) -> None:
    recs = load_ashby
    rec = next(rec for rec in recs if rec.external_id == ashby_id)
    assert rec.work_type == expected_work_type


def test_employment_type_ashby(load_ashby: list[NormalizedRecord]) -> None:
    recs = load_ashby
    assert all(
        rec.employment_type
        == (
            EmploymentType.FULLTIME
            if rec.external_id != "dbd5ae8a-7c01-4f17-be39-b8caa8fd95d5"
            else EmploymentType.CONTRACT
        )
        for rec in recs
    )


@pytest.mark.parametrize("ashby_id, expected_salary_period", SALARY_PERIOD_DATA)
def test_salary_period_ashby(
    load_ashby: list[NormalizedRecord],
    ashby_id: str,
    expected_salary_period: SalaryPeriod | None,
) -> None:
    recs = load_ashby
    rec = next(rec for rec in recs if rec.external_id == ashby_id)
    assert rec.salary_period == expected_salary_period


def test_null_salary_ashby(load_ashby: list[NormalizedRecord]) -> None:
    recs = load_ashby
    test_job = next(
        rec for rec in recs if rec.external_id == "988016e1-de50-42be-925a-438b97291c5d"
    )
    assert test_job.salary_source == SalarySource.NONE
    assert test_job.salary_min is None
    assert test_job.salary_max is None


def test_filled_salary_ashby(load_ashby: list[NormalizedRecord]) -> None:
    recs = load_ashby
    test_job = next(
        rec for rec in recs if rec.external_id == "c414f15f-60c4-40b5-a896-d2ad6c7f4415"
    )
    assert test_job.salary_source == SalarySource.API
    assert test_job.salary_min == 165400
    assert test_job.salary_max == 285000
    assert test_job.salary_currency == "USD"
    assert test_job.salary_period == SalaryPeriod.YEARLY
