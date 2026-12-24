from unittest.mock import Mock

import pandas as pd
import pytest

from discharge_queich.jobs.discharge import ingest


class TestIngestDischarge:
    def test_ingestion_pipeline(self, mocker: Mock):
        raw_df = pd.DataFrame({"raw": [1, 2, 3]})
        processed_df = pd.DataFrame({"discharge": [10, 20, 30]})

        expected_result = object()

        mock_fetch = mocker.patch(
            "discharge_queich.jobs.discharge.ingest.fetch_discharge",
            return_value=raw_df,
        )

        mock_prepare = mocker.patch(
            "discharge_queich.jobs.discharge.ingest.prepare_data",
            return_value=processed_df,
        )

        mock_write = mocker.patch(
            "discharge_queich.jobs.discharge.ingest.write_to_db",
            return_value=expected_result,
        )

        result = ingest.ingest_discharge()

        mock_fetch.assert_called_once()
        mock_prepare.assert_called_once_with(raw_df)
        mock_write.assert_called_once_with(processed_df)

        assert result is expected_result

    def test_stops_pipeline_when_fetch_fails(self, mocker: Mock):
        mock_fetch = mocker.patch(
            "discharge_queich.jobs.discharge.ingest.fetch_discharge",
            side_effect=ConnectionError("Connection failed"),
        )

        mock_prepare = mocker.patch(
            "discharge_queich.jobs.discharge.ingest.prepare_data"
        )

        mock_write = mocker.patch("discharge_queich.jobs.discharge.ingest.write_to_db")

        with pytest.raises(ConnectionError):
            ingest.ingest_discharge()

        mock_fetch.assert_called_once()
        mock_prepare.assert_not_called()
        mock_write.assert_not_called()
