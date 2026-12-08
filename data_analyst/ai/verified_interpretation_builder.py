
import logging
import pandas as pd


logger = logging.getLogger(__name__)


class VerifiedInterpretationBuilder:
    """
    Build deterministic analytical interpretations from
    Python-generated evidence.

    Python remains authoritative for all factual claims.
    No AI-generated conclusions are created here.
    """

    def build(self, evidence_context):

        if not isinstance(evidence_context, dict):
            raise TypeError("Evidence context must be a dictionary.")

        dataset = evidence_context.get("dataset_context", {})
        quality = evidence_context.get("data_quality_evidence", {})
        statistics = evidence_context.get("statistical_evidence", {})
        anomaly = evidence_context.get("anomaly_evidence", {})
        intelligence = evidence_context.get("python_intelligence", {})

        numerical_summary = statistics.get("numerical_summary", {})

        interpretations = {
            "dataset_overview": [],
            "data_quality": [],
            "statistical_interpretations": [],
            "relationship_interpretations": [],
            "anomaly_interpretations": [],
            "analysis_limitations": [],
            "recommended_investigations": []
        }

        # Step 1: Dataset overview

        interpretations["dataset_overview"].append(
            f"The dataset contains {dataset.get('rows', 0)} rows "
            f"and {dataset.get('columns', 0)} columns."
        )

        numeric_columns = dataset.get("numeric_columns", [])
        categorical_columns = dataset.get("categorical_columns", [])
        date_columns = dataset.get("date_columns", [])

        if numeric_columns:

            interpretations["dataset_overview"].append(
                "Numerical columns available: "
                + ", ".join(numeric_columns)
                + "."
            )

        if categorical_columns:

            interpretations["dataset_overview"].append(
                "Categorical columns available: "
                + ", ".join(categorical_columns)
                + "."
            )

        else:

            interpretations["analysis_limitations"].append(
                "No categorical columns are available for "
                "categorical group comparisons."
            )

        if date_columns:

            interpretations["dataset_overview"].append(
                "Date or time columns available: "
                + ", ".join(date_columns)
                + "."
            )

        else:

            interpretations["analysis_limitations"].append(
                "No date or time columns are available for "
                "time-based analysis."
            )

        # Step 2: Data quality interpretations

        missing_values = quality.get("missing_values", 0)
        duplicate_rows = quality.get("duplicate_rows", 0)

        if missing_values:

            interpretations["data_quality"].append(
                f"The dataset contains {missing_values} missing values."
            )

        else:

            interpretations["data_quality"].append(
                "No missing values were detected."
            )

        if duplicate_rows:

            interpretations["data_quality"].append(
                f"{duplicate_rows} duplicate rows were detected. "
                "Their validity depends on the dataset's business rules."
            )

        else:

            interpretations["data_quality"].append(
                "No duplicate rows were detected."
            )

        # Step 3: Statistical interpretations

        for column, summary in numerical_summary.items():

            mean = summary.get("mean")
            median = summary.get("median")
            std_dev = summary.get("std_dev")
            minimum = summary.get("minimum")
            maximum = summary.get("maximum")

            if mean is not None and median is not None:

                if mean > median:

                    message = (
                        f"For '{column}', the mean is greater than "
                        "the median. This indicates that higher values "
                        "influence the average relative to the middle value."
                    )

                elif mean < median:

                    message = (
                        f"For '{column}', the mean is lower than "
                        "the median. This indicates that lower values "
                        "influence the average relative to the middle value."
                    )

                else:

                    message = (
                        f"For '{column}', the mean and median are equal."
                    )

                interpretations[
                    "statistical_interpretations"
                ].append(message)

            if (
                mean is not None
                and std_dev is not None
                and abs(mean) > 0
            ):

                ratio = std_dev / abs(mean)

                interpretations[
                    "statistical_interpretations"
                ].append(
                    f"For '{column}', standard deviation is "
                    f"{ratio:.2f} times the absolute mean, "
                    "indicating the measured spread relative "
                    "to the mean."
                )

            if minimum is not None and maximum is not None:

                interpretations[
                    "statistical_interpretations"
                ].append(
                    f"The observed range for '{column}' extends "
                    f"from {minimum} to {maximum}."
                )

        # Step 4: Correlation interpretations

        correlation = statistics.get("correlation", {})

        correlation_without_anomalies = statistics.get(
            "correlation_without_anomalies"
        )

        for first_column in numeric_columns:

            for second_column in numeric_columns:

                if first_column >= second_column:
                    continue

                value = (
                    correlation.get(first_column, {})
                    .get(second_column)
                )

                if value is None:
                    continue

                if abs(value) >= 0.7:
                    strength = "strong"

                elif abs(value) >= 0.4:
                    strength = "moderate"

                else:
                    strength = "weak"

                if value > 0:
                    direction = "positive"

                elif value < 0:
                    direction = "negative"

                else:
                    direction = "no linear"

                interpretations[
                    "relationship_interpretations"
                ].append(
                    f"The relationship between '{first_column}' "
                    f"and '{second_column}' has a {strength} "
                    f"{direction} correlation ({value}). "
                    "Correlation does not establish causation."
                )

                # Compare correlation after anomaly exclusion

                adjusted_value = None

                if isinstance(correlation_without_anomalies, dict):

                    adjusted_value = (
                        correlation_without_anomalies
                        .get(first_column, {})
                        .get(second_column)
                    )

                if adjusted_value is not None:

                    interpretations[
                        "relationship_interpretations"
                    ].append(
                        f"After excluding detected anomalous records, "
                        f"the correlation between '{first_column}' "
                        f"and '{second_column}' is {adjusted_value}. "
                        "This calculation does not exclude duplicate "
                        "records unless separately stated."
                    )

        # Step 5: Anomaly interpretations

        anomaly_status = anomaly.get("status")
        anomaly_count = anomaly.get("anomaly_count", 0)

        if anomaly_status == "COMPLETED":

            record_label = (
                "record" if anomaly_count == 1 else "records"
            )

            interpretations[
                "anomaly_interpretations"
            ].append(
                f"The anomaly detection process identified "
                f"{anomaly_count} unusual {record_label}."
            )

            if anomaly_count:

                interpretations[
                    "recommended_investigations"
                ].append(
                    "Review flagged records against the original "
                    "dataset and relevant business rules."
                )

        else:

            interpretations[
                "analysis_limitations"
            ].append(
                "Anomaly detection was not completed. "
                "No anomaly conclusion should be drawn."
            )

        # Step 6: Evidence-based investigations

        if duplicate_rows:

            interpretations[
                "recommended_investigations"
            ].append(
                "Review duplicate records and determine whether "
                "they represent legitimate repeated observations."
            )

        for insight in intelligence.get("insights", []):

            category = insight.get("category")

            if category == "OUTLIER":

                recommendation = insight.get("recommendation")

                if recommendation:

                    interpretations[
                        "recommended_investigations"
                    ].append(recommendation)

        # Step 7: Remove duplicate recommendations

        interpretations["recommended_investigations"] = list(
            dict.fromkeys(
                interpretations["recommended_investigations"]
            )
        )

        logger.info(
            "Verified interpretations built | Sections: %d",
            len(interpretations)
        )

        return interpretations
