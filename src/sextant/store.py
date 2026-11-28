import sqlmodel

from sextant.models import JobRow, NormalizedRecord


def upsert_records(session: sqlmodel.Session, records: list[NormalizedRecord]) -> None:

    for rec in records:
        stmnt = sqlmodel.select(JobRow).where(
            JobRow.external_id == rec.external_id, JobRow.source == rec.source
        )
        res = session.exec(stmnt).first()
        if res is None:
            # Build a JobRow from the record and add it to the session
            new_row = JobRow.model_validate(rec)
        else:
            new_data = rec.model_dump(exclude={"first_seen"})
            res.sqlmodel_update(new_data)
            res.closed_at = None
            new_row = res
        session.add(new_row)

    session.commit()
