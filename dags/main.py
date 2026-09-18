from datetime import datetime
from airflow.sdk import DAG, task
from src.extractions.weather import bronze_extraction_pipeline
from src.transformations.silver import silver_transformation_pipeline
from src.load.gold import gold_load_pipeline
from src.utils.logger import get_logger

logger = get_logger(__name__)

with DAG(
    dag_id="weather_data_pipeline",
    description="Pipeline for processing weather data",
    start_date=datetime(2026, 9, 17),
    schedule="@daily",
    catchup=False,
) as dag:

    @task
    def extract():
        logger.info("Extraction des données météorologiques en cours...")
        bronze_extraction_pipeline()
        logger.info("Extraction des données météorologiques terminée.")

    @task
    def transform():
        logger.info("Transformation des données météorologiques en cours...")
        silver_transformation_pipeline()
        logger.info("Transformation des données météorologiques terminée.")

    @task
    def load():
        logger.info("Chargement des données météorologiques en cours...")
        gold_load_pipeline()
        logger.info("Chargement des données météorologiques terminée.")

    extract() >> transform() >> load()