
import logging
import pandas as pd


logger = logging.getLogger(__name__)


class EvidenceContextBuilder:
    """
    Prepare structured, dataset-aware evidence for AI interpretation.

    Python-generated findings remain authoritative.
    This component organizes existing evidence only.
    """

    def build(self, findings, intelligence, df):

        if not isinstance(findings, dict):
            raise TypeError("Findings must be a dictionary.")

        if not isinstance(intelligence, dict):
            raise TypeError("Intelligence must be a dictionary.")

        if not isinstance(df, pd.DataFrame):
            raise TypeError("Input must be a pandas DataFrame.")

        dataset = findings.get("dataset", {})
        quality = findings.get("data_quality", {})
        statistics = findings.get("statistics", {})
        anomaly = findings.get("anomaly_detection", {})

        numeric_columns = [
            str(column)
            for column in df.select_dtypes(include="number").columns
        ]

        categorical_columns = [
            str(column)
            for column in df.select_dtypes(
                include=["object", "category", "bool"]
            ).columns
        ]

        date_columns = [
            str(column)
            for column in df.columns
            if (
                pd.api.types.is_datetime64_any_dtype(df[column])
                or any(
                    keyword in str(column).lower()
                    for keyword in ("date", "time", "timestamp")
                )
            )
        ]

        context = {
            "dataset_context": {
                "rows": int(len(df)),
                "columns": int(len(df.columns)),
                "column_names": [str(c) for c in df.columns],
                "numeric_columns": numeric_columns,
                "categorical_columns": categorical_columns,
                "date_columns": date_columns,
                "numeric_column_count": len(numeric_columns),
                "categorical_column_count": len(categorical_columns)
            },

            "data_quality_evidence": {
                "missing_values": quality.get("missing_values", 0),
                "duplicate_rows": quality.get("duplicate_rows", 0),
                "total_issues": quality.get("total_issues", 0),
                "quality_status": quality.get("quality_status")
            },

            "statistical_evidence": {
                "numerical_summary": statistics.get(
                    "numerical_summary", {}
                ),
                "correlation": statistics.get("correlation", {}),
                "correlation_without_anomalies": findings.get(
                    "correlation_without_anomalies"
                )
            },

            "anomaly_evidence": {
                "status": anomaly.get("status"),
                "anomaly_count": anomaly.get("anomaly_count", 0),
                "normal_count": anomaly.get("normal_count", 0),
                "anomalies": anomaly.get("anomalies", [])
            },

            "python_intelligence": {
                "total_insights": intelligence.get("total_insights", 0),
                "severity_summary": intelligence.get(
                    "severity_summary", {}
                ),
                "insights": intelligence.get("insights", [])
            },

            "interpretation_rules": [
                "Use only the supplied Python-generated evidence.",
                "Never invent dataset properties or business context.",
                "Do not describe statistical anomalies as confirmed errors.",
                "Do not assume causes for observed patterns.",
                "Correlation does not establish causation.",
                "Do not recommend categorical analysis when no "
                "categorical columns exist.",
                "Do not recommend date-based analysis when no "
                "date columns exist.",
                "Clearly distinguish verified facts from possibilities.",
                "Do not repeat numerical findings unnecessarily.",
                "If evidence is insufficient, explicitly say so."
            ]
        }

        logger.info(
            "Evidence context prepared | Rows: %d | Columns: %d | Insights: %d",
            len(df),
            len(df.columns),
            context["python_intelligence"]["total_insights"]
        )

        return context
