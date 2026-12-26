import numpy as np
import pandas as pd
import pytest

from discharge_queich.jobs.discharge.processing import (
    format_dataframe,
    # hampel_filter,
    interpolate_short_gaps,
    prepare_for_db,
    process_discharge_data,
)

# Outcommented till hampel filter is used in post-processing step of discharge data
# class TestHampelFilter:
#     def test_replaces_outlier_with_rolling_median(self):
#         df = pd.DataFrame(
#             {"discharge": [10, 10, 10, 100, 10, 10, 10]}, dtype=np.float64
#         )

#         result = hampel_filter(df=df, window_size=5, n_sigma=3)

#         assert result.loc[3, "discharge"] == 10

#     def test_preserves_normal_values(self):
#         df = pd.DataFrame({"discharge": [10, 11, 10, 12, 11, 10, 11]}, dtype=np.float64)

#         result = hampel_filter(df=df, window_size=5, n_sigma=3)

#         pd.testing.assert_frame_equal(result, df)

#     def test_preserves_missing_values(self):
#         df = pd.DataFrame(
#             {"discharge": [10, 11, np.nan, 10, 11, 9, 10, 11]}, dtype=np.float64
#         )

#         result = hampel_filter(df=df, window_size=5, n_sigma=3)

#         assert pd.isna(result.loc[2, "discharge"])

#     def test_handles_constant_series(self):
#         df = pd.DataFrame({"discharge": [10.0] * 10}, dtype=np.float64)

#         result = hampel_filter(df=df, window_size=5, n_sigma=3)

#         pd.testing.assert_frame_equal(result, df)

#     def test_does_not_modify_original_dataframe(self):
#         df = pd.DataFrame(
#             {"discharge": [10, 10, 10, 100, 10, 10, 10]}, dtype=np.float64
#         )

#         original = df.copy()

#         hampel_filter(df=df, window_size=5, n_sigma=3)

#         pd.testing.assert_frame_equal(df, original)


class TestInterpolateShortGaps:
    def test_interpolates_short_gaps(self):
        index = pd.date_range("2026-01-01", periods=6, freq="h")

        series = pd.Series(
            [10.0, np.nan, 30.0, np.nan, np.nan, 60.0],
            index=index,
        )

        result = interpolate_short_gaps(series, max_gap=2)

        expected = pd.Series(
            [10.0, 20.0, 30.0, 40.0, 50.0, 60.0],
            index=index,
            name="discharge",
        )

        pd.testing.assert_series_equal(result["discharge"], expected)

    def test_does_not_interpolate_long_gaps(self):
        index = pd.date_range("2026-01-01", periods=6, freq="h")

        series = pd.Series(
            [10.0, np.nan, np.nan, np.nan, 50.0, 60.0],
            index=index,
        )

        result = interpolate_short_gaps(series, max_gap=2)

        assert result["discharge"].iloc[1:4].isna().all()

    def test_does_not_extrapolate_leading_or_trailing_gaps(self):
        index = pd.date_range("2026-01-01", periods=6, freq="h")

        series = pd.Series(
            [np.nan, 10.0, 20.0, 30.0, np.nan, np.nan],
            index=index,
        )

        result = interpolate_short_gaps(series, max_gap=2)

        assert pd.isna(result["discharge"].iloc[0])
        assert pd.isna(result["discharge"].iloc[4])
        assert pd.isna(result["discharge"].iloc[5])

    def test_returns_dataframe_with_discharge_column(self):
        index = pd.date_range("2026-01-01", periods=3, freq="h")
        series = pd.Series([10.0, np.nan, 30.0], index=index)

        result = interpolate_short_gaps(series)

        assert isinstance(result, pd.DataFrame)
        assert list(result.columns) == ["discharge"]
        pd.testing.assert_index_equal(result.index, index)

    def test_raises_error_for_non_datetime_index(self):
        series = pd.Series([10.0, np.nan, 30.0])

        with pytest.raises(TypeError, match="DatetimeIndex"):
            interpolate_short_gaps(series)

    def test_raises_error_for_unsorted_index(self):
        index = pd.to_datetime(["2026-01-02", "2026-01-01", "2026-01-03"])
        series = pd.Series([10.0, np.nan, 30.0], index=index)

        with pytest.raises(ValueError, match="sorted"):
            interpolate_short_gaps(series)

    def test_raises_error_for_duplicate_index(self):
        index = pd.to_datetime(["2026-01-01", "2026-01-01", "2026-01-02"])
        series = pd.Series([10.0, np.nan, 30.0], index=index)

        with pytest.raises(ValueError, match="unique"):
            interpolate_short_gaps(series)

    @pytest.mark.parametrize("max_gap", [0, -1])
    def test_raises_error_for_invalid_max_gap(self, max_gap: int):
        index = pd.date_range("2026-01-01", periods=3, freq="h")
        series = pd.Series([10.0, np.nan, 30.0], index=index)

        with pytest.raises(ValueError, match="at least 1"):
            interpolate_short_gaps(series, max_gap=max_gap)


