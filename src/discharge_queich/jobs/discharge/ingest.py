from discharge_queich.database.db import SessionLocal
from discharge_queich.database.queries.discharge import (
    IngestionResult,
    get_last_timestamp,
    write_to_db,
)
from discharge_queich.jobs.discharge.fetch import fetch_discharge
from discharge_queich.jobs.discharge.processing import (
    prepare_for_db,
    process_discharge_data,
)


def ingest_discharge() -> IngestionResult:

    df = fetch_discharge()

    with SessionLocal.begin() as session:
        last_timestamp = get_last_timestamp(session=session)

        df = process_discharge_data(df=df, last_timestamp=last_timestamp)

        records = prepare_for_db(df)

        if not records:
            return IngestionResult()

        ingestion_result = write_to_db(session=session, records=records)

        return ingestion_result
