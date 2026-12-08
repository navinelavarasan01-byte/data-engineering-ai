
import logging

import numpy as np
import pandas as pd


logger = logging.getLogger(__name__)


def add_insight(
    insights,
    title,
    category,
    severity,
    description,
    recommendation
):
    """Add a consistently structured intelligence finding."""

    insights.append({
        "title": title,
        "category": category,
        "severity": severity,
        "description": description,
        "recommendation": recommendation,
    })


def is_date_column(column, series):
    """Identify datetime columns and date-like text columns."""

    if pd.api.types.is_datetime64_any_dtype(series):
        return True

    column_name = str(column).lower()

    if any(
        keyword in column_name
        for keyword in ("date", "time", "timestamp")
    ):
        return True

    if not (
        pd.api.types.is_object_dtype(series)
        or isinstance(series.dtype, pd.CategoricalDtype)
    ):
        return False

    parsed = pd.to_datetime(series, errors="coerce")

    valid_count = int(parsed.notna().sum())
    required_count = max(5, int(len(series) * 0.8))

    return valid_count >= required_count


def analyze_distribution(df, insights):
    """Identify unusual numerical distributions and variability."""

    numeric_df = df.select_dtypes(include="number")

    for column in numeric_df.columns:
        series = (
            numeric_df[column]
            .replace([np.inf, -np.inf], np.nan)
            .dropna()
        )

        if len(series) < 5 or series.nunique() < 2:
            continue

        skewness = float(series.skew())
        mean_value = float(series.mean())
        std_value = float(series.std())

        # Skewness analysis
        if abs(skewness) >= 1:
            direction = (
                "right-skewed" if skewness > 0
                else "left-skewed"
            )

            add_insight(
                insights,
                f"Skewed distribution detected: {column}",
                "DISTRIBUTION",
                "MEDIUM",
                (
                    f"Column '{column}' has a {direction} "
                    f"distribution with skewness {skewness:.2f}."
                ),
                (
                    "Review the distribution and investigate "
                    "extreme values."
                ),
            )

        # Variability analysis
        if abs(mean_value) > 1e-10:
            coefficient_variation = abs(
                std_value / mean_value
            )

            if coefficient_variation >= 1:
                add_insight(
                    insights,
                    f"High variability detected: {column}",
                    "DISTRIBUTION",
                    "MEDIUM",
                    (
                        f"The standard deviation is "
                        f"{coefficient_variation:.2f} times "
                        f"the absolute mean for '{column}'."
                    ),
                    (
                        "Investigate the spread of values and "
                        "compare relevant groups."
                    ),
                )


