
from pydantic import BaseModel, ConfigDict


class InventorySummaryData(BaseModel):
    total_inventory_records: int
    total_opening_stock: int
    total_received: int
    total_sold: int
    total_closing_stock: int

    model_config = ConfigDict(from_attributes=True)


class InventorySummaryResponse(BaseModel):
    status: str
    data: InventorySummaryData
