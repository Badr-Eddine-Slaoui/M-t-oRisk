from sqlalchemy import create_engine
from .config import DB_URL
from src.utils.logger import get_logger

logger = get_logger(__name__)

logger.info(f"Connecting to the database...")
engine = create_engine(DB_URL)
logger.info("Database connection established.")