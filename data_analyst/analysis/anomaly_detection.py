
import pandas as pd
from sklearn.ensemble import IsolationForest


def detect_anomalies(
    df: pd.DataFrame,
    contamination: float = 0.05,
) -> dict:
    """
    Detect unusual numerical records using Isolation Forest.

    Returns a copy of the input DataFrame with anomaly labels.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if not 0 < contamination <= 0.5:
        raise ValueError("Contamination must be between 0 and 0.5.")

    numeric_df = df.select_dtypes(include="number")

    if numeric_df.empty:
        raise ValueError("No numerical columns available.")

    # Exclude columns with no variation
    numeric_df = numeric_df.loc[
        :, numeric_df.nunique(dropna=True) > 1
    ]

    if numeric_df.empty:
        raise ValueError("No varying numerical columns available.")

    # Handle missing values for model input
    numeric_df = numeric_df.replace(
        [float("inf"), float("-inf")],
        float("nan"),
    )

    valid_rows = numeric_df.notna().all(axis=1)

    model_data = numeric_df.loc[valid_rows]

    if len(model_data) < 5:
        raise ValueError(
            "At least 5 complete records are required."
        )

    model = IsolationForest(
        contamination=contamination,
        random_state=42,
    )

    predictions = model.fit_predict(model_data)

    result = df.copy()

    result["anomaly_status"] = "NOT_ANALYZED"

    result.loc[valid_rows, "anomaly_status"] = [
        "ANOMALY" if prediction == -1 else "NORMAL"
        for prediction in predictions
    ]

    anomaly_count = int((predictions == -1).sum())

    return {
        "total_records": len(df),
        "analyzed_records": len(model_data),
        "skipped_records": int((~valid_rows).sum()),
        "anomaly_count": anomaly_count,
        "normal_count": int((predictions == 1).sum()),
        "contamination": contamination,
        "results": result,
    }


def print_anomaly_report(report: dict):
    print("\n========== ANOMALY REPORT ==========")

    print("Total Records:", report["total_records"])
    print("Analyzed Records:", report["analyzed_records"])
    print("Skipped Records:", report["skipped_records"])
    print("Detected Anomalies:", report["anomaly_count"])
    print("Normal Records:", report["normal_count"])
    print("Contamination:", report["contamination"])

    print("\n---------- RESULTS ----------")

    print(report["results"].to_string(index=False))

    print("\n====================================")
