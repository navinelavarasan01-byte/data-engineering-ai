# Enterprise Retail Data Engineering & Analytics Platform

## Project Overview

An end-to-end retail data engineering platform that integrates multiple data sources, automates ETL pipelines, processes data using a Delta Lake medallion architecture, and delivers business analytics through Power BI.

## Architecture

1. Data Ingestion – CSV, Excel, JSON, MySQL and REST APIs.
2. ETL Orchestration – Apache Airflow.
3. Lakehouse – PySpark and Delta Lake (Bronze, Silver and Gold).
4. Data Quality – Validation, deduplication and anomaly detection.
5. Data Warehouse – MySQL, Star Schema and SCD Type 1/2.
6. REST API – FastAPI and Swagger.
7. Analytics – Power BI dashboards.
8. AI – ETL monitoring and natural-language data analysis.
9. Testing and CI/CD – Pytest and GitHub Actions.

## Technology Stack

- Python, SQL, Pandas and NumPy
- Apache Spark and Delta Lake
- Apache Airflow
- MySQL
- FastAPI and REST APIs
- Power BI
- Scikit-learn
- Git, GitHub and GitHub Actions
- Pytest

## Project Structure

- ingestion/ – Data ingestion modules
- airflow/ – Pipeline orchestration
- lakehouse/ – Bronze, Silver and Gold processing
- data_quality/ – Data validation
- warehouse/ – Data warehouse schemas and loading
- api/ – REST API application
- powerbi/ – Analytics and dashboards
- ai/ – AI-powered agents
- tests/ – Automated tests
- datasets/ – Project datasets

## Execution Environment

Designed to run locally on Linux/WSL without requiring a cloud platform.

## Project Status

Development in progress.
