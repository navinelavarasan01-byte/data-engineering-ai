import pytest
from decimal import Decimal

from config.database import get_db_connection


@pytest.fixture
def db_connection():
    """Create and close a MySQL database connection."""
    connection = get_db_connection()

    assert connection is not None, "Database connection failed"

    yield connection

    connection.close()


def fetch_one(connection, query):
    cursor = connection.cursor(dictionary=True)
    cursor.execute(query)
    result = cursor.fetchone()
    cursor.close()
    return result


def fetch_all(connection, query):
    cursor = connection.cursor(dictionary=True)
    cursor.execute(query)
    results = cursor.fetchall()
    cursor.close()
    return results


# ==========================================================
# 1. TABLE EXISTENCE TESTS
# ==========================================================

@pytest.mark.parametrize(
    "table_name",
    [
        "dim_customer",
        "dim_product",
        "dim_date",
        "dim_store",
        "dim_employee",
        "fact_sales",
        "fact_inventory",
        "fact_attendance",
    ],
)
def test_warehouse_table_exists(db_connection, table_name):
    result = fetch_one(
        db_connection,
        """
        SELECT COUNT(*) AS table_count
        FROM information_schema.tables
        WHERE table_schema = DATABASE()
        AND table_name = %s
        """.replace("%s", f"'{table_name}'"),
    )

    assert result["table_count"] == 1


# ==========================================================
# 2. DUPLICATE SALES TEST
# ==========================================================

def test_no_duplicate_sales_lines(db_connection):
    result = fetch_one(
        db_connection,
        """
        SELECT COUNT(*) AS duplicate_count
        FROM (
            SELECT transaction_id, line_number
            FROM fact_sales
            GROUP BY transaction_id, line_number
            HAVING COUNT(*) > 1
        ) duplicates
        """,
    )

    assert result["duplicate_count"] == 0


# ==========================================================
# 3. INVALID SALES AMOUNT TEST
# ==========================================================

def test_sales_amount_calculation(db_connection):
    result = fetch_one(
        db_connection,
        """
        SELECT COUNT(*) AS invalid_count
        FROM fact_sales
        WHERE total_amount !=
            (quantity * unit_price - discount_amount)
        """,
    )

    assert result["invalid_count"] == 0


def test_sales_values_are_valid(db_connection):
    result = fetch_one(
        db_connection,
        """
        SELECT COUNT(*) AS invalid_count
        FROM fact_sales
        WHERE quantity <= 0
           OR unit_price < 0
           OR discount_amount < 0
           OR total_amount < 0
           OR discount_amount > quantity * unit_price
        """,
    )

    assert result["invalid_count"] == 0


# ==========================================================
# 4. INVENTORY CALCULATION TEST
# ==========================================================

def test_inventory_stock_calculation(db_connection):
    result = fetch_one(
        db_connection,
        """
        SELECT COUNT(*) AS invalid_count
        FROM fact_inventory
        WHERE closing_stock !=
            opening_stock + received_quantity - sold_quantity
        """,
    )

    assert result["invalid_count"] == 0


def test_inventory_values_are_non_negative(db_connection):
    result = fetch_one(
        db_connection,
        """
        SELECT COUNT(*) AS invalid_count
        FROM fact_inventory
        WHERE opening_stock < 0
           OR received_quantity < 0
           OR sold_quantity < 0
           OR closing_stock < 0
           OR reorder_level < 0
        """,
    )

    assert result["invalid_count"] == 0


# ==========================================================
# 5. ATTENDANCE VALIDATION TESTS
# ==========================================================

def test_attendance_status_is_valid(db_connection):
    result = fetch_one(
        db_connection,
        """
        SELECT COUNT(*) AS invalid_count
        FROM fact_attendance
        WHERE attendance_status NOT IN
            ('Present', 'Absent', 'Leave', 'Holiday')
        """,
    )

    assert result["invalid_count"] == 0


def test_attendance_hours_are_valid(db_connection):
    result = fetch_one(
        db_connection,
        """
        SELECT COUNT(*) AS invalid_count
        FROM fact_attendance
        WHERE working_hours < 0
           OR overtime_hours < 0
           OR overtime_hours > working_hours
        """,
    )

    assert result["invalid_count"] == 0


def test_attendance_unique_employee_date(db_connection):
    result = fetch_one(
        db_connection,
        """
        SELECT COUNT(*) AS duplicate_count
        FROM (
            SELECT employee_key, date_key
            FROM fact_attendance
            GROUP BY employee_key, date_key
            HAVING COUNT(*) > 1
        ) duplicates
        """,
    )

    assert result["duplicate_count"] == 0


# ==========================================================
# 6. FOREIGN KEY REFERENCE VALIDATION
# ==========================================================

@pytest.mark.parametrize(
    "fact_table, foreign_key, dimension_table, dimension_key",
    [
        ("fact_sales", "customer_key", "dim_customer", "customer_key"),
        ("fact_sales", "product_key", "dim_product", "product_key"),
        ("fact_sales", "date_key", "dim_date", "date_key"),
        ("fact_sales", "store_key", "dim_store", "store_key"),
        ("fact_inventory", "product_key", "dim_product", "product_key"),
        ("fact_inventory", "store_key", "dim_store", "store_key"),
        ("fact_inventory", "date_key", "dim_date", "date_key"),
        ("fact_attendance", "employee_key", "dim_employee", "employee_key"),
        ("fact_attendance", "store_key", "dim_store", "store_key"),
        ("fact_attendance", "date_key", "dim_date", "date_key"),
    ],
)
def test_foreign_key_references(
    db_connection,
    fact_table,
    foreign_key,
    dimension_table,
    dimension_key,
):
    query = f"""
        SELECT COUNT(*) AS invalid_count
        FROM {fact_table} f
        LEFT JOIN {dimension_table} d
            ON f.{foreign_key} = d.{dimension_key}
        WHERE d.{dimension_key} IS NULL
    """

    result = fetch_one(db_connection, query)

    assert result["invalid_count"] == 0


# ==========================================================
# 7. WAREHOUSE RECORD COUNT TESTS
# ==========================================================

def test_sales_fact_has_records(db_connection):
    result = fetch_one(
        db_connection,
        "SELECT COUNT(*) AS total FROM fact_sales",
    )

    assert result["total"] > 0


def test_inventory_fact_has_records(db_connection):
    result = fetch_one(
        db_connection,
        "SELECT COUNT(*) AS total FROM fact_inventory",
    )

    assert result["total"] > 0


def test_attendance_fact_has_records(db_connection):
    result = fetch_one(
        db_connection,
        "SELECT COUNT(*) AS total FROM fact_attendance",
    )

    assert result["total"] > 0
