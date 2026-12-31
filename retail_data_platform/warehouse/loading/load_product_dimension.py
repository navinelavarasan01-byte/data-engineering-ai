
from datetime import datetime

import pandas as pd

from config.database import get_db_connection
from config.logger import get_logger
from config.settings import RAW_DATA_DIR

logger = get_logger("PRODUCT_DIMENSION")

SOURCE_FILE = RAW_DATA_DIR / "products.csv"


def load_product_dimension():
    if not SOURCE_FILE.exists():
        raise FileNotFoundError(
            f"Product source file not found: {SOURCE_FILE}"
        )

    df = pd.read_csv(SOURCE_FILE)

    required_columns = [
        "product_id",
        "product_name",
        "category",
        "subcategory",
        "brand",
        "unit_price"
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
        subset=["product_id", "product_name"]
    )

    df["product_id"] = df["product_id"].astype(str).str.strip()
    df = df.drop_duplicates(
        subset=["product_id"],
        keep="last"
    )

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    inserted_count = 0
    updated_count = 0
    unchanged_count = 0

    try:
        for _, row in df.iterrows():

            product_id = str(row["product_id"]).strip()

            values = {
                "product_name": str(row["product_name"]).strip(),
                "category": (
                    None if pd.isna(row["category"])
                    else str(row["category"]).strip()
                ),
                "subcategory": (
                    None if pd.isna(row["subcategory"])
                    else str(row["subcategory"]).strip()
                ),
                "brand": (
                    None if pd.isna(row["brand"])
                    else str(row["brand"]).strip()
                ),
                "unit_price": (
                    None if pd.isna(row["unit_price"])
                    else float(row["unit_price"])
                )
            }

            if values["unit_price"] is not None:
                if values["unit_price"] < 0:
                    raise ValueError(
                        f"Negative product price for {product_id}"
                    )

            cursor.execute(
                """
                SELECT *
                FROM dim_product
                WHERE product_id = %s
                  AND is_current = TRUE
                """,
                (product_id,)
            )

            existing = cursor.fetchone()

            if existing is None:

                cursor.execute(
                    """
                    INSERT INTO dim_product (
                        product_id,
                        product_name,
                        category,
                        subcategory,
                        brand,
                        unit_price,
                        effective_start_date,
                        effective_end_date,
                        is_current
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, '9999-12-31 23:59:59', TRUE
                    )
                    """,
                    (
                        product_id,
                        values["product_name"],
                        values["category"],
                        values["subcategory"],
                        values["brand"],
                        values["unit_price"],
                        datetime.now()
                    )
                )

                inserted_count += 1

            else:

                tracked_columns = [
                    "product_name",
                    "category",
                    "subcategory",
                    "brand",
                    "unit_price"
                ]

                changed = any(
                    existing[column] != values[column]
                    for column in tracked_columns
                )

                if changed:

                    now = datetime.now()

                    cursor.execute(
                        """
                        UPDATE dim_product
                        SET effective_end_date = %s,
                            is_current = FALSE
                        WHERE product_key = %s
                        """,
                        (now, existing["product_key"])
                    )

                    cursor.execute(
                        """
                        INSERT INTO dim_product (
                            product_id,
                            product_name,
                            category,
                            subcategory,
                            brand,
                            unit_price,
                            effective_start_date,
                            effective_end_date,
                            is_current
                        )
                        VALUES (
                            %s, %s, %s, %s, %s, %s,
                            %s, '9999-12-31 23:59:59', TRUE
                        )
                        """,
                        (
                            product_id,
                            values["product_name"],
                            values["category"],
                            values["subcategory"],
                            values["brand"],
                            values["unit_price"],
                            now
                        )
                    )

                    updated_count += 1

                else:
                    unchanged_count += 1

        connection.commit()

        logger.info(
            "Product dimension loaded successfully | "
            "Inserted: %s | Updated: %s | Unchanged: %s",
            inserted_count,
            updated_count,
            unchanged_count
        )

    except Exception:
        connection.rollback()
        logger.exception("Product dimension loading failed")
        raise

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    load_product_dimension()
