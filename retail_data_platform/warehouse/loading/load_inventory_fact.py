
import pandas as pd

from config.database import get_db_connection
from config.logger import get_logger
from config.settings import RAW_DATA_DIR

logger = get_logger("INVENTORY_FACT")

SOURCE_FILE = RAW_DATA_DIR / "inventory.csv"


def load_inventory_fact():

    if not SOURCE_FILE.exists():
        raise FileNotFoundError(
            f"Inventory source file not found: {SOURCE_FILE}"
        )

    df = pd.read_csv(SOURCE_FILE)

    required_columns = [
        "product_id",
        "store_id",
        "snapshot_date",
        "opening_stock",
        "received_quantity",
        "sold_quantity",
        "reorder_level"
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
        logger.warning("Inventory source file contains no records")
        return

    mandatory_columns = [
        "product_id",
        "store_id",
        "snapshot_date",
        "opening_stock",
        "received_quantity",
        "sold_quantity",
        "reorder_level"
    ]

    if df[mandatory_columns].isnull().any().any():
        raise ValueError(
            "Inventory data contains missing mandatory values"
        )

    df["product_id"] = df["product_id"].astype(str).str.strip()
    df["store_id"] = df["store_id"].astype(str).str.strip()

    df["snapshot_date"] = pd.to_datetime(
        df["snapshot_date"],
        errors="raise"
    )

    numeric_columns = [
        "opening_stock",
        "received_quantity",
        "sold_quantity",
        "reorder_level"
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="raise"
        )

        if (df[column] < 0).any():
            raise ValueError(
                f"{column} cannot contain negative values"
            )

        if (df[column] % 1 != 0).any():
            raise ValueError(
                f"{column} must contain whole numbers"
            )

        df[column] = df[column].astype(int)

    # One inventory snapshot per product, store and date.
    if df.duplicated(
        subset=["product_id", "store_id", "snapshot_date"]
    ).any():
        raise ValueError(
            "Duplicate product/store/date inventory snapshots found"
        )

    connection = get_db_connection()
    cursor = connection.cursor()

    inserted_count = 0
    skipped_count = 0

    try:

        for _, row in df.iterrows():

            product_id = row["product_id"]
            store_id = row["store_id"]

            opening_stock = int(row["opening_stock"])
            received_quantity = int(row["received_quantity"])
            sold_quantity = int(row["sold_quantity"])
            reorder_level = int(row["reorder_level"])

            # Calculate closing stock.
            closing_stock = (
                opening_stock
                + received_quantity
                - sold_quantity
            )

            if closing_stock < 0:
                raise ValueError(
                    f"Sold quantity exceeds available stock for "
                    f"product {product_id} at store {store_id}"
                )

            # Resolve product surrogate key.
            cursor.execute(
                """
                SELECT product_key
                FROM dim_product
                WHERE product_id = %s
                  AND is_current = TRUE
                """,
                (product_id,)
            )

            product = cursor.fetchone()

            if product is None:
                raise ValueError(
                    f"Product not found: {product_id}"
                )

            # Resolve store surrogate key.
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

            # Resolve date surrogate key.
            snapshot_date = row["snapshot_date"].date()

            date_key = int(
                snapshot_date.strftime("%Y%m%d")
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
                    f"Date not found in dim_date: {snapshot_date}"
                )

            # Insert inventory snapshot.
            cursor.execute(
                """
                INSERT INTO fact_inventory (
                    product_key,
                    store_key,
                    date_key,
                    opening_stock,
                    received_quantity,
                    sold_quantity,
                    closing_stock,
                    reorder_level
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    product_key = VALUES(product_key)
                """,
                (
                    product[0],
                    store[0],
                    date_record[0],
                    opening_stock,
                    received_quantity,
                    sold_quantity,
                    closing_stock,
                    reorder_level
                )
            )

            if cursor.rowcount == 1:
                inserted_count += 1
            else:
                skipped_count += 1

        connection.commit()

        logger.info(
            "Inventory fact loaded successfully | "
            "Inserted: %s | Skipped: %s",
            inserted_count,
            skipped_count
        )

    except Exception:
        connection.rollback()
        logger.exception("Inventory fact loading failed")
        raise

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    load_inventory_fact()