class TestFormatData:
    def test_formats_dataframe_correctly(self):
        df = pd.DataFrame(
            {
                "datum": [
                    "02.01.2026 00:00",
                    "01.01.2026 00:00",
                ],
                "abfluss": ["12,5", "10,2"],
            }
        )

        result = format_dataframe(df)

        expected = pd.DataFrame(
            {"discharge": pd.array([10.2, 12.5], dtype="Float64")},
            index=pd.DatetimeIndex(
                ["2026-01-01", "2026-01-02"],
                name="timestamp",
            ),
        )

        pd.testing.assert_frame_equal(result, expected)

    def test_converts_invalid_discharge_values_to_nan(self):
        df = pd.DataFrame(
            {
                "datum": ["01.01.2026 00:00", "02.01.2026 00:00"],
                "abfluss": ["10,5", "invalid"],
            }
        )

        result = format_dataframe(df)

        assert result["discharge"].iloc[0] == 10.5
        assert pd.isna(result["discharge"].iloc[1])

    def test_sorts_dataframe_by_timestamp(self):
        df = pd.DataFrame(
            {
                "datum": [
                    "03.01.2026 00:00",
                    "01.01.2026 00:00",
                    "02.01.2026 00:00",
                ],
                "abfluss": ["30", "10", "20"],
            }
        )

        result = format_dataframe(df)

        assert result.index.is_monotonic_increasing

    def test_does_not_modify_original_dataframe(self):
        df = pd.DataFrame(
            {
                "datum": ["01.01.2026 00:00"],
                "abfluss": ["10,5"],
            }
        )

        original = df.copy(deep=True)

        format_dataframe(df)

        pd.testing.assert_frame_equal(df, original)

    def test_raises_error_for_invalid_datetime(self):
        df = pd.DataFrame(
            {
                "datum": ["invalid"],
                "abfluss": ["10,5"],
            }
        )

        with pytest.raises(ValueError):
            format_dataframe(df)


class TestProcessDischargeData:
    def test_processes_discharge_data(self):
        df = pd.DataFrame(
            {
                "datum": [
                    "01.01.2026 00:00",
                    "01.01.2026 01:00",
                    "01.01.2026 02:00",
                    "01.01.2026 03:00",
                    "01.01.2026 04:00",
                    "01.01.2026 05:00",
                    "01.01.2026 06:00",
                    "01.01.2026 07:00",
                    "01.01.2026 08:00",
                ],
                "abfluss": [
                    "10",
                    "11",
                    "9",
                    "10",
                    "100",
                    "11",
                    "9",
                    "10",
                    "11",
                ],
            }
        )

        result = process_discharge_data(df, last_timestamp=None)

        assert isinstance(result, pd.DataFrame)
        assert list(result.columns) == ["discharge"]
        assert result.index.is_monotonic_increasing

        # Outcommented till hampel filter is used in post-processing step of discharge data
        # assert result.iloc[4]["discharge"] == 10

    def test_filters_data_after_last_timestamp(self):
        df = pd.DataFrame(
            {
                "datum": [
                    "01.01.2026 00:00",
                    "01.01.2026 01:00",
                    "01.01.2026 02:00",
                ],
                "abfluss": ["10", "20", "30"],
            }
        )

        last_timestamp = pd.Timestamp("2026-01-01 01:00")

        result = process_discharge_data(df, last_timestamp)

        assert len(result) == 1
        assert result.index[0] == pd.Timestamp("2026-01-01 02:00")

    def test_returns_all_data_when_last_timestamp_is_none(self):
        df = pd.DataFrame(
            {
                "datum": [
                    "01.01.2026 00:00",
                    "01.01.2026 01:00",
                ],
                "abfluss": ["10", "20"],
            }
        )

        result = process_discharge_data(df, last_timestamp=None)

        assert len(result) == 2

    def test_returns_empty_dataframe_when_no_new_data_exists(self):
        df = pd.DataFrame(
            {
                "datum": [
                    "01.01.2026 00:00",
                    "01.01.2026 01:00",
                ],
                "abfluss": ["10", "20"],
            }
        )

        last_timestamp = pd.Timestamp("2026-01-01 01:00")

        result = process_discharge_data(df, last_timestamp)

        assert result.empty
        assert list(result.columns) == ["discharge"]


class TestPrepareForDb:
    def test_converts_dataframe_to_records(self):
        df = pd.DataFrame(
            {"discharge": [10.5, 20.5]},
            index=pd.DatetimeIndex(
                ["2026-01-01", "2026-01-02"],
                name="timestamp",
            ),
        )

        result = prepare_for_db(df)

        expected = [
            {
                "timestamp": pd.Timestamp("2026-01-01"),
                "discharge": 10.5,
            },
            {
                "timestamp": pd.Timestamp("2026-01-02"),
                "discharge": 20.5,
            },
        ]

        assert result == expected

    def test_preserves_missing_discharge_values(self):
        df = pd.DataFrame(
            {"discharge": [10.5, np.nan]},
            index=pd.DatetimeIndex(
                ["2026-01-01", "2026-01-02"],
                name="timestamp",
            ),
        )

        result = prepare_for_db(df)

        assert len(result) == 2
        assert pd.isna(result[1]["discharge"])

    def test_returns_empty_list_for_empty_dataframe(self):
        df = pd.DataFrame(
            {"discharge": pd.Series(dtype=float)},
            index=pd.DatetimeIndex([], name="timestamp"),
        )

        result = prepare_for_db(df)

        assert result == []

    def test_handles_unnamed_datetime_index(self):
        df = pd.DataFrame(
            {"discharge": [10.5]},
            index=pd.DatetimeIndex(["2026-01-01"]),
        )

        result = prepare_for_db(df)

        assert "timestamp" in result[0]
        assert result[0]["timestamp"] == pd.Timestamp("2026-01-01")
