
import pandas as pd


def analyze_data_quality(df: pd.DataFrame) -> dict:
    """
    Analyze common data quality issues in any DataFrame.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if df.empty and len(df.columns) == 0:
        raise ValueError("Dataset has no rows or columns.")

    issues = []

    # 1. Missing values
    missing = df.isna().sum()

    for column, count in missing.items():
        if count > 0:
            percentage = round(
                (count / len(df)) * 100, 2
            )

            issues.append({
                "type": "missing_values",
                "column": str(column),
                "count": int(count),
                "percentage": percentage,
                "severity": (
                    "HIGH" if percentage >= 30 else "MEDIUM"
                ),
                "description": (
                    f"{count} missing values found in {column}"
                ),
            })

    # 2. Duplicate records
    duplicate_count = int(df.duplicated().sum())

    if duplicate_count > 0:
        issues.append({
            "type": "duplicate_rows",
            "column": None,
            "count": duplicate_count,
            "severity": "MEDIUM",
            "description": (
                f"{duplicate_count} duplicate rows detected"
            ),
        })

    # 3. Constant columns
    for column in df.columns:
        if df[column].nunique(dropna=False) <= 1:
            issues.append({
                "type": "constant_column",
                "column": str(column),
                "count": 1,
                "severity": "LOW",
                "description": (
                    f"Column {column} contains only one distinct value"
                ),
            })

    # 4. Negative values in numeric columns
    numeric_columns = df.select_dtypes(
        include="number"
    ).columns

    for column in numeric_columns:
        negative_count = int((df[column] < 0).sum())

        if negative_count > 0:
            issues.append({
                "type": "negative_values",
                "column": str(column),
                "count": negative_count,
                "severity": "MEDIUM",
                "description": (
                    f"{negative_count} negative values found in {column}"
                ),
            })

    # 5. Overall quality summary
    high_count = sum(
        issue["severity"] == "HIGH" for issue in issues
    )

    medium_count = sum(
        issue["severity"] == "MEDIUM" for issue in issues
    )

    low_count = sum(
        issue["severity"] == "LOW" for issue in issues
    )

    return {
        "total_rows": len(df),
        "total_columns": len(df.columns),
        "total_issues": len(issues),
        "high_severity": high_count,
        "medium_severity": medium_count,
        "low_severity": low_count,
        "quality_status": (
            "ISSUES FOUND" if issues else "NO ISSUES DETECTED"
        ),
        "issues": issues,
    }


def print_quality_report(report: dict):
    """Display a readable data quality report."""

    print("\n========== DATA QUALITY REPORT ==========")

    print("Rows:", report["total_rows"])
    print("Columns:", report["total_columns"])
    print("Total Issues:", report["total_issues"])

    print("High Severity:", report["high_severity"])
    print("Medium Severity:", report["medium_severity"])
    print("Low Severity:", report["low_severity"])

    print("\nQuality Status:", report["quality_status"])

    for issue in report["issues"]:
        print("\nIssue:", issue["type"])
        print("Column:", issue["column"])
        print("Severity:", issue["severity"])
        print("Description:", issue["description"])

    print("\n=========================================")
