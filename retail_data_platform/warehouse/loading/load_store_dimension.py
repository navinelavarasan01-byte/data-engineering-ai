
from datetime import datetime

import pandas as pd

from config.database import get_db_connection
from config.logger import get_logger
from config.settings import RAW_DATA_DIR

logger = get_logger("STORE_DIMENSION")

SOURCE_FILE = RAW_DATA_DIR / "stores.csv"


def load_store_dimension():

    if not SOURCE_FILE.exists():
        raise FileNotFoundError(
            f"Store source file not found: {SOURCE_FILE}"
        )

    df = pd.read_csv(SOURCE_FILE)

    required_columns = [
        "store_id",
        "store_name",
        "store_type",
        "city",
        "state",
        "country",
        "region",
        "opening_date",
        "is_active"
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
        subset=["store_id", "store_name"]
    )

    df["store_id"] = df["store_id"].astype(str).str.strip()

    df = df.drop_duplicates(
        subset=["store_id"],
        keep="last"
    )

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    inserted_count = 0
    updated_count = 0
    unchanged_count = 0

    try:

        for _, row in df.iterrows():

            store_id = str(row["store_id"]).strip()

            values = {
                "store_name": str(row["store_name"]).strip(),
                "store_type": (
                    None if pd.isna(row["store_type"])
                    else str(row["store_type"]).strip()
                ),
                "city": (
                    None if pd.isna(row["city"])
                    else str(row["city"]).strip()
                ),
                "state": (
                    None if pd.isna(row["state"])
                    else str(row["state"]).strip()
                ),
                "country": (
                    None if pd.isna(row["country"])
                    else str(row["country"]).strip()
                ),
                "region": (
                    None if pd.isna(row["region"])
                    else str(row["region"]).strip()
                ),
                "opening_date": (
                    None if pd.isna(row["opening_date"])
                    else pd.to_datetime(
                        row["opening_date"],
                        errors="raise"
                    ).date()
                ),
                "is_active": (
                    False if pd.isna(row["is_active"])
                    else str(row["is_active"]).strip().lower()
                    in ["true", "1", "yes"]
                )
            }

            cursor.execute(
                """
                SELECT *
                FROM dim_store
                WHERE store_id = %s
                  AND is_current = TRUE
                """,
                (store_id,)
            )

            existing = cursor.fetchone()

            if existing is None:

                cursor.execute(
                    """
                    INSERT INTO dim_store (
                        store_id,
                        store_name,
                        store_type,
                        city,
                        state,
                        country,
                        region,
                        opening_date,
                        is_active,
                        effective_start_date,
                        effective_end_date,
                        is_current
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s, %s,
                        %s, '9999-12-31 23:59:59', TRUE
                    )
                    """,
                    (
                        store_id,
                        values["store_name"],
                        values["store_type"],
                        values["city"],
                        values["state"],
                        values["country"],
                        values["region"],
                        values["opening_date"],
                        values["is_active"],
                        datetime.now()
                    )
                )

                inserted_count += 1

            else:

                tracked_columns = [
                    "store_name",
                    "store_type",
                    "city",
                    "state",
                    "country",
                    "region",
                    "opening_date",
                    "is_active"
                ]

                changed = any(
                    existing[column] != values[column]
                    for column in tracked_columns
                )

                if changed:

                    now = datetime.now()

                    cursor.execute(
                        """
                        UPDATE dim_store
                        SET effective_end_date = %s,
                            is_current = FALSE
                        WHERE store_key = %s
                        """,
                        (now, existing["store_key"])
                    )

                    cursor.execute(
                        """
                        INSERT INTO dim_store (
                            store_id,
                            store_name,
                            store_type,
                            city,
                            state,
                            country,
                            region,
                            opening_date,
                            is_active,
                            effective_start_date,
                            effective_end_date,
                            is_current
                        )
                        VALUES (
                            %s, %s, %s, %s, %s, %s, %s, %s, %s,
                            %s, '9999-12-31 23:59:59', TRUE
                        )
                        """,
                        (
                            store_id,
                            values["store_name"],
                            values["store_type"],
                            values["city"],
                            values["state"],
                            values["country"],
                            values["region"],
                            values["opening_date"],
                            values["is_active"],
                            now
                        )
                    )

                    updated_count += 1

                else:
                    unchanged_count += 1

        connection.commit()

        logger.info(
            "Store dimension loaded successfully | "
            "Inserted: %s | Updated: %s | Unchanged: %s",
            inserted_count,
            updated_count,
            unchanged_count
        )

    except Exception:
        connection.rollback()
        logger.exception("Store dimension loading failed")
        raise

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    load_store_dimension()
