from fastapi import APIRouter

from config.database import get_db_connection
from config.logger import get_logger
from api.schemas.sales import SalesSummaryResponse
from api.services.exceptions import (
    DatabaseConnectionError,
    DatabaseQueryError
)

router = APIRouter(
    prefix="/sales",
    tags=["Sales Analytics"]
)

logger = get_logger("SALES_API")


def execute_query(query, params=None):
    connection = None
    cursor = None

    try:
        connection = get_db_connection()

        if connection is None:
            raise DatabaseConnectionError()

        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, params or ())
        return cursor.fetchall()

    except DatabaseConnectionError:
        raise

    except Exception:
        logger.exception("Sales database query failed")
        raise DatabaseQueryError()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


@router.get("/summary", response_model=SalesSummaryResponse)
def get_sales_summary():
    query = """
        SELECT
            COUNT(DISTINCT transaction_id) AS total_transactions,
            SUM(quantity) AS total_quantity_sold,
            SUM(total_amount) AS total_revenue,
            ROUND(AVG(total_amount), 2) AS average_sales_line_value
        FROM fact_sales
    """

    results = execute_query(query)

    return {
        "status": "success",
        "data": results[0]
    }


@router.get("/products")
def get_product_sales():
    query = """
        SELECT
            p.product_id,
            p.product_name,
            p.category,
            SUM(f.quantity) AS total_quantity_sold,
            SUM(f.total_amount) AS total_revenue,
            COUNT(DISTINCT f.transaction_id) AS total_transactions
        FROM fact_sales f
        JOIN dim_product p
            ON f.product_key = p.product_key
        GROUP BY
            p.product_id,
            p.product_name,
            p.category
        ORDER BY total_revenue DESC
    """

    results = execute_query(query)

    return {
        "status": "success",
        "total_products": len(results),
        "data": results
    }


@router.get("/stores")
def get_store_sales():
    query = """
        SELECT
            s.store_id,
            s.store_name,
            s.city,
            s.region,
            SUM(f.total_amount) AS total_revenue,
            SUM(f.quantity) AS total_quantity_sold,
            COUNT(DISTINCT f.transaction_id) AS total_transactions
        FROM fact_sales f
        JOIN dim_store s
            ON f.store_key = s.store_key
        GROUP BY
            s.store_id,
            s.store_name,
            s.city,
            s.region
        ORDER BY total_revenue DESC
    """

    results = execute_query(query)

    return {
        "status": "success",
        "total_stores": len(results),
        "data": results
    }


@router.get("/monthly")
def get_monthly_sales():
    query = """
        SELECT
            d.year_number,
            d.month_number,
            d.month_name,
            SUM(f.total_amount) AS monthly_revenue,
            SUM(f.quantity) AS total_quantity_sold,
            COUNT(DISTINCT f.transaction_id) AS total_transactions
        FROM fact_sales f
        JOIN dim_date d
            ON f.date_key = d.date_key
        GROUP BY
            d.year_number,
            d.month_number,
            d.month_name
        ORDER BY
            d.year_number,
            d.month_number
    """

    results = execute_query(query)

    return {
        "status": "success",
        "data": results
    }


@router.get("/customers/top")
def get_top_customers():
    query = """
        SELECT
            c.customer_id,
            c.customer_name,
            c.city,
            c.customer_segment,
            SUM(f.total_amount) AS total_revenue,
            COUNT(DISTINCT f.transaction_id) AS total_transactions
        FROM fact_sales f
        JOIN dim_customer c
            ON f.customer_key = c.customer_key
        GROUP BY
            c.customer_id,
            c.customer_name,
            c.city,
            c.customer_segment
        ORDER BY total_revenue DESC
        LIMIT 10
    """

    results = execute_query(query)

    return {
        "status": "success",
        "total_customers": len(results),
        "data": results
    }
