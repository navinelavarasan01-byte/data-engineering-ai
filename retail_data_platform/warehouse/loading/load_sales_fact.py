
from decimal import Decimal, InvalidOperation

import pandas as pd

from config.database import get_db_connection
from config.logger import get_logger
from config.settings import RAW_DATA_DIR

logger = get_logger("SALES_FACT")

SOURCE_FILE = RAW_DATA_DIR / "sales.csv"


def load_sales_fact():

    if not SOURCE_FILE.exists():
        raise FileNotFoundError(
            f"Sales source file not found: {SOURCE_FILE}"
        )

    df = pd.read_csv(SOURCE_FILE)

    required_columns = [
        "transaction_id",
        "line_number",
        "customer_id",
        "product_id",
        "store_id",
        "transaction_timestamp",
        "quantity",
        "unit_price",
        "discount_amount"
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
        logger.warning("Sales source file contains no records")
        return

    # Validate mandatory fields.
    mandatory_columns = [
        "transaction_id",
        "line_number",
        "customer_id",
        "product_id",
        "store_id",
        "transaction_timestamp",
        "quantity",
        "unit_price"
    ]

    if df[mandatory_columns].isnull().any().any():
        raise ValueError(
            "Sales data contains missing mandatory values"
        )

    df["transaction_id"] = (
        df["transaction_id"].astype(str).str.strip()
    )

    for column in ["customer_id", "product_id", "store_id"]:
        df[column] = df[column].astype(str).str.strip()

    df["line_number"] = pd.to_numeric(
        df["line_number"], errors="raise"
    )

    df["quantity"] = pd.to_numeric(
        df["quantity"], errors="raise"
    )

    df["unit_price"] = pd.to_numeric(
        df["unit_price"], errors="raise"
    )

    df["discount_amount"] = pd.to_numeric(
        df["discount_amount"].fillna(0),
        errors="raise"
    )

    df["transaction_timestamp"] = pd.to_datetime(
        df["transaction_timestamp"],
        errors="raise"
    )

    if (df["quantity"] <= 0).any():
        raise ValueError("Sales quantity must be greater than zero")

    if (df["unit_price"] < 0).any():
        raise ValueError("Unit price cannot be negative")

    if (df["discount_amount"] < 0).any():
        raise ValueError("Discount cannot be negative")

    # Each transaction line must be unique.
    if df.duplicated(
        subset=["transaction_id", "line_number"]
    ).any():
        raise ValueError(
            "Duplicate transaction_id and line_number found"
        )

    connection = get_db_connection()
    cursor = connection.cursor()

    inserted_count = 0
    skipped_count = 0

    try:

        for _, row in df.iterrows():

            transaction_id = row["transaction_id"]
            line_number = int(row["line_number"])

            quantity = int(row["quantity"])

            unit_price = Decimal(str(row["unit_price"]))
            discount_amount = Decimal(
                str(row["discount_amount"])
            )

            gross_amount = unit_price * quantity

            if discount_amount > gross_amount:
                raise ValueError(
                    f"Discount exceeds gross amount for "
                    f"{transaction_id}, line {line_number}"
                )

            total_amount = gross_amount - discount_amount

            # Resolve current customer surrogate key.
            cursor.execute(
                """
                SELECT customer_key
                FROM dim_customer
                WHERE customer_id = %s
                  AND is_current = TRUE
                """,
                (row["customer_id"],)
            )

            customer = cursor.fetchone()

            if customer is None:
                raise ValueError(
                    f"Customer not found: {row['customer_id']}"
                )

            # Resolve current product surrogate key.
            cursor.execute(
                """
                SELECT product_key
                FROM dim_product
                WHERE product_id = %s
                  AND is_current = TRUE
                """,
                (row["product_id"],)
            )

            product = cursor.fetchone()

            if product is None:
                raise ValueError(
                    f"Product not found: {row['product_id']}"
                )

            # Resolve current store surrogate key.
            cursor.execute(
                """
                SELECT store_key
                FROM dim_store
                WHERE store_id = %s
                  AND is_current = TRUE
                """,
                (row["store_id"],)
            )

            store = cursor.fetchone()

            if store is None:
                raise ValueError(
                    f"Store not found: {row['store_id']}"
                )

            # Resolve date surrogate key.
            transaction_date = (
                row["transaction_timestamp"].date()
            )

            date_key = int(
                transaction_date.strftime("%Y%m%d")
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
                    f"Date not found in dim_date: {transaction_date}"
                )

            # Insert sales fact record.
            cursor.execute(
                """
                INSERT INTO fact_sales (
                    transaction_id,
                    line_number,
                    customer_key,
                    product_key,
                    date_key,
                    store_key,
                    quantity,
                    unit_price,
                    discount_amount,
                    total_amount,
                    transaction_timestamp
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s
                )
                ON DUPLICATE KEY UPDATE
                    transaction_id = VALUES(transaction_id)
                """,
                (
                    transaction_id,
                    line_number,
                    customer[0],
                    product[0],
                    date_record[0],
                    store[0],
                    quantity,
                    unit_price,
                    discount_amount,
                    total_amount,
                    row["transaction_timestamp"].to_pydatetime()
                )
            )

            if cursor.rowcount == 1:
                inserted_count += 1
            else:
                skipped_count += 1

        connection.commit()

        logger.info(
            "Sales fact loaded successfully | "
            "Inserted: %s | Skipped: %s",
            inserted_count,
            skipped_count
        )

    except Exception:
        connection.rollback()
        logger.exception("Sales fact loading failed")
        raise

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    load_sales_fact()
