# 🌍 Tourism & Heritage Analytics Data Warehouse
![Python](https://img.shields.io/badge/Python-3.11+-blue?style=for-the-badge&logo=python)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-336791?style=for-the-badge&logo=postgresql)
![dbt](https://img.shields.io/badge/dbt-1.8+-FF694B?style=for-the-badge&logo=dbt)
![Airflow](https://img.shields.io/badge/Airflow-2.0+-017CEE?style=for-the-badge&logo=apache-airflow)
![Azure](https://img.shields.io/badge/Azure-Synapse-0089D6?style=for-the-badge&logo=microsoft-azure)

An end-to-end Data Engineering project demonstrating a production-grade Tourism Analytics Warehouse. This project covers the full lifecycle from synthetic data generation to cloud-ready deployment.

---

## 📊 Key Metrics
*   **1.4 Million+** total records processed.
*   **5 Years** of historical tourism data (2019–2024).
*   **55 Heritage Sites** across 5 global regions.
*   **500,000+** Visit and Revenue events.
*   **Seasonal Analysis:** Ramadan dips, Summer peaks, and Holiday spikes.

---

## 🏗️ Architecture
```mermaid
graph TD
    A[Python: Faker Generator] -- CSVs --> B[data/raw]
    B -- psycopg2 --> C[(PostgreSQL: Staging)]
    C -- Python ETL: pipeline.py --> D[(PostgreSQL: DW Layer)]
    D -- dbt Transformations --> E[dbt Marts: Analytics Views]
    E -- Great Expectations --> F[Data Quality Report]
    
    subgraph "Orchestration"
        G[Apache Airflow]
    end
    
    G -.-> A
    G -.-> C
    G -.-> D
    G -.-> E
```

---

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.11+
- PostgreSQL instance running locally

### 2. Setup
```bash
git clone https://github.com/Ahmedhamdy796/tourism-analytics-dw.git
cd tourism-analytics-dw
pip install -r requirements.txt
cp .env.example .env # Update with your DB credentials
```

### 3. Run Pipeline
```bash
# Generate data and load to Staging
python etl/generate_data.py
python etl/extract.py

# Load to Data Warehouse
python etl/pipeline.py

# Run dbt transformations
python run_dbt.py run
python run_dbt.py test

# Run Data Quality Suite
python tests/data_quality_suite.py
```

---

## 📂 Documentation
- 📖 [dbt Lineage & Models](docs/index.html)
- ✅ [Data Quality (Great Expectations) Report](docs/ge_report.html)

---

## ☁️ Cloud Deployment (Azure)
This warehouse is designed for Azure Synapse Analytics.
- **IaC:** Deploy infrastructure using `sql/synapse_deploy.bicep`.
- **Ingestion:** Use `sql/synapse_polybase.sql` for high-speed ADLS Gen2 loading.

### Azure Development Cost Estimate
| Service | Tier | Est. Cost (Monthly) |
| :--- | :--- | :--- |
| **Azure Synapse (SQL Pool)** | DW100c (Paused 20h/day) | ~$120.00 |
| **ADLS Gen2** | 100GB (Standard LRS) | ~$2.00 |
| **Azure Data Factory** | 100 Pipeline Runs | ~$5.00 |
| **Total Est. Cost** | | **~$127.00/mo** |

---

## 🛠️ Project Structure
- `/etl`: Python ETL modules (extract, transform, load, pipeline).
- `/sql`: DDL and Synapse deployment scripts.
- `/dbt_project`: dbt models, tests, and configurations.
- `/airflow/dags`: Orchestration workflow.
- `/tests`: Great Expectations data quality suite.
- `/docs`: Generated project documentation and reports.
