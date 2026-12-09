import csv
import datetime
import logging
import time
from pathlib import Path

import httpx
import sqlmodel

from sextant.adapters import ashby, greenhouse
from sextant.store import upsert_records

ADAPTER_MAPPING = {"ashby": ashby, "greenhouse": greenhouse}
logger = logging.getLogger(__name__)


def read_companies(companies_csv_path: Path) -> list[dict[str, str]]:
    valid_rows: list[dict[str, str]] = []

    with open(companies_csv_path, "r") as file:
        reader = csv.DictReader(file)
        for row in reader:
            if row["ats"] in ["ashby", "greenhouse"]:
                valid_rows.append(row)

    return valid_rows


def call_adapters(companies_csv_path: Path, db_filename: Path) -> None:
    companies = read_companies(companies_csv_path)
    seen_at = datetime.datetime.now(tz=datetime.UTC)
    failed_companies = []

    engine = sqlmodel.create_engine(f"sqlite:///{db_filename}")
    sqlmodel.SQLModel.metadata.create_all(engine)

    with sqlmodel.Session(engine) as session:
        for com in companies:
            adapter = ADAPTER_MAPPING[com["ats"]]
            try:
                fetch_result = adapter.fetch(com["board_token"])
                parse_result = adapter.parse(fetch_result, com["name"], seen_at)
                upsert_records(session, parse_result)
                logger.info(f"{com['name']} ({com['ats']}): {len(parse_result)} jobs")
            except httpx.HTTPStatusError as e:
                failed_companies.append(com["name"])
                logger.warning(
                    f"Company {com['name']} with ats {com['ats']}. Error Code: {e.response.status_code}"
                )
            except httpx.HTTPError as e:
                failed_companies.append(com["name"])
                logger.warning(
                    f"Company {com['name']} with ats {com['ats']} failed: {e}"
                )

    logger.info(f"Failed companies: {len(failed_companies)}")
    if failed_companies:
        logger.warning(", ".join(failed_companies))


if __name__ == "__main__":
    logging.basicConfig(
        format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S UTC",
        level=logging.INFO,
    )
    logging.Formatter.converter = time.gmtime
    logging.getLogger("httpx").setLevel(logging.WARNING)
    root_path = Path(__file__).resolve().parent.parent.parent
    call_adapters(root_path / "data" / "companies.csv", root_path / "sextant.db")
