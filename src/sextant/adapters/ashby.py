import datetime
from typing import Any

import httpx

from sextant.models import (
    EmploymentType,
    NormalizedRecord,
    SalaryPeriod,
    SalarySource,
    SourceAPI,
    WorkType,
)

WORK_TYPE_MAP: dict[str, WorkType] = {
    "Hybrid": WorkType.HYBRID,
    "OnSite": WorkType.ONSITE,
    "Remote": WorkType.REMOTE,
}

EMPLOYMENT_TYPE_MAP: dict[str, EmploymentType] = {
    "FullTime": EmploymentType.FULLTIME,
    "Contract": EmploymentType.CONTRACT,
}

SALARY_PERIOD_MAP: dict[str, SalaryPeriod] = {
    "1 YEAR": SalaryPeriod.YEARLY,
    "1 HOUR": SalaryPeriod.HOURLY,
}


def fetch(token: str) -> dict[str, Any]:
    """Retrieve the JSON file from the internet"""
    company_board_url = f"https://api.ashbyhq.com/posting-api/job-board/{token}?includeCompensation=true"
    resp = httpx.get(company_board_url)
    resp.raise_for_status()
    result: dict[str, Any] = resp.json()
    return result


def parse(
    raw_json: dict[str, Any], company_name: str, seen_at: datetime.datetime
) -> list[NormalizedRecord]:
    """Take a raw JSON and convert to a list of NormalizedRecords"""

    jobs: list[dict[str, Any]] = raw_json["jobs"]
    final_list: list[NormalizedRecord] = []

    for job in jobs:
        work_type: WorkType | None = WORK_TYPE_MAP.get(job["workplaceType"], None)
        employment_type: EmploymentType | None = EMPLOYMENT_TYPE_MAP.get(
            job["employmentType"], EmploymentType.OTHER
        )

        salary_period: SalaryPeriod | None = None
        salary_source: SalarySource = SalarySource.NONE
        salary_min, salary_max, salary_curr = None, None, None
        components = job["compensation"].get("summaryComponents") or []
        for component in components:
            if component["compensationType"] == "Salary":
                salary_period = SALARY_PERIOD_MAP.get(
                    component["interval"], SalaryPeriod.OTHER
                )
                salary_source = SalarySource.API
                salary_min = component["minValue"]
                salary_max = component["maxValue"]
                salary_curr = component["currencyCode"]

        record = NormalizedRecord(
            source=SourceAPI.ASHBY,
            external_id=job["id"],
            company=company_name,
            job_title=job["title"],
            job_url=job["jobUrl"],
            departments=[job["department"]],
            locations=[job["location"]]
            + [loc["location"] for loc in job.get("secondaryLocations", [])],
            work_type=work_type,
            employment_type=employment_type,
            published_at=datetime.datetime.fromisoformat(job["publishedAt"]).astimezone(
                datetime.UTC
            ),
            description=job["descriptionPlain"],
            salary_min=salary_min,
            salary_max=salary_max,
            salary_currency=salary_curr,
            salary_period=salary_period,
            salary_source=salary_source,
            first_seen=seen_at,
            last_seen=seen_at,
        )
        final_list.append(record)

    return final_list
