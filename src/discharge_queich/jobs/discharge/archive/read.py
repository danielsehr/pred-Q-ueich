from pathlib import Path

import pandas as pd

dtype_dict = {
    "Messstellennummer": int,
    "Messstellenbezeichnung": str,
    "Datum": str,
    "Abfluss in m3/s": float,
}


def read_recent_archive_data(
    filepath: str | Path, dtype_dict: dict = dtype_dict
) -> pd.DataFrame:
    df = pd.read_csv(
        filepath_or_buffer=filepath,
        sep=";",
        decimal=",",
        na_values="-",
        dtype=dtype_dict,
    )

    return df
