
import pandas as pd

from config.database import get_db_connection
from config.logger import get_logger
from config.settings import RAW_DATA_DIR

logger = get_logger("ATTENDANCE_FACT")

SOURCE_FILE = RAW_DATA_DIR / "attendance.csv"


def load_attendance_fact():

    if not SOURCE_FILE.exists():
        raise FileNotFoundError(
            f"Attendance source file not found: {SOURCE_FILE}"
        )

    df = pd.read_csv(SOURCE_FILE)

    required_columns = [
        "employee_id",
        "store_id",
        "attendance_date",
        "attendance_status",
        "check_in_time",
        "check_out_time"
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

    if df.empty:
        logger.warning("Attendance source file contains no records")
        return

    mandatory_columns = [
        "employee_id",
        "store_id",
        "attendance_date",
        "attendance_status"
    ]

    if df[mandatory_columns].isnull().any().any():
        raise ValueError(
            "Attendance data contains missing mandatory values"
        )

    df["employee_id"] = (
        df["employee_id"].astype(str).str.strip()
    )

    df["store_id"] = (
        df["store_id"].astype(str).str.strip()
    )

    # Correct pandas string method.
    df["attendance_status"] = (
        df["attendance_status"]
        .astype(str)
        .str.strip()
        .str.title()
    )

    valid_statuses = {
        "Present",
        "Absent",
        "Leave",
        "Holiday"
    }

    invalid_statuses = (
        set(df["attendance_status"].unique()) - valid_statuses
    )

    if invalid_statuses:
        raise ValueError(
            f"Invalid attendance statuses: {invalid_statuses}"
        )

    df["attendance_date"] = pd.to_datetime(
        df["attendance_date"],
        errors="raise"
    ).dt.date

    if df.duplicated(
        subset=["employee_id", "attendance_date"]
    ).any():
        raise ValueError(
            "Duplicate employee attendance dates found"
        )

    connection = get_db_connection()
    cursor = connection.cursor()

    inserted_count = 0
    skipped_count = 0

    try:

        for _, row in df.iterrows():

            employee_id = row["employee_id"]
            store_id = row["store_id"]
            attendance_date = row["attendance_date"]
            attendance_status = row["attendance_status"]

            check_in_time = None
            check_out_time = None
            working_hours = 0.0
            overtime_hours = 0.0

            # Get employee surrogate key.
            cursor.execute(
                """
                SELECT employee_key, store_id
                FROM dim_employee
                WHERE employee_id = %s
                  AND is_current = TRUE
                """,
                (employee_id,)
            )

            employee = cursor.fetchone()

            if employee is None:
                raise ValueError(
                    f"Employee not found: {employee_id}"
                )

            employee_key = employee[0]
            employee_store_id = employee[1]

            # Validate employee's assigned store.
            if employee_store_id != store_id:
                raise ValueError(
                    f"Employee {employee_id} is not assigned "
                    f"to store {store_id}"
                )

            # Get store surrogate key.
            cursor.execute(
                """
                SELECT store_key
                FROM dim_store
                WHERE store_id = %s
                  AND is_current = TRUE
                """,
                (store_id,)
            )

            store = cursor.fetchone()

            if store is None:
                raise ValueError(
                    f"Store not found: {store_id}"
                )

            store_key = store[0]

            # Get date surrogate key.
            date_key = int(
                attendance_date.strftime("%Y%m%d")
            )

            cursor.execute(
                """
                SELECT date_key
                FROM dim_date
                WHERE date_key = %s
                """,
                (date_key,)
            )

            date_record = cursor.fetchone()

            if date_record is None:
                raise ValueError(
                    f"Date not found in dim_date: {attendance_date}"
                )

            # Calculate working and overtime hours.
            raw_check_in = row["check_in_time"]
            raw_check_out = row["check_out_time"]

            if attendance_status == "Present":

                if pd.isna(raw_check_in) or pd.isna(raw_check_out):
                    raise ValueError(
                        f"Check-in and check-out required "
                        f"for employee {employee_id}"
                    )

                check_in = pd.to_datetime(
                    f"{attendance_date} {raw_check_in}",
                    errors="raise"
                )

                check_out = pd.to_datetime(
                    f"{attendance_date} {raw_check_out}",
                    errors="raise"
                )

                if check_out <= check_in:
                    raise ValueError(
                        f"Invalid check-in/check-out times "
                        f"for employee {employee_id}"
                    )

                working_hours = (
                    check_out - check_in
                ).total_seconds() / 3600

                overtime_hours = max(
                    0.0,
                    working_hours - 8.0
                )

                check_in_time = check_in.to_pydatetime()
                check_out_time = check_out.to_pydatetime()

            else:

                if (
                    not pd.isna(raw_check_in)
                    or not pd.isna(raw_check_out)
                ):
                    raise ValueError(
                        f"Check-in/check-out must be empty "
                        f"for {attendance_status} employee "
                        f"{employee_id}"
                    )

            # Insert attendance fact record.
            cursor.execute(
                """
                INSERT INTO fact_attendance (
                    employee_key,
                    store_key,
                    date_key,
                    attendance_status,
                    check_in_time,
                    check_out_time,
                    working_hours,
                    overtime_hours
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    employee_key = VALUES(employee_key)
                """,
                (
                    employee_key,
                    store_key,
                    date_record[0],
                    attendance_status,
                    check_in_time,
                    check_out_time,
                    round(working_hours, 2),
                    round(overtime_hours, 2)
                )
            )

            if cursor.rowcount == 1:
                inserted_count += 1
            else:
                skipped_count += 1

        connection.commit()

        logger.info(
            "Attendance fact loaded successfully | "
            "Inserted: %s | Skipped: %s",
            inserted_count,
            skipped_count
        )

    except Exception:
        connection.rollback()
        logger.exception("Attendance fact loading failed")
        raise

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    load_attendance_fact()
