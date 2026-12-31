from fastapi import APIRouter

from config.database import get_db_connection
from config.logger import get_logger
from api.schemas.inventory import InventorySummaryResponse
from api.services.exceptions import (
    DatabaseConnectionError,
    DatabaseQueryError
)

router = APIRouter(
    prefix="/inventory",
    tags=["Inventory Analytics"]
)

logger = get_logger("INVENTORY_API")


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
        logger.exception("Inventory database query failed")
        raise DatabaseQueryError()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


@router.get("/summary", response_model=InventorySummaryResponse)
def get_inventory_summary():
    query = """
        SELECT
            COUNT(*) AS total_inventory_records,
            SUM(opening_stock) AS total_opening_stock,
            SUM(received_quantity) AS total_received,
            SUM(sold_quantity) AS total_sold,
            SUM(closing_stock) AS total_closing_stock
        FROM fact_inventory
    """

    results = execute_query(query)

    return {
        "status": "success",
        "data": results[0]
    }


@router.get("/products")
def get_product_inventory():
    query = """
        SELECT
            p.product_id,
            p.product_name,
            p.category,
            SUM(f.opening_stock) AS total_opening_stock,
            SUM(f.received_quantity) AS total_received,
            SUM(f.sold_quantity) AS total_sold,
            SUM(f.closing_stock) AS total_closing_stock
        FROM fact_inventory f
        JOIN dim_product p
            ON f.product_key = p.product_key
        GROUP BY
            p.product_id,
            p.product_name,
            p.category
        ORDER BY total_closing_stock DESC
    """

    results = execute_query(query)

    return {
        "status": "success",
        "total_products": len(results),
        "data": results
    }


@router.get("/stores")
def get_store_inventory():
    query = """
        SELECT
            s.store_id,
            s.store_name,
            s.city,
            s.region,
            SUM(f.opening_stock) AS total_opening_stock,
            SUM(f.received_quantity) AS total_received,
            SUM(f.sold_quantity) AS total_sold,
            SUM(f.closing_stock) AS total_closing_stock
        FROM fact_inventory f
        JOIN dim_store s
            ON f.store_key = s.store_key
        GROUP BY
            s.store_id,
            s.store_name,
            s.city,
            s.region
        ORDER BY total_closing_stock DESC
    """

    results = execute_query(query)

    return {
        "status": "success",
        "total_stores": len(results),
        "data": results
    }


@router.get("/low-stock")
def get_low_stock_products():
    query = """
        SELECT
            p.product_id,
            p.product_name,
            p.category,
            s.store_name,
            f.closing_stock,
            f.reorder_level
        FROM fact_inventory f
        JOIN dim_product p
            ON f.product_key = p.product_key
        JOIN dim_store s
            ON f.store_key = s.store_key
        WHERE f.closing_stock <= f.reorder_level
        ORDER BY f.closing_stock ASC
    """

    results = execute_query(query)

    return {
        "status": "success",
        "total_low_stock_records": len(results),
        "data": results
    }


@router.get("/movement")
def get_inventory_movement():
    query = """
        SELECT
            p.product_id,
            p.product_name,
            SUM(f.opening_stock) AS total_opening_stock,
            SUM(f.received_quantity) AS total_received,
            SUM(f.sold_quantity) AS total_sold,
            SUM(f.closing_stock) AS total_closing_stock,
            SUM(f.received_quantity) - SUM(f.sold_quantity)
                AS net_stock_movement
        FROM fact_inventory f
        JOIN dim_product p
            ON f.product_key = p.product_key
        GROUP BY
            p.product_id,
            p.product_name
        ORDER BY net_stock_movement DESC
    """

    results = execute_query(query)

    return {
        "status": "success",
        "data": results
    }
