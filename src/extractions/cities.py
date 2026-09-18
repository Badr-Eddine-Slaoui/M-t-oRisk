from pathlib import Path
import pandas as pd
from src.utils.logger import get_logger

logger = get_logger(__name__)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CITIES_FILE = PROJECT_ROOT / "data" / "cities.csv"


def extract_cities_from_csv() -> pd.DataFrame:
    logger.info(f"Extracting cities from {CITIES_FILE}...")
    return pd.read_csv(CITIES_FILE)