
import json
import shutil
from pathlib import Path

import pandas as pd


def _safe_value(value):
    """Convert values into CSV-friendly representations."""

    if isinstance(value, (dict, list, tuple, set)):
        return json.dumps(
            value,
            default=str,
            ensure_ascii=False
        )

    if hasattr(value, "item"):
        try:
            value = value.item()
        except (ValueError, TypeError):
            pass

    if pd.isna(value):
        return None

    return value


def _save_csv(dataframe, file_path):
    """Save a DataFrame in a Power BI-friendly CSV format."""

    dataframe.to_csv(
        file_path,
        index=False,
        encoding="utf-8-sig"
    )


def _publish_latest(powerbi_dir, output_dir):
    """Copy the latest Power BI exports to a permanent folder."""

    latest_dir = Path(output_dir).parent / "latest" / "powerbi"

    latest_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    csv_files = [
        "dataset.csv",
        "data_quality.csv",
        "statistics.csv",
        "categorical_summary.csv",
        "correlation.csv",
        "anomalies.csv",
        "intelligence.csv",
        "severity_summary.csv"
    ]

    for filename in csv_files:
        source = powerbi_dir / filename
        destination = latest_dir / filename

        if not source.is_file():
            raise FileNotFoundError(
                f"Power BI export missing: {source}"
            )

        shutil.copy2(
            source,
            destination
        )

    return latest_dir


def export_powerbi_data(
    df,
    findings,
    intelligence,
    anomaly_results,
    output_dir
):
    """
    Export verified analysis results into separate CSV tables
    for Power BI.

    Also publishes the latest CSV files into outputs/latest/powerbi.

    This function does not perform new analysis.
    It only formats and exports existing results.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input dataset must be a pandas DataFrame.")

    if not isinstance(findings, dict):
        raise TypeError("Verified findings must be a dictionary.")

    if not isinstance(intelligence, dict):
        raise TypeError("Intelligence must be a dictionary.")

    if not isinstance(anomaly_results, pd.DataFrame):
        raise TypeError("Anomaly results must be a pandas DataFrame.")

    powerbi_dir = Path(output_dir) / "powerbi"

    powerbi_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # 1. Original dataset
    _save_csv(
        df,
        powerbi_dir / "dataset.csv"
    )

    # 2. Data quality metrics
    dataset = findings.get("dataset", {})
    quality = findings.get("data_quality", {})

    quality_metrics = {
        "rows": dataset.get("rows", len(df)),
        "columns": dataset.get("columns", len(df.columns)),
        "missing_values": quality.get("missing_values", 0),
        "duplicate_rows": quality.get("duplicate_rows", 0),
        "total_issues": quality.get("total_issues", 0),
        "quality_status": quality.get("quality_status", "UNKNOWN"),
    }

    quality_df = pd.DataFrame([
        {
            "metric": key,
            "value": _safe_value(value)
        }
        for key, value in quality_metrics.items()
    ])

    _save_csv(
        quality_df,
        powerbi_dir / "data_quality.csv"
    )

    # 3. Numerical statistics
    statistics = findings.get("statistics", {})
    numerical_summary = statistics.get(
        "numerical_summary",
        {}
    )

    statistics_df = pd.DataFrame.from_dict(
        numerical_summary,
        orient="index"
    )

    statistics_df.index.name = "column"
    statistics_df = statistics_df.reset_index()

    _save_csv(
        statistics_df,
        powerbi_dir / "statistics.csv"
    )

    # 4. Categorical summary
    categorical_summary = statistics.get(
        "categorical_summary",
        {}
    )

    categorical_records = []

    for column, frequencies in categorical_summary.items():

        if not isinstance(frequencies, dict):
            continue

        for category, count in frequencies.items():

            categorical_records.append({
                "column": str(column),
                "category": _safe_value(category),
                "count": _safe_value(count)
            })

    categorical_df = pd.DataFrame(
        categorical_records,
        columns=["column", "category", "count"]
    )

    _save_csv(
        categorical_df,
        powerbi_dir / "categorical_summary.csv"
    )

    # 5. Correlation table
    correlations = statistics.get("correlation", {})

    correlation_records = []

    for column, related_columns in correlations.items():

        if not isinstance(related_columns, dict):
            continue

        for related_column, value in related_columns.items():

            # Keep one copy of each correlation pair.
            if str(column) >= str(related_column):
                continue

            correlation_records.append({
                "column": str(column),
                "related_column": str(related_column),
                "correlation": _safe_value(value)
            })

    correlation_df = pd.DataFrame(
        correlation_records,
        columns=[
            "column",
            "related_column",
            "correlation"
        ]
    )

    _save_csv(
        correlation_df,
        powerbi_dir / "correlation.csv"
    )

    # 6. Anomaly records
    # Keep all records so Power BI can filter by anomaly_status.
    _save_csv(
        anomaly_results,
        powerbi_dir / "anomalies.csv"
    )

    # 7. Analytical intelligence
    insights = intelligence.get("insights", [])

    intelligence_df = pd.DataFrame(
        insights,
        columns=[
            "title",
            "category",
            "severity",
            "description",
            "recommendation"
        ]
    )

    _save_csv(
        intelligence_df,
        powerbi_dir / "intelligence.csv"
    )

    # 8. Severity summary
    severity_summary = intelligence.get(
        "severity_summary",
        {}
    )

    severity_df = pd.DataFrame([
        {
            "severity": severity,
            "count": count
        }
        for severity, count in severity_summary.items()
    ], columns=["severity", "count"])

    _save_csv(
        severity_df,
        powerbi_dir / "severity_summary.csv"
    )

    # 9. Publish the latest Power BI exports
    _publish_latest(
        powerbi_dir,
        output_dir
    )

    return powerbi_dir
