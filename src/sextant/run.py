import csv
import datetime
from pathlib import Path

import httpx
import sqlmodel

from sextant.adapters import ashby, greenhouse
from sextant.store import upsert_records

ADAPTER_MAPPING = {"ashby": ashby, "greenhouse": greenhouse}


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
                print(f"COMPANY: {com['name']}")
                print(f"ATS: {com['ats']}")
                print(f"RESULTS LEN: {len(parse_result)}")
            except httpx.HTTPError as e:
                failed_companies.append(com["name"])
                print(f"Company {com['name']} with ats {com['ats']} failed")
                print("Error: ", e)

            print("=-=-=-=-=-=-=-=-=-=-")

    print(f"Failed companies: {len(failed_companies)}")
    if len(failed_companies) > 0:
        print(", ".join(failed_companies))


if __name__ == "__main__":
    root_path = Path(__file__).resolve().parent.parent.parent
    print(len(read_companies(root_path / "data" / "companies.csv")))
    call_adapters(root_path / "data" / "companies.csv", root_path / "sextant.db")
