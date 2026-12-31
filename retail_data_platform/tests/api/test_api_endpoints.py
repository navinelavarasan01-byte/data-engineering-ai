
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


# -------------------------------
# General API Tests
# -------------------------------

def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "success"


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


# -------------------------------
# Sales API Tests
# -------------------------------

def test_sales_summary():
    response = client.get("/sales/summary")

    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert response.json()["data"]["total_transactions"] == 10


def test_sales_products():
    response = client.get("/sales/products")

    assert response.status_code == 200
    assert response.json()["status"] == "success"


def test_sales_stores():
    response = client.get("/sales/stores")

    assert response.status_code == 200
    assert response.json()["status"] == "success"


def test_sales_monthly():
    response = client.get("/sales/monthly")

    assert response.status_code == 200
    assert response.json()["status"] == "success"


def test_sales_top_customers():
    response = client.get("/sales/customers/top")

    assert response.status_code == 200
    assert response.json()["status"] == "success"


# -------------------------------
# Inventory API Tests
# -------------------------------

def test_inventory_summary():
    response = client.get("/inventory/summary")

    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert response.json()["data"]["total_inventory_records"] == 10


def test_inventory_products():
    response = client.get("/inventory/products")

    assert response.status_code == 200
    assert response.json()["status"] == "success"


def test_inventory_stores():
    response = client.get("/inventory/stores")

    assert response.status_code == 200
    assert response.json()["status"] == "success"


def test_inventory_low_stock():
    response = client.get("/inventory/low-stock")

    assert response.status_code == 200
    assert response.json()["status"] == "success"


def test_inventory_movement():
    response = client.get("/inventory/movement")

    assert response.status_code == 200
    assert response.json()["status"] == "success"


# -------------------------------
# Attendance API Tests
# -------------------------------

def test_attendance_summary():
    response = client.get("/attendance/summary")

    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert response.json()["data"]["total_attendance_records"] == 10


def test_attendance_employees():
    response = client.get("/attendance/employees")

    assert response.status_code == 200
    assert response.json()["status"] == "success"


def test_attendance_stores():
    response = client.get("/attendance/stores")

    assert response.status_code == 200
    assert response.json()["status"] == "success"


def test_attendance_hours():
    response = client.get("/attendance/hours")

    assert response.status_code == 200
    assert response.json()["status"] == "success"


def test_attendance_overtime():
    response = client.get("/attendance/overtime")

    assert response.status_code == 200
    assert response.json()["status"] == "success"
# -------------------------------
# Database Failure Tests
# -------------------------------

def test_sales_database_connection_failure(monkeypatch):
    from api.routers import sales

    monkeypatch.setattr(
        sales,
        "get_db_connection",
        lambda: None
    )

    response = client.get("/sales/summary")

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Database service is currently unavailable."
    )


def test_inventory_database_connection_failure(monkeypatch):
    from api.routers import inventory

    monkeypatch.setattr(
        inventory,
        "get_db_connection",
        lambda: None
    )

    response = client.get("/inventory/summary")

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Database service is currently unavailable."
    )


def test_attendance_database_connection_failure(monkeypatch):
    from api.routers import attendance

    monkeypatch.setattr(
        attendance,
        "get_db_connection",
        lambda: None
    )

    response = client.get("/attendance/summary")

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Database service is currently unavailable."
    )
# -------------------------------
# Database Query Failure Tests
# -------------------------------

def test_sales_database_query_failure(monkeypatch):
    from api.routers import sales

    def mock_query_failure(*args, **kwargs):
        raise Exception("Simulated database query failure")

    monkeypatch.setattr(sales, "get_db_connection", mock_query_failure)

    response = client.get("/sales/summary")

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Unable to process the database request."
    )


def test_inventory_database_query_failure(monkeypatch):
    from api.routers import inventory

    def mock_query_failure(*args, **kwargs):
        raise Exception("Simulated database query failure")

    monkeypatch.setattr(inventory, "get_db_connection", mock_query_failure)

    response = client.get("/inventory/summary")

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Unable to process the database request."
    )


def test_attendance_database_query_failure(monkeypatch):
    from api.routers import attendance

    def mock_query_failure(*args, **kwargs):
        raise Exception("Simulated database query failure")

    monkeypatch.setattr(attendance, "get_db_connection", mock_query_failure)

    response = client.get("/attendance/summary")

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Unable to process the database request."
    )
