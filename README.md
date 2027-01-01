# MétéoRisk 🌩️

**Data engineering · ETL orchestration · Analytics**

A weather-risk ETL pipeline and analytics dashboard that ingests 7-day meteorological forecasts for Moroccan cities, scores them by delivery-disruption risk, and visualises the results in an interactive Streamlit dashboard.

---

## Architecture

```
Open-Meteo API
      │
      ▼
[Bronze Layer] ──► CSV  (raw API response)
      │
      ▼
[Silver Layer] ──► CSV  (cleaned, categorised, risk-scored)
      │
      ▼
[Gold Layer]   ──► PostgreSQL  (cities · weather_forecasts · weather_risks)
      │
      ▼
[Dashboard]    ──► Streamlit + Plotly
```

Orchestration is handled by **Apache Airflow** running inside Docker.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.12 |
| ORM | SQLAlchemy 2.0 |
| Database | PostgreSQL 17 |
| Transformation | Pandas 3 |
| Dashboard | Streamlit + Plotly |
| Orchestration | Apache Airflow 3 |
| Containerisation | Docker / docker-compose |
| Weather API | Open-Meteo (free, no key required) |

---

## Project Structure

```text
M-t-oRisk/
├── data/
│   ├── cities.csv          # Seed list of Moroccan cities with coordinates
│   ├── bronze/             # Raw weather CSVs (one per run date)
│   └── silver/             # Cleaned & enriched CSVs (one per run date)
├── src/
│   ├── db/
│   │   ├── config.py       # DB URL from env vars
│   │   ├── connection.py   # SQLAlchemy engine
│   │   ├── models.py       # ORM models: City, WeatherForecast, WeatherRisk
│   │   ├── migrate.py      # Create all tables
│   │   └── rollback.py     # Drop all tables
│   ├── extractions/
│   │   ├── cities.py       # Load city list from CSV
│   │   └── weather.py      # Fetch 7-day forecast from Open-Meteo
│   ├── transformations/
│   │   └── silver.py       # Clean, QA, categorise, risk-score
│   ├── load/
│   │   └── gold.py         # Upsert into PostgreSQL
│   └── sql/
│       └── analysis.sql    # Ad-hoc analytical queries
├── dashboard/
│   └── app.py              # Streamlit dashboard
├── dags/                   # Airflow DAGs (orchestration)
│   ├── __init__.py
│   └── main.py             # weather_data_pipeline DAG (extract >> transform >> load)
├── uml/
│   └── ClassDiagram.puml   # PlantUML class diagram
├── Dockerfile              # Python / Streamlit image
├── Dockerfile.airflow      # Airflow image
├── docker-compose.yml      # Full stack (Postgres x2, pgAdmin, Python, Streamlit, Airflow)
├── requirements.txt
└── .env.example            # Copy to .env and fill in credentials
```

---

## Pipeline Orchestration (Airflow)

The pipeline is orchestrated with Apache Airflow via the `weather_data_pipeline` DAG (`dags/main.py`), running on a `@daily` schedule:

```
[extract] ──► [transform] ──► [load]
```

- **`extract` task**: Ingests 7-day meteorological forecasts from Open-Meteo for all configured Moroccan cities and stores raw data in `data/bronze/`.
- **`transform` task**: Cleans values, performs quality checks, and calculates weighted delivery disruption scores, saving output in `data/silver/`.
- **`load` task**: Upserts dimensional cities, forecast metrics, and calculated risk levels into the PostgreSQL Gold layer.

### Triggering the Pipeline

- **Via Airflow Web UI**: Navigate to [http://localhost:8080](http://localhost:8080), unpause `weather_data_pipeline`, and click **Trigger DAG**.
- **Via Docker CLI**:
  ```bash
  docker compose exec airflow airflow dags trigger weather_data_pipeline
  ```

---

## Getting Started

**Requirements:** Git, Docker Engine and Docker Compose v2; internet access for forecasts and container/dependency downloads. Review `.env.example` and replace local credentials before starting. Do not commit `.env`.

### 1. Clone & configure

```bash
git clone https://github.com/Badr-Eddine-Slaoui/M-t-oRisk.git
cd M-t-oRisk
cp .env.example .env   # edit with your passwords / ports
```

### 2. Start the stack

The Airflow service uses standalone mode. Use the configured host ports in `.env` if they differ from the examples below.

```bash
docker compose up -d
```

### 3. Initialize the database schema

```bash
docker compose exec python python -m src.db.migrate
```

### 4. Trigger the pipeline

Run via Airflow (recommended):
```bash
docker compose exec airflow airflow dags trigger weather_data_pipeline
```

Or run standalone inside the python container:
```bash
docker compose exec python python -c "from src.extractions.weather import bronze_extraction_pipeline; from src.transformations.silver import silver_transformation_pipeline; from src.load.gold import gold_load_pipeline; bronze_extraction_pipeline(); silver_transformation_pipeline(); gold_load_pipeline()"
```

### 5. Access Dashboards & Tools

- **Streamlit Dashboard**: [http://localhost:8501](http://localhost:8501)
- **Airflow UI**: [http://localhost:8080](http://localhost:8080)
- **pgAdmin**: [http://localhost:5050](http://localhost:5050)

---

## Risk Scoring Model

The `weather_risk_score` is a weighted sum of four factor scores (0-100 each):

| Factor | Weight | Inputs |
|--------|--------|--------|
| Temperature | 15% | `temperature_2m_max` |
| Precipitation | 35% | `precipitation_sum` |
| Wind | 30% | `windspeed_10m_max`, `windgusts_10m_max` |
| Weather code | 20% | `weathercode` (WMO standard) |

Risk categories are based on score boundaries at 20, 40, 60 and 80: Very Low (<20), Low (20–<40), Moderate (40–<60), High (60–<80), Extreme (≥80). The score is a rule-based indicator, not a trained ML prediction or calibrated probability.

Delivery impact: **Low Impact** · **Moderate Impact** · **High Impact**

---

## Source audit and next steps

The pipeline follows the extract → transform → load flow in `dags/main.py`. The Gold layer uses SQLAlchemy and uniqueness constraints on city/date pairs; repeated forecasts update those rows rather than preserving issuance history. The dashboard includes date-filtered temperatures, precipitation, risk rankings, delivery-impact and weekday/weekend analyses.

| Priority | Finding | Recommended follow-up |
|---|---|---|
| High | The extraction loop uses `zip_longest` but indexes each original list; uneven API arrays can raise an index error. | Validate array lengths and test partial responses. |
| High | The Silver/Gold input paths are calculated at module import from the current date. | Pass the Airflow logical run date explicitly and test retries across midnight. |
| Medium | Requests that fail are logged and skipped, without a minimum completeness check. | Add retry/backoff and a city coverage threshold before loading. |
| Medium | Gold upserts occur in separate transactions. | Test reruns and partial-load recovery; consider atomic batch upserts. |
| Medium | The risk formula does not use observed delivery outcomes. | Calibrate thresholds against actual delivery data before operational use. |

Static review only; no Docker startup, live external requests or integration tests were performed. No automated test suite is tracked. Use `docker compose ps`, the Airflow task logs and the database tables to verify a local run.

## Project metadata

- **Skills:** Python, SQL, ETL orchestration, data quality, relational modeling, dashboard analytics, Docker Compose
- **Data source:** Open-Meteo forecast API and the tracked city CSV; existing Bronze/Silver CSVs are snapshots, not live observations.
- **Scope:** educational data-engineering and decision-support prototype.

## License

[MIT License](LICENSE). Existing license and copyright remain unchanged.
