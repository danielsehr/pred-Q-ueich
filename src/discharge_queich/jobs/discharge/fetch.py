import requests
import pandas as pd

from discharge_queich.configs import settings
from discharge_queich.utils.logger import logger


discharge_settings = settings.ingestion.discharge


def fetch_discharge() -> pd.DataFrame:
    try:
        response = requests.get(
            discharge_settings.url, headers=discharge_settings.headers, timeout=30
        )
        response.raise_for_status()

        return pd.DataFrame(response.json())

    except requests.RequestException:
        logger.exception("Failed to fetch discharge data: %s")
        raise
