
from decimal import Decimal
from pydantic import BaseModel, ConfigDict


class SalesSummaryData(BaseModel):
    total_transactions: int
    total_quantity_sold: int
    total_revenue: Decimal
    average_sales_line_value: Decimal

    model_config = ConfigDict(from_attributes=True)


class SalesSummaryResponse(BaseModel):
    status: str
    data: SalesSummaryData
