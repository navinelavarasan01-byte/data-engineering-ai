
from datetime import datetime

import pandas as pd

from config.database import get_db_connection
from config.logger import get_logger
from config.settings import RAW_DATA_DIR

logger = get_logger("EMPLOYEE_DIMENSION")

SOURCE_FILE = RAW_DATA_DIR / "employees.csv"


def load_employee_dimension():

    if not SOURCE_FILE.exists():
        raise FileNotFoundError(
            f"Employee source file not found: {SOURCE_FILE}"
        )

    df = pd.read_csv(SOURCE_FILE)

    required_columns = [
        "employee_id",
        "employee_name",
        "email",
        "department",
        "job_role",
        "store_id",
        "joining_date",
        "employment_status"
    ]

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    df = df[required_columns].copy()

    df = df.dropna(
        subset=["employee_id", "employee_name"]
    )

    df["employee_id"] = (
        df["employee_id"].astype(str).str.strip()
    )

    df = df.drop_duplicates(
        subset=["employee_id"],
        keep="last"
    )

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    inserted_count = 0
    updated_count = 0
    unchanged_count = 0

    try:

        for _, row in df.iterrows():

            employee_id = str(row["employee_id"]).strip()

            values = {
                "employee_name": str(row["employee_name"]).strip(),

                "email": (
                    None if pd.isna(row["email"])
                    else str(row["email"]).strip()
                ),

                "department": (
                    None if pd.isna(row["department"])
                    else str(row["department"]).strip()
                ),

                "job_role": (
                    None if pd.isna(row["job_role"])
                    else str(row["job_role"]).strip()
                ),

                "store_id": (
                    None if pd.isna(row["store_id"])
                    else str(row["store_id"]).strip()
                ),

                "joining_date": (
                    None if pd.isna(row["joining_date"])
                    else pd.to_datetime(
                        row["joining_date"],
                        errors="raise"
                    ).date()
                ),

                "employment_status": (
                    None if pd.isna(row["employment_status"])
                    else str(row["employment_status"]).strip()
                )
            }

            # Validate the store business key.
            if values["store_id"] is not None:

                cursor.execute(
                    """
                    SELECT store_key
                    FROM dim_store
                    WHERE store_id = %s
                      AND is_current = TRUE
                    """,
                    (values["store_id"],)
                )

                store = cursor.fetchone()

                if store is None:
                    raise ValueError(
                        f"Store {values['store_id']} "
                        f"not found for employee {employee_id}"
                    )

            # Find the current employee version.
            cursor.execute(
                """
                SELECT *
                FROM dim_employee
                WHERE employee_id = %s
                  AND is_current = TRUE
                """,
                (employee_id,)
            )

            existing = cursor.fetchone()

            if existing is None:

                cursor.execute(
                    """
                    INSERT INTO dim_employee (
                        employee_id,
                        employee_name,
                        email,
                        department,
                        job_role,
                        store_id,
                        joining_date,
                        employment_status,
                        effective_start_date,
                        effective_end_date,
                        is_current
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s,
                        %s, '9999-12-31 23:59:59', TRUE
                    )
                    """,
                    (
                        employee_id,
                        values["employee_name"],
                        values["email"],
                        values["department"],
                        values["job_role"],
                        values["store_id"],
                        values["joining_date"],
                        values["employment_status"],
                        datetime.now()
                    )
                )

                inserted_count += 1

            else:

                tracked_columns = [
                    "employee_name",
                    "email",
                    "department",
                    "job_role",
                    "store_id",
                    "joining_date",
                    "employment_status"
                ]

                changed = any(
                    existing[column] != values[column]
                    for column in tracked_columns
                )

                if changed:

                    now = datetime.now()

                    # Expire the previous employee version.
                    cursor.execute(
                        """
                        UPDATE dim_employee
                        SET effective_end_date = %s,
                            is_current = FALSE
                        WHERE employee_key = %s
                        """,
                        (now, existing["employee_key"])
                    )

                    # Insert the new employee version.
                    cursor.execute(
                        """
                        INSERT INTO dim_employee (
                            employee_id,
                            employee_name,
                            email,
                            department,
                            job_role,
                            store_id,
                            joining_date,
                            employment_status,
                            effective_start_date,
                            effective_end_date,
                            is_current
                        )
                        VALUES (
                            %s, %s, %s, %s, %s, %s, %s, %s,
                            %s, '9999-12-31 23:59:59', TRUE
                        )
                        """,
                        (
                            employee_id,
                            values["employee_name"],
                            values["email"],
                            values["department"],
                            values["job_role"],
                            values["store_id"],
                            values["joining_date"],
                            values["employment_status"],
                            now
                        )
                    )

                    updated_count += 1

                else:
                    unchanged_count += 1

        connection.commit()

        logger.info(
            "Employee dimension loaded successfully | "
            "Inserted: %s | Updated: %s | Unchanged: %s",
            inserted_count,
            updated_count,
            unchanged_count
        )

    except Exception:
        connection.rollback()
        logger.exception("Employee dimension loading failed")
        raise

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    load_employee_dimension()
