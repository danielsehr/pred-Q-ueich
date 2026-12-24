import pandas as pd


def hampel_filter(
    series: pd.DataFrame,
    window: int = 7,
    n_sigmas: int = 3,
) -> pd.DataFrame:

    rolling_median = series.rolling(window, center=True).median()

    mad = (series - rolling_median).abs().rolling(window, center=True).median()

    threshold = n_sigmas * 1.4826 * mad

    outliers = (series - rolling_median).abs() > threshold

    return series.mask(outliers, rolling_median)


def prepare_data(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["datestring"] = pd.to_datetime(df["datum"], format="%d.%m.%Y %H:%M")

    df["abfluss"] = pd.to_numeric(
        df["abfluss"].str.replace(",", ".", regex=False), errors="coerce"
    )

    df = (
        df[["datestring", "abfluss"]]
        .rename(columns={"datestring": "timestamp", "abfluss": "discharge"})
        .set_index("timestamp")
        .sort_index()
    )

    df = hampel_filter(df)

    df = df.dropna(subset=["discharge"])

    return df
