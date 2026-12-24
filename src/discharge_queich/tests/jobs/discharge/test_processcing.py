import pandas as pd
import pytest

from discharge_queich.jobs.discharge.processing import (
    hampel_filter,
    prepare_data,
)


class TestHampelFilter:
    def test_replaces_outlier_with_rolling_median(self):
        df = pd.DataFrame({"discharge": [10, 10, 10, 100, 10, 10, 10]})

        result = hampel_filter(df, window=3)

        assert result.loc[3, "discharge"] == 10

    def test_preserves_normal_values(self):
        df = pd.DataFrame({"discharge": [10, 11, 10, 12, 11, 10, 11]})

        result = hampel_filter(df)

        pd.testing.assert_frame_equal(result, df)

    def test_does_not_modify_original_dataframe(self):
        df = pd.DataFrame({"discharge": [10, 10, 10, 100, 10, 10, 10]})

        original = df.copy()

        hampel_filter(df, window=3)

        pd.testing.assert_frame_equal(df, original)


class TestPrepareData:
    def test_converts_and_sorts_data(self):
        df = pd.DataFrame(
            {
                "datum": [
                    "02.01.2026 00:00",
                    "01.01.2026 00:00",
                ],
                "abfluss": ["12,5", "10,0"],
            }
        )

        result = prepare_data(df)

        assert isinstance(result.index, pd.DatetimeIndex)
        assert result.index.is_monotonic_increasing

        assert list(result.columns) == ["discharge"]

        assert result["discharge"].tolist() == [10.0, 12.5]

    def test_removes_invalid_discharge_values(self):
        df = pd.DataFrame(
            {
                "datum": [
                    "01.01.2026 00:00",
                    "01.01.2026 00:15",
                ],
                "abfluss": ["10,5", "invalid"],
            }
        )

        result = prepare_data(df)

        assert len(result) == 1
        assert result["discharge"].iloc[0] == 10.5

    def test_does_not_modify_original_dataframe(self):
        df = pd.DataFrame(
            {
                "datum": ["01.01.2026 00:00"],
                "abfluss": ["10,5"],
            }
        )

        original = df.copy()

        prepare_data(df)

        pd.testing.assert_frame_equal(df, original)

    def test_raises_error_for_missing_columns(self):
        df = pd.DataFrame({"datum": ["01.01.2026 00:00"]})

        with pytest.raises(KeyError):
            prepare_data(df)