def detect_trends(df, insights):
    """Identify possible trends in date-based numerical data."""

    numeric_columns = list(
        df.select_dtypes(include="number").columns
    )

    if not numeric_columns:
        return

    date_columns = [
        column
        for column in df.columns
        if is_date_column(column, df[column])
    ]

    for date_column in date_columns:
        dates = pd.to_datetime(
            df[date_column],
            errors="coerce"
        )

        for metric in numeric_columns:
            working = pd.DataFrame({
                "date": dates,
                "value": pd.to_numeric(
                    df[metric],
                    errors="coerce"
                ),
            })

            working = working.replace(
                [np.inf, -np.inf],
                np.nan
            ).dropna()

            if len(working) < 5:
                continue

            grouped = (
                working.groupby("date")["value"]
                .mean()
                .sort_index()
            )

            if len(grouped) < 5:
                continue

            window = max(1, len(grouped) // 5)

            first_average = float(
                grouped.iloc[:window].mean()
            )

            last_average = float(
                grouped.iloc[-window:].mean()
            )

            if abs(first_average) < 1e-10:
                continue

            percentage_change = (
                (last_average - first_average)
                / abs(first_average)
            ) * 100

            trend_correlation = np.corrcoef(
                np.arange(len(grouped)),
                grouped.to_numpy()
            )[0, 1]

            if not np.isfinite(trend_correlation):
                continue

            if (
                abs(percentage_change) >= 10
                and abs(trend_correlation) >= 0.6
            ):
                direction = (
                    "upward" if percentage_change > 0
                    else "downward"
                )

                add_insight(
                    insights,
                    f"Possible {direction} trend: {metric}",
                    "TREND",
                    "MEDIUM",
                    (
                        f"'{metric}' shows a possible {direction} "
                        f"pattern over '{date_column}'. The average "
                        f"changed by {percentage_change:.2f}%."
                    ),
                    (
                        "Validate this pattern across additional "
                        "time periods before making decisions."
                    ),
                )


def analyze_segments(df, insights):
    """Compare numerical metrics across categorical groups."""

    numeric_columns = list(
        df.select_dtypes(include="number").columns
    )

    if not numeric_columns:
        return

    categorical_columns = df.select_dtypes(
        include=["object", "category", "bool"]
    ).columns

    # Exclude date-like columns from segment analysis.
    categorical_columns = [
        column
        for column in categorical_columns
        if not is_date_column(column, df[column])
    ]

    for category in categorical_columns:
        unique_count = df[category].nunique(dropna=True)

        if unique_count < 2 or unique_count > 20:
            continue

        for metric in numeric_columns:
            working = df[[category, metric]].copy()

            working[metric] = pd.to_numeric(
                working[metric],
                errors="coerce"
            )

            working = working.replace(
                [np.inf, -np.inf],
                np.nan
            ).dropna()

            if working.empty:
                continue

            grouped = (
                working.groupby(
                    category,
                    observed=True
                )[metric]
                .agg(["mean", "count"])
            )

            grouped = grouped[grouped["count"] >= 2]

            if len(grouped) < 2:
                continue

            highest_group = grouped["mean"].idxmax()
            lowest_group = grouped["mean"].idxmin()

            highest_value = float(
                grouped.loc[highest_group, "mean"]
            )

            lowest_value = float(
                grouped.loc[lowest_group, "mean"]
            )

            overall_mean = float(
                working[metric].mean()
            )

            if abs(overall_mean) < 1e-10:
                continue

            difference = (
                abs(highest_value - lowest_value)
                / abs(overall_mean)
            ) * 100

            if difference >= 20:
                add_insight(
                    insights,
                    (
                        f"Segment variation: "
                        f"{metric} by {category}"
                    ),
                    "SEGMENT",
                    "MEDIUM",
                    (
                        f"The average '{metric}' differs across "
                        f"'{category}' groups. Highest: "
                        f"'{highest_group}' ({highest_value:.2f}); "
                        f"lowest: '{lowest_group}' "
                        f"({lowest_value:.2f})."
                    ),
                    (
                        "Investigate differences between groups "
                        "and validate them using domain knowledge."
                    ),
                )


def generate_intelligence(findings, df):
    """
    Generate reusable analytical intelligence using verified
    findings and the original DataFrame.
    """

    if not isinstance(findings, dict):
        raise TypeError("Findings must be a dictionary.")

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    insights = []

    dataset = findings["dataset"]
    quality = findings["data_quality"]
    statistics = findings["statistics"]
    anomaly = findings["anomaly_detection"]

    # 1. Duplicate analysis
    duplicate_count = quality.get("duplicate_rows", 0)
    total_rows = dataset.get("rows", 0)

    if total_rows > 0 and duplicate_count > 0:
        duplicate_percentage = (
            duplicate_count / total_rows
        ) * 100

        severity = (
            "HIGH" if duplicate_percentage >= 20
            else "MEDIUM"
        )

        add_insight(
            insights,
            "Duplicate records detected",
            "DATA_QUALITY",
            severity,
            (
                f"{duplicate_count} duplicate rows detected "
                f"({duplicate_percentage:.2f}% of the dataset)."
            ),
            (
                "Review duplicate records and determine whether "
                "they should be retained or removed."
            ),
        )

    # 2. Missing-value analysis
    missing_values = quality.get("missing_values", 0)

    if isinstance(missing_values, dict):
        total_missing = sum(
            value
            for value in missing_values.values()
            if isinstance(value, (int, float))
        )
    else:
        total_missing = missing_values or 0

    if total_missing > 0:
        add_insight(
            insights,
            "Missing values detected",
            "DATA_QUALITY",
            "MEDIUM",
            (
                f"The dataset contains "
                f"{total_missing} missing values."
            ),
            (
                "Investigate missing data and select an "
                "appropriate handling strategy."
            ),
        )

    # 3. Correlation analysis
    correlations = statistics.get("correlation", {})

    for column, related_columns in correlations.items():
        if not isinstance(related_columns, dict):
            continue

        for related_column, value in related_columns.items():
            if column >= related_column or value is None:
                continue

            correlation_value = float(value)

            if abs(correlation_value) >= 0.90:
                add_insight(
                    insights,
                    (
                        f"Strong correlation: "
                        f"{column} and {related_column}"
                    ),
                    "CORRELATION",
                    "MEDIUM",
                    (
                        f"Correlation between '{column}' and "
                        f"'{related_column}' is "
                        f"{correlation_value:.3f}."
                    ),
                    (
                        "Investigate this relationship further. "
                        "Correlation does not establish causation."
                    ),
                )

    # 4. Extreme maximum analysis
    numerical_summary = statistics.get(
        "numerical_summary",
        {}
    )

    for column, values in numerical_summary.items():
        if not isinstance(values, dict):
            continue

        maximum = values.get("maximum")
        q3 = values.get("q3")

        if maximum is None or q3 is None:
            continue

        if q3 > 0 and maximum >= q3 * 10:
            ratio = maximum / q3

            add_insight(
                insights,
                f"Extreme maximum detected: {column}",
                "OUTLIER",
                "HIGH",
                (
                    f"The maximum value in '{column}' is "
                    f"{ratio:.2f} times its third quartile."
                ),
                (
                    "Inspect the extreme value and determine "
                    "whether it represents a valid observation."
                ),
            )

    # 5. Anomaly analysis
    anomaly_status = anomaly.get("status")
    anomaly_count = anomaly.get("anomaly_count", 0)

    if anomaly_status == "COMPLETED" and anomaly_count > 0:
        add_insight(
            insights,
            "Anomalies detected",
            "ANOMALY",
            "HIGH",
            (
                f"Anomaly detection identified "
                f"{anomaly_count} unusual records."
            ),
            (
                "Review flagged records and validate them "
                "against the original dataset."
            ),
        )

    elif anomaly_status == "SKIPPED":
        add_insight(
            insights,
            "Anomaly detection was skipped",
            "ANOMALY",
            "INFO",
            (
                "Anomaly detection did not complete. "
                "Its results are unavailable."
            ),
            (
                "Review the skip reason and provide suitable "
                "data if anomaly detection is required."
            ),
        )

    # 6. Distribution analysis
    analyze_distribution(df, insights)

    # 7. Trend detection
    detect_trends(df, insights)

    # 8. Segment analysis
    analyze_segments(df, insights)

    # 9. Severity prioritization
    severity_order = {
        "HIGH": 0,
        "MEDIUM": 1,
        "LOW": 2,
        "INFO": 3,
    }

    insights.sort(
        key=lambda item: severity_order.get(
            item["severity"],
            4
        )
    )

    severity_summary = {
        severity: sum(
            1
            for item in insights
            if item["severity"] == severity
        )
        for severity in severity_order
    }

    return {
        "total_insights": len(insights),
        "severity_summary": severity_summary,
        "insights": insights,
    }
