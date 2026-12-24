from unittest.mock import Mock

import pandas as pd
import pytest
import requests

from discharge_queich.jobs.discharge import fetch


class TestFetchDischarge:
    def test_fetches_discharge_data(self, mocker: Mock):
        mock_response = mocker.Mock()

        mock_response.json.return_value = [
            {"datum": "01.01.2026 00:00", "abfluss": "10,5"},
            {"datum": "01.01.2026 00:15", "abfluss": "11,0"},
        ]

        mock_get = mocker.patch(
            "discharge_queich.jobs.discharge.fetch.requests.get",
            return_value=mock_response,
        )

        result = fetch.fetch_discharge()

        assert isinstance(result, pd.DataFrame)
        assert len(result) == 2

        mock_get.assert_called_once_with(
            fetch.discharge_settings.url,
            headers=fetch.discharge_settings.headers,
            timeout=30,
        )

        mock_response.raise_for_status.assert_called_once()

    def test_raises_exception_when_request_fails(self, mocker: Mock):
        mocker.patch(
            "discharge_queich.jobs.discharge.fetch.requests.get",
            side_effect=requests.ConnectionError("Connection failed"),
        )

        with pytest.raises(requests.ConnectionError):
            fetch.fetch_discharge()

    def test_raises_exception_when_http_error_occurs(self, mocker: Mock):
        mock_response = mocker.Mock()

        mock_response.raise_for_status.side_effect = requests.HTTPError("404 Not Found")

        mocker.patch(
            "discharge_queich.jobs.discharge.fetch.requests.get",
            return_value=mock_response,
        )

        with pytest.raises(requests.HTTPError):
            fetch.fetch_discharge()
