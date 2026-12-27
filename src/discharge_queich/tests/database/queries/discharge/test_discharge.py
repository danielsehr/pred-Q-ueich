from datetime import datetime
from sqlalchemy.orm import Session

from discharge_queich.database.models import Discharge
from discharge_queich.database.queries.discharge import get_last_timestamp, write_to_db, IngestionResult


class TestIngestionResult:
    def test_changed_is_false_when_nothing_was_inserted(self):
        result = IngestionResult(inserted=0)

        assert result.changed is False


    def test_changed_is_true_when_records_were_affected(self):
        result = IngestionResult(inserted=2)

        assert result.changed is True


class TestGetLastTimestamp:
    def test_returns_none_when_database_is_empty(self, db_session: Session):
        result = get_last_timestamp(session=db_session)

        assert result is None


    def test_returns_latest_timestamp(self, db_session: Session):
        timestamps = [
            datetime(2026, 1, 1, 0, 0),
            datetime(2026, 1, 2, 0, 0),
            datetime(2026, 1, 3, 0, 0),
        ]

        for timestamp in timestamps:
            db_session.add(
                Discharge(timestamp=timestamp, discharge=10.0)
            )

        db_session.flush()

        result = get_last_timestamp(session=db_session)

        assert result == timestamps[-1]


class TestWriteToDb:
    def test_inserts_new_records(self, db_session: Session):
        
        records = [
            {
                "timestamp": datetime(2026, 1, 1, 0, 0),
                "discharge": 10.5,
            },
            {
                "timestamp": datetime(2026, 1, 1, 0, 15),
                "discharge": 12.5,
            },
        ]

        result = write_to_db(session=db_session, records=records)

        assert isinstance(result, IngestionResult)
        assert result.inserted == 2

        db_session.flush()

        assert db_session.query(Discharge).count() == 2


    def test_updates_existing_records_on_conflict(self, db_session: Session):
        timestamp = datetime(2026, 1, 1, 0, 0)

        db_session.add(
            Discharge(timestamp=timestamp, discharge=10.0)
        )
        db_session.flush()

        records = [
            {
                "timestamp": timestamp,
                "discharge": 25.0,
            }
        ]

        result = write_to_db(session=db_session, records=records)

        assert result.inserted == 1

        updated_record = db_session.get(Discharge, timestamp)

        assert updated_record.discharge == 25.0
        assert db_session.query(Discharge).count() == 1


    def test_inserts_and_updates_records_in_same_operation(self, db_session: Session):
        existing_timestamp = datetime(2026, 1, 1, 0, 0)
        new_timestamp = datetime(2026, 1, 1, 0, 15)

        db_session.add(
            Discharge(timestamp=existing_timestamp, discharge=10.0)
        )
        db_session.flush()

        records = [
            {
                "timestamp": existing_timestamp,
                "discharge": 20.0,
            },
            {
                "timestamp": new_timestamp,
                "discharge": 30.0,
            },
        ]

        result = write_to_db(session=db_session, records=records)

        assert result.inserted == 2

        assert db_session.query(Discharge).count() == 2

        updated_record = db_session.get(Discharge, existing_timestamp)
        new_record = db_session.get(Discharge, new_timestamp)

        assert updated_record.discharge == 20.0
        assert new_record.discharge == 30.0