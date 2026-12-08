
import pandas as pd


def profile_dataset(df: pd.DataFrame) -> dict:
    """
    Automatically profile a dataset.

    Works with DataFrames from CSV, Excel, MySQL,
    and other supported data sources.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if df.empty and len(df.columns) == 0:
        raise ValueError("Dataset has no rows or columns.")

    row_count, column_count = df.shape

    # Column information
    column_details = {}

    for column in df.columns:
        series = df[column]

        column_details[str(column)] = {
            "data_type": str(series.dtype),
            "missing_values": int(series.isna().sum()),
            "missing_percentage": round(
                float(series.isna().mean() * 100), 2
            ),
            "unique_values": int(series.nunique()),
        }

    # Numerical statistics
    numeric_columns = df.select_dtypes(
        include="number"
    ).columns

    numerical_summary = {}

    if len(numeric_columns) > 0:
        numerical_summary = (
            df[numeric_columns]
            .describe()
            .round(2)
            .to_dict()
        )

    # Duplicate records
    duplicate_count = int(df.duplicated().sum())

    # Potential identifier columns
    identifier_columns = [
        str(column)
        for column in df.columns
        if (
            str(column).lower() == "id"
            or str(column).lower().endswith("_id")
        )
    ]

    # Overall dataset summary
    profile = {
        "total_rows": row_count,
        "total_columns": column_count,
        "duplicate_rows": duplicate_count,
        "column_details": column_details,
        "numerical_summary": numerical_summary,
        "potential_identifier_columns": identifier_columns,
    }

    return profile


def print_profile(profile: dict):
    """
    Display the dataset profile in readable format.
    """

    print("\n========== DATASET PROFILE ==========")

    print("Total Rows:", profile["total_rows"])
    print("Total Columns:", profile["total_columns"])
    print("Duplicate Rows:", profile["duplicate_rows"])

    print("\n---------- COLUMN DETAILS ----------")

    for column, details in profile["column_details"].items():

        print(f"\nColumn: {column}")
        print("Data Type:", details["data_type"])
        print("Missing Values:", details["missing_values"])
        print("Missing Percentage:", details["missing_percentage"], "%")
        print("Unique Values:", details["unique_values"])

    print("\n---------- NUMERICAL SUMMARY ----------")

    for column, statistics in profile["numerical_summary"].items():

        print(f"\nColumn: {column}")

        for statistic, value in statistics.items():
            print(f"{statistic}: {value}")

    print("\nPotential Identifier Columns:",
          profile["potential_identifier_columns"])

    print("\n=====================================")
