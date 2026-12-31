-- ==========================================================
-- RETAIL DATA PLATFORM
-- WAREHOUSE ATTENDANCE ANALYTICS
-- ==========================================================

USE retail_warehouse;


-- 1. OVERALL ATTENDANCE SUMMARY
SELECT
    COUNT(*) AS total_attendance_records,
    SUM(attendance_status = 'Present') AS present_count,
    SUM(attendance_status = 'Absent') AS absent_count,
    SUM(attendance_status = 'Leave') AS leave_count,
    SUM(attendance_status = 'Holiday') AS holiday_count,
    ROUND(
        SUM(attendance_status = 'Present') * 100.0 / COUNT(*),
        2
    ) AS attendance_percentage
FROM fact_attendance;


-- 2. EMPLOYEE ATTENDANCE DETAILS
SELECT
    e.employee_id,
    e.employee_name,
    e.department,
    COUNT(*) AS total_records,
    SUM(f.attendance_status = 'Present') AS present_days,
    SUM(f.attendance_status = 'Absent') AS absent_days,
    SUM(f.attendance_status = 'Leave') AS leave_days,
    ROUND(SUM(f.working_hours), 2) AS total_working_hours
FROM fact_attendance f
JOIN dim_employee e
    ON f.employee_key = e.employee_key
GROUP BY
    e.employee_id,
    e.employee_name,
    e.department
ORDER BY present_days DESC;


-- 3. ATTENDANCE BY STORE
SELECT
    s.store_id,
    s.store_name,
    COUNT(*) AS total_records,
    SUM(f.attendance_status = 'Present') AS present_count,
    SUM(f.attendance_status = 'Absent') AS absent_count,
    SUM(f.attendance_status = 'Leave') AS leave_count,
    ROUND(SUM(f.working_hours), 2) AS total_working_hours
FROM fact_attendance f
JOIN dim_store s
    ON f.store_key = s.store_key
GROUP BY
    s.store_id,
    s.store_name
ORDER BY present_count DESC;


-- 4. EMPLOYEE WORKING HOURS
SELECT
    e.employee_id,
    e.employee_name,
    SUM(f.working_hours) AS total_working_hours,
    AVG(f.working_hours) AS average_working_hours,
    SUM(f.overtime_hours) AS total_overtime_hours
FROM fact_attendance f
JOIN dim_employee e
    ON f.employee_key = e.employee_key
WHERE f.attendance_status = 'Present'
GROUP BY
    e.employee_id,
    e.employee_name
ORDER BY total_working_hours DESC;


-- 5. OVERTIME ANALYSIS
SELECT
    e.employee_id,
    e.employee_name,
    s.store_name,
    SUM(f.overtime_hours) AS total_overtime_hours
FROM fact_attendance f
JOIN dim_employee e
    ON f.employee_key = e.employee_key
JOIN dim_store s
    ON f.store_key = s.store_key
GROUP BY
    e.employee_id,
    e.employee_name,
    s.store_name
HAVING total_overtime_hours > 0
ORDER BY total_overtime_hours DESC;


-- 6. DAILY ATTENDANCE SUMMARY
SELECT
    d.full_date,
    COUNT(*) AS total_employees,
    SUM(f.attendance_status = 'Present') AS present_count,
    SUM(f.attendance_status = 'Absent') AS absent_count,
    SUM(f.attendance_status = 'Leave') AS leave_count,
    ROUND(SUM(f.working_hours), 2) AS total_working_hours,
    ROUND(SUM(f.overtime_hours), 2) AS total_overtime_hours
FROM fact_attendance f
JOIN dim_date d
    ON f.date_key = d.date_key
GROUP BY d.full_date
ORDER BY d.full_date;
