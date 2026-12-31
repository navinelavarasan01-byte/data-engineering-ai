
from pydantic import BaseModel, ConfigDict


class AttendanceSummaryData(BaseModel):
    total_attendance_records: int
    total_present: int
    total_absent: int
    total_leave: int
    total_holiday: int
    attendance_percentage: float
    total_working_hours: float
    total_overtime_hours: float

    model_config = ConfigDict(from_attributes=True)


class AttendanceSummaryResponse(BaseModel):
    status: str
    data: AttendanceSummaryData
