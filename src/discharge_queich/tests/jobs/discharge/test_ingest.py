from unittest.mock import Mock

import pandas as pd
import pytest

from discharge_queich.jobs.discharge import ingest


class TestIngestDischarge:
    def test_ingests_discharge_data(self, mocker: Mock):
        # Arrange
        raw_df = pd.DataFrame({"abfluss": [10.0]})
        processed_df = pd.DataFrame({"discharge": [10.0]})

        last_timestamp = pd.Timestamp("2026-01-01")

        records = [
            {
                "timestamp": pd.Timestamp("2026-01-02"),
                "discharge": 10.0,
            }
        ]

        expected_result = mocker.Mock(spec=ingest.IngestionResult)

        session = mocker.Mock()
        session_local = mocker.patch.object(ingest, "SessionLocal")
        session_local.begin.return_value.__enter__.return_value = session

        fetch_mock = mocker.patch(
            "discharge_queich.jobs.discharge.ingest.fetch_discharge",
            return_value=raw_df,
        )

        timestamp_mock = mocker.patch(
            "discharge_queich.jobs.discharge.ingest.get_last_timestamp",
            return_value=last_timestamp,
        )

        process_mock = mocker.patch(
            "discharge_queich.jobs.discharge.ingest.process_discharge_data",
            return_value=processed_df,
        )

        prepare_mock = mocker.patch(
            "discharge_queich.jobs.discharge.ingest.prepare_for_db",
            return_value=records,
        )

        write_mock = mocker.patch(
            "discharge_queich.jobs.discharge.ingest.write_to_db",
            return_value=expected_result,
        )

        # Act
        result = ingest.ingest_discharge()

        # Assert
        assert result is expected_result

        fetch_mock.assert_called_once_with()

        timestamp_mock.assert_called_once_with(session=session)

        process_mock.assert_called_once_with(
            df=raw_df,
            last_timestamp=last_timestamp,
        )

        prepare_mock.assert_called_once_with(processed_df)

        write_mock.assert_called_once_with(
            session=session,
            records=records,
        )

    def test_does_not_write_when_no_new_records_exist(self, mocker: Mock):
        raw_df = pd.DataFrame()
        processed_df = pd.DataFrame()

        session = mocker.Mock()
        session_local = mocker.patch.object(ingest, "SessionLocal")
        session_local.begin.return_value.__enter__.return_value = session

        mocker.patch(
            "discharge_queich.jobs.discharge.ingest.fetch_discharge",
            return_value=raw_df,
        )

        mocker.patch(
            "discharge_queich.jobs.discharge.ingest.get_last_timestamp",
            return_value=None,
        )

        mocker.patch(
            "discharge_queich.jobs.discharge.ingest.process_discharge_data",
            return_value=processed_df,
        )

        mocker.patch(
            "discharge_queich.jobs.discharge.ingest.prepare_for_db",
            return_value=[],
        )

        write_mock = mocker.patch(
            "discharge_queich.jobs.discharge.ingest.write_to_db",
        )

        # Act
        result = ingest.ingest_discharge()

        # Assert
        assert isinstance(result, ingest.IngestionResult)

        write_mock.assert_not_called()

    def test_propagates_database_errors(self, mocker: Mock):
        # Arrange
        session = mocker.Mock()
        session_local = mocker.patch.object(ingest, "SessionLocal")
        session_local.begin.return_value.__enter__.return_value = session

        mocker.patch(
            "discharge_queich.jobs.discharge.ingest.fetch_discharge",
            return_value=pd.DataFrame(),
        )

        mocker.patch(
            "discharge_queich.jobs.discharge.ingest.get_last_timestamp",
            return_value=None,
        )

        mocker.patch(
            "discharge_queich.jobs.discharge.ingest.process_discharge_data",
            return_value=pd.DataFrame({"discharge": [10.0]}),
        )

        mocker.patch(
            "discharge_queich.jobs.discharge.ingest.prepare_for_db",
            return_value=[{"timestamp": pd.Timestamp("2026-01-01"), "discharge": 10.0}],
        )

        mocker.patch(
            "discharge_queich.jobs.discharge.ingest.write_to_db",
            side_effect=RuntimeError("Database error"),
        )

        # Act / Assert
        with pytest.raises(RuntimeError, match="Database error"):
            ingest.ingest_discharge()
