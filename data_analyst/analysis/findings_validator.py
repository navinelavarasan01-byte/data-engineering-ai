
import pandas as pd


def build_verified_findings(
    df,
    profile,
    quality,
    statistics,
    anomalies
):
    """
    Build factual findings using Python.
    The LLM should explain these findings, not recalculate them.
    """

    anomaly_results = anomalies["results"]

    anomaly_rows = anomaly_results.loc[
        anomaly_results["anomaly_status"] == "ANOMALY"
    ]

    normal_rows = anomaly_results.loc[
        anomaly_results["anomaly_status"] == "NORMAL"
    ]

    detection_status = anomalies.get(
        "detection_status",
        "COMPLETED"
    )

    # Separate numerical and categorical summaries
    numeric_columns = df.select_dtypes(
        include="number"
    ).columns

    categorical_columns = df.select_dtypes(
        include=["object", "category", "bool"]
    ).columns

    numerical_summary = {
        str(column): statistics["numerical_summary"].get(
            str(column), {}
        )
        for column in numeric_columns
    }

    categorical_summary = {
        str(column): df[column].value_counts(
            dropna=False
        ).head(10).to_dict()
        for column in categorical_columns
    }

    # Calculate correlation safely
    def calculate_correlation(data):
        numeric_data = data.select_dtypes(
            include="number"
        )

        numeric_data = numeric_data.loc[
            :, numeric_data.nunique(dropna=True) > 1
        ]

        if numeric_data.shape[1] < 2:
            return {}

        correlation = numeric_data.corr().round(3)

        return correlation.where(
            pd.notna(correlation), None
        ).to_dict()

    # Convert anomaly records to JSON-safe values
    anomaly_records = (
        anomaly_rows.astype(object)
        .where(pd.notna(anomaly_rows), None)
        .to_dict(orient="records")
    )

    findings = {
        "dataset": {
            "rows": int(len(df)),
            "columns": int(len(df.columns)),
            "column_names": [
                str(column) for column in df.columns
            ],
        },

        "data_quality": {
            "missing_values": int(
                df.isna().sum().sum()
            ),
            "duplicate_rows": int(
                df.duplicated().sum()
            ),
            "total_issues": int(
                quality["total_issues"]
            ),
            "quality_status": quality["quality_status"],
        },

        "statistics": {
            "numeric_columns": int(len(numeric_columns)),
            "categorical_columns": int(len(categorical_columns)),
            "numerical_summary": numerical_summary,
            "categorical_summary": categorical_summary,
            "correlation": calculate_correlation(df),
        },

        "correlation_without_anomalies": (
            calculate_correlation(
                df.loc[normal_rows.index]
            )
        ) if detection_status == "COMPLETED" else {},

        "anomaly_detection": {
            "status": detection_status,
            "skip_reason": anomalies.get("skip_reason"),
            "total_records": int(
                anomalies["total_records"]
            ),
            "analyzed_records": int(
                anomalies["analyzed_records"]
            ),
            "skipped_records": int(
                anomalies["skipped_records"]
            ),
            "anomaly_count": int(
                anomalies["anomaly_count"]
            ),
            "normal_count": int(
                anomalies["normal_count"]
            ),
            "anomalies": anomaly_records,
        },
    }

    return findings
