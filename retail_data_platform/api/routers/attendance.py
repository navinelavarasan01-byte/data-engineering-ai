from fastapi import APIRouter

from config.database import get_db_connection
from config.logger import get_logger
from api.schemas.attendance import AttendanceSummaryResponse
from api.services.exceptions import (
    DatabaseConnectionError,
    DatabaseQueryError
)

router = APIRouter(
    prefix="/attendance",
    tags=["Attendance Analytics"]
)

logger = get_logger("ATTENDANCE_API")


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
        logger.exception("Attendance database query failed")
        raise DatabaseQueryError()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


@router.get("/summary", response_model=AttendanceSummaryResponse)
def get_attendance_summary():
    query = """
        SELECT
            COUNT(*) AS total_attendance_records,

            SUM(
                CASE WHEN attendance_status = 'Present'
                THEN 1 ELSE 0 END
            ) AS total_present,

            SUM(
                CASE WHEN attendance_status = 'Absent'
                THEN 1 ELSE 0 END
            ) AS total_absent,

            SUM(
                CASE WHEN attendance_status = 'Leave'
                THEN 1 ELSE 0 END
            ) AS total_leave,

            SUM(
                CASE WHEN attendance_status = 'Holiday'
                THEN 1 ELSE 0 END
            ) AS total_holiday,

            ROUND(
                100.0 * SUM(
                    CASE WHEN attendance_status = 'Present'
                    THEN 1 ELSE 0 END
                ) / NULLIF(COUNT(*), 0),
                2
            ) AS attendance_percentage,

            SUM(working_hours) AS total_working_hours,
            SUM(overtime_hours) AS total_overtime_hours

        FROM fact_attendance
    """

    results = execute_query(query)

    return {
        "status": "success",
        "data": results[0]
    }


@router.get("/employees")
def get_employee_attendance():
    query = """
        SELECT
            e.employee_id,
            e.employee_name,
            e.department,
            e.job_role,
            COUNT(*) AS total_attendance_records,

            SUM(CASE WHEN f.attendance_status = 'Present'
                THEN 1 ELSE 0 END) AS present_days,

            SUM(CASE WHEN f.attendance_status = 'Absent'
                THEN 1 ELSE 0 END) AS absent_days,

            SUM(CASE WHEN f.attendance_status = 'Leave'
                THEN 1 ELSE 0 END) AS leave_days,

            SUM(f.working_hours) AS total_working_hours

        FROM fact_attendance f
        JOIN dim_employee e
            ON f.employee_key = e.employee_key

        GROUP BY
            e.employee_id,
            e.employee_name,
            e.department,
            e.job_role

        ORDER BY present_days DESC
    """

    results = execute_query(query)

    return {
        "status": "success",
        "total_employees": len(results),
        "data": results
    }


@router.get("/stores")
def get_store_attendance():
    query = """
        SELECT
            s.store_id,
            s.store_name,
            s.city,
            COUNT(*) AS total_attendance_records,

            SUM(CASE WHEN f.attendance_status = 'Present'
                THEN 1 ELSE 0 END) AS present_count,

            SUM(CASE WHEN f.attendance_status = 'Absent'
                THEN 1 ELSE 0 END) AS absent_count,

            SUM(CASE WHEN f.attendance_status = 'Leave'
                THEN 1 ELSE 0 END) AS leave_count,

            SUM(f.working_hours) AS total_working_hours

        FROM fact_attendance f
        JOIN dim_store s
            ON f.store_key = s.store_key

        GROUP BY
            s.store_id,
            s.store_name,
            s.city

        ORDER BY present_count DESC
    """

    results = execute_query(query)

    return {
        "status": "success",
        "total_stores": len(results),
        "data": results
    }


@router.get("/hours")
def get_employee_working_hours():
    query = """
        SELECT
            e.employee_id,
            e.employee_name,
            SUM(f.working_hours) AS total_working_hours,
            ROUND(AVG(f.working_hours), 2) AS average_working_hours,
            SUM(f.overtime_hours) AS total_overtime_hours

        FROM fact_attendance f
        JOIN dim_employee e
            ON f.employee_key = e.employee_key

        WHERE f.attendance_status = 'Present'

        GROUP BY
            e.employee_id,
            e.employee_name

        ORDER BY total_working_hours DESC
    """

    results = execute_query(query)

    return {
        "status": "success",
        "total_employees": len(results),
        "data": results
    }


@router.get("/overtime")
def get_employee_overtime():
    query = """
        SELECT
            e.employee_id,
            e.employee_name,
            e.department,
            SUM(f.overtime_hours) AS total_overtime_hours,
            SUM(f.working_hours) AS total_working_hours

        FROM fact_attendance f
        JOIN dim_employee e
            ON f.employee_key = e.employee_key

        WHERE f.attendance_status = 'Present'

        GROUP BY
            e.employee_id,
            e.employee_name,
            e.department

        HAVING SUM(f.overtime_hours) > 0

        ORDER BY total_overtime_hours DESC
    """

    results = execute_query(query)

    return {
        "status": "success",
        "total_employees": len(results),
        "data": results
    }
