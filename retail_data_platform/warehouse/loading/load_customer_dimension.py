from datetime import datetime

import pandas as pd

from config.database import get_db_connection
from config.logger import get_logger
from config.settings import RAW_DATA_DIR

logger = get_logger("CUSTOMER_DIMENSION")

SOURCE_FILE = RAW_DATA_DIR / "customers.csv"


def load_customer_dimension():
    if not SOURCE_FILE.exists():
        raise FileNotFoundError(
            f"Customer source file not found: {SOURCE_FILE}"
        )

    df = pd.read_csv(SOURCE_FILE)

    required_columns = [
        "customer_id",
        "customer_name",
        "email",
        "phone",
        "city",
        "state",
        "country",
        "customer_segment"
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
    df = df.dropna(subset=["customer_id", "customer_name"])
    df = df.drop_duplicates(subset=["customer_id"], keep="last")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    inserted_count = 0
    updated_count = 0
    unchanged_count = 0

    try:
        for _, row in df.iterrows():
            customer_id = str(row["customer_id"]).strip()

            values = {
                column: (
                    None if pd.isna(row[column])
                    else str(row[column]).strip()
                )
                for column in required_columns
                if column != "customer_id"
            }

            cursor.execute(
                """
                SELECT *
                FROM dim_customer
                WHERE customer_id = %s
                  AND is_current = TRUE
                """,
                (customer_id,)
            )

            existing = cursor.fetchone()

            if existing is None:
                cursor.execute(
                    """
                    INSERT INTO dim_customer (
                        customer_id,
                        customer_name,
                        email,
                        phone,
                        city,
                        state,
                        country,
                        customer_segment,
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
                        customer_id,
                        values["customer_name"],
                        values["email"],
                        values["phone"],
                        values["city"],
                        values["state"],
                        values["country"],
                        values["customer_segment"],
                        datetime.now()
                    )
                )
                inserted_count += 1

            else:
                tracked_columns = [
                    "customer_name",
                    "email",
                    "phone",
                    "city",
                    "state",
                    "country",
                    "customer_segment"
                ]

                changed = any(
                    (existing[column] or None) != (values[column] or None)
                    for column in tracked_columns
                )

                if changed:
                    now = datetime.now()

                    cursor.execute(
                        """
                        UPDATE dim_customer
                        SET effective_end_date = %s,
                            is_current = FALSE
                        WHERE customer_key = %s
                        """,
                        (now, existing["customer_key"])
                    )

                    cursor.execute(
                        """
                        INSERT INTO dim_customer (
                            customer_id,
                            customer_name,
                            email,
                            phone,
                            city,
                            state,
                            country,
                            customer_segment,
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
                            customer_id,
                            values["customer_name"],
                            values["email"],
                            values["phone"],
                            values["city"],
                            values["state"],
                            values["country"],
                            values["customer_segment"],
                            now
                        )
                    )
                    updated_count += 1

                else:
                    unchanged_count += 1

        connection.commit()

        logger.info(
            "Customer dimension loaded successfully | "
            "Inserted: %s | Updated: %s | Unchanged: %s",
            inserted_count,
            updated_count,
            unchanged_count
        )

    except Exception:
        connection.rollback()
        logger.exception("Customer dimension loading failed")
        raise

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    load_customer_dimension()
