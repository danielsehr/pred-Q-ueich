import pandas as pd


def format_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["datetime"] = pd.to_datetime(df["Datum"], format="%d.%m.%Y %H:%M")

    if df["Abfluss in m3/s"] is str:
        df["Abfluss in m3/s"] = pd.to_numeric(
            df["Abfluss in m3/s"].astype("string").str.replace(",", ".", regex=False),
            errors="coerce",
        )

    df = (
        df[["datetime", "Abfluss in m3/s"]]
        .rename(columns={"datetime": "timestamp", "Abfluss in m3/s": "discharge"})
        .set_index("timestamp")
        .sort_index()
    )

    return df
