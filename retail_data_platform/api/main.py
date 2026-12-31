
from fastapi import FastAPI
from api.routers import sales, inventory, attendance

app = FastAPI(
    title="Retail Data Engineering Platform",
    description="REST API for Retail Sales, Inventory and Attendance Analytics",
    version="1.0.0"
)

# Register API routers
app.include_router(sales.router)
app.include_router(inventory.router)
app.include_router(attendance.router)


@app.get("/")
def root():
    return {
        "status": "success",
        "message": "Retail Data Engineering Platform API is running",
        "version": "1.0.0"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "Retail Data Engineering Platform API"
    }
