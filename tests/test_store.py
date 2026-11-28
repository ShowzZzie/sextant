import datetime
import json
import pathlib
from typing import Any

import pytest
import sqlmodel

from sextant.adapters import greenhouse
from sextant.models import JobRow
from sextant.store import upsert_records

FIRST_RUN = datetime.datetime(2026, 11, 1, 12, 0, tzinfo=datetime.UTC)
SECOND_RUN = datetime.datetime(2026, 11, 2, 12, 0, tzinfo=datetime.UTC)


@pytest.fixture
def load_greenhouse() -> dict[str, Any]:
    tests_dir = pathlib.Path(__file__).resolve().parent

    with open(tests_dir / "fixtures" / "greenhouse_board.json", "r") as file:
        data: dict[str, Any] = json.load(file)

    return data


def test_upsert_twice_keeps_one_row_per_job(load_greenhouse: dict[str, Any]) -> None:
    engine = sqlmodel.create_engine("sqlite://")
    sqlmodel.SQLModel.metadata.create_all(engine)

    first_run_data = greenhouse.parse(load_greenhouse, "Anthropic", FIRST_RUN)
    second_run_data = greenhouse.parse(load_greenhouse, "Anthropic", SECOND_RUN)

    with sqlmodel.Session(engine) as session:
        upsert_records(session, first_run_data)
        upsert_records(session, second_run_data)

        data = session.exec(sqlmodel.select(JobRow)).all()

    assert len(data) == 5
    assert all(rec.last_seen == SECOND_RUN for rec in data)
    assert all(rec.first_seen == FIRST_RUN for rec in data)
