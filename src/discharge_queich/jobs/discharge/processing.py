from datetime import datetime
from typing import TypedDict

import numpy as np
import pandas as pd

from discharge_queich.utils.logger import logger


class DischargeRecord(TypedDict):
    timestamp: datetime
    discharge: float


def hampel_filter(df: pd.DataFrame, window_size: int = 5, n_sigma: float = 3) -> pd.DataFrame:
    """
    Taken from:
    https://github.com/MichaelisTrofficus/hampel_filter/blob/master/src/hampel/extension/hampel.pyx
    """
    series = df["discharge"]
    data = series.to_numpy(dtype=np.float64)
    
    data_len = data.shape[0]
    filtered_data = data.copy()
    half_window = window_size // 2

    thresholds = np.empty(shape=data_len, dtype=np.float64)
    median_absolute_deviations = np.empty(data_len, dtype=np.float64)
    medians = np.empty(data_len, dtype=np.float64)


    for i in range(half_window, data_len - half_window):
        window = data[i - half_window : i + half_window + 1].copy()
        window_length = len(window)
        median = np.median(window)
        

        for j in range(window_length):
            window[j] = np.abs(window[j] - median)


        median_absolute_deviation = np.median(window)
        threshold = n_sigma * 1.4826 * median_absolute_deviation
        thresholds[i] = threshold
        median_absolute_deviations[i] = median_absolute_deviation
        medians[i] = median


        if abs(data[i] - median) > threshold:
            filtered_data[i] = median

    
    df_filtered = pd.Series(filtered_data, index=series.index, name=series.name).to_frame()

    return df_filtered


def interpolate_short_gaps(
    series: pd.Series,
    max_gap: int = 2,
) -> pd.DataFrame:
    if not isinstance(series.index, pd.DatetimeIndex):
        raise TypeError("Series must have a DatetimeIndex.")

    if not series.index.is_monotonic_increasing:
        raise ValueError("Series index must be sorted.")

    if not series.index.is_unique:
        raise ValueError("Series index must be unique.")

    if max_gap < 1:
        raise ValueError("max_gap must be at least 1.")

    missing = series.isna()

    # Identify consecutive missing-value groups.
    groups = missing.ne(missing.shift()).cumsum()
    gap_lengths = missing.groupby(groups).transform("sum")

    # Only interpolate gaps within the configured maximum length.
    eligible = missing & (gap_lengths <= max_gap)

    interpolated = series.interpolate(
        method="time",
        limit_area="inside",
    )

    result = series.copy()
    result.loc[eligible] = interpolated.loc[eligible]

    return pd.DataFrame(
        {
            "discharge": result,
        },
        index=series.index,
    )


def format_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["datetime"] = pd.to_datetime(df["datum"], format="%d.%m.%Y %H:%M")

    df["abfluss"] = pd.to_numeric(
        df["abfluss"].astype("string").str.replace(",", ".", regex=False),
        errors="coerce",
        
    )

    df = (
        df[["datetime", "abfluss"]]
        .rename(columns={"datetime": "timestamp", "abfluss": "discharge"})
        .set_index("timestamp")
        .sort_index()
    )

    return df


def process_discharge_data(
    df: pd.DataFrame, last_timestamp: str | datetime | None
) -> pd.DataFrame:
    df = format_dataframe(df=df)

    # df = hampel_filter(df, window_size=5)

    # df = df.dropna(subset=["discharge"])

    if last_timestamp is not None:
        df = df[df.index > last_timestamp]

    if df.empty:
        logger.info("[DISCHARGE] No new data.")

    return df


def prepare_for_db(df: pd.DataFrame) -> list[DischargeRecord]:
    records = (
        df.reset_index()
        .rename(columns={"index": "timestamp"})
        .to_dict(orient="records")
    )

    return records
