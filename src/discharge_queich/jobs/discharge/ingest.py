from discharge_queich.database.queries.discharge import (
    IngestionResult,
    write_to_db,
)
from discharge_queich.jobs.discharge.fetch import fetch_discharge
from discharge_queich.jobs.discharge.processing import prepare_data


def ingest_discharge() -> IngestionResult:
    df = fetch_discharge()

    df = prepare_data(df)

    ingestion_result = write_to_db(df)

    return ingestion_result
