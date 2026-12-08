# Data Engineering AI Agents

A collection of independent AI-powered agents designed to extend a
Data Engineering environment with intelligent monitoring and data analysis.

## Agents

### 1. Airflow AI Monitoring Agent

An AI-powered monitoring system for Apache Airflow pipelines.

- Monitors Airflow DAG and task execution.
- Detects pipeline failures.
- Uses a local language model for failure analysis.
- Supports email notifications.
- Includes test DAGs for monitoring validation.

Technologies:
- Python
- Apache Airflow
- PyTorch
- Hugging Face Transformers
- Qwen2.5-0.5B-Instruct

### 2. AI Data Analyst Agent

A reusable AI-powered data analysis system.

- CSV, Excel and SQL data ingestion.
- Data profiling and quality analysis.
- Duplicate and anomaly detection.
- Statistical analysis.
- AI-generated insights with validation.
- Natural-language data querying.
- Power BI CSV exports.

Technologies:
- Python
- Pandas and NumPy
- Scikit-learn
- SQLAlchemy
- PyTorch
- Hugging Face Transformers
- Power BI

## Repository Structure

```text
data_engineering_ai/
|
|-- airflow_ai_monitor/
|   |-- monitor.py
|   |-- monitoring_test.py
|   |-- monitoring_failure_test.py
|   |-- requirements.txt
|
|-- data_analyst/
|   |-- ai/
|   |-- analysis/
|   |-- ingestion/
|   |-- powerbi/
|   |-- test_data/
|   |-- tests/
|   |-- config.py
|   |-- main.py
|   |-- requirements.txt
|
|-- .gitignore
|-- README.md
