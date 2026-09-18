from .models import Base
from .connection import engine
from src.utils.logger import get_logger

logger = get_logger(__name__)

logger.info("Création de la base de données...")
Base.metadata.create_all(engine)
logger.info("Base de données crée.")