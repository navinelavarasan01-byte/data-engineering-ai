
import pandas as pd


def analyze_statistics(df: pd.DataFrame) -> dict:
    """
    Generate reusable statistical summaries for any DataFrame.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if df.empty:
        raise ValueError("Cannot analyze an empty dataset.")

    numeric_df = df.select_dtypes(include="number")

    categorical_df = df.select_dtypes(
        include=["object", "category", "bool"]
    )

    numerical_summary = {}

    for column in numeric_df.columns:
        series = numeric_df[column].dropna()

        if series.empty:
            continue

        numerical_summary[str(column)] = {
            "count": int(series.count()),
            "mean": round(float(series.mean()), 2),
            "median": round(float(series.median()), 2),
            "std_dev": round(float(series.std()), 2),
            "minimum": float(series.min()),
            "maximum": float(series.max()),
            "q1": float(series.quantile(0.25)),
            "q3": float(series.quantile(0.75)),
        }

    categorical_summary = {}

    for column in categorical_df.columns:
        categorical_summary[str(column)] = (
            df[column]
            .value_counts(dropna=False)
            .head(10)
            .to_dict()
        )

    correlation = {}

    if len(numeric_df.columns) >= 2:
        correlation = (
            numeric_df.corr()
            .round(3)
            .to_dict()
        )

    return {
        "total_rows": len(df),
        "numeric_columns": len(numeric_df.columns),
        "categorical_columns": len(categorical_df.columns),
        "numerical_summary": numerical_summary,
        "categorical_summary": categorical_summary,
        "correlation": correlation,
    }


def print_statistics(report: dict):
    """Display statistical analysis."""

    print("\n========== STATISTICAL ANALYSIS ==========")

    print("Total Rows:", report["total_rows"])

    print("\n--- Numerical Analysis ---")

    for column, stats in report["numerical_summary"].items():
        print(f"\nColumn: {column}")

        for metric, value in stats.items():
            print(f"{metric}: {value}")

    print("\n--- Categorical Analysis ---")

    for column, frequencies in report["categorical_summary"].items():
        print(f"\nColumn: {column}")

        for value, count in frequencies.items():
            print(f"{value}: {count}")

    print("\n--- Correlation Analysis ---")

    if report["correlation"]:
        print(pd.DataFrame(report["correlation"]))
    else:
        print("Not enough numerical columns for correlation.")

    print("\n==========================================")
