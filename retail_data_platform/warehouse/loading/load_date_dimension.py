from datetime import date, timedelta

from config.database import get_db_connection
from config.logger import get_logger

logger = get_logger("DATE_DIMENSION")


def generate_date_records(start_date, end_date):
    records = []
    current_date = start_date

    while current_date <= end_date:
        date_key = int(current_date.strftime("%Y%m%d"))

        records.append((
            date_key,
            current_date,
            current_date.day,
            current_date.strftime("%A"),
            current_date.isocalendar()[1],
            current_date.month,
            current_date.strftime("%B"),
            (current_date.month - 1) // 3 + 1,
            current_date.year,
            current_date.weekday() >= 5
        ))

        current_date += timedelta(days=1)

    return records


def load_date_dimension():
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        start_date = date(2024, 1, 1)
        end_date = date(2030, 12, 31)

        records = generate_date_records(start_date, end_date)

        query = """
            INSERT INTO dim_date (
                date_key,
                full_date,
                day_number,
                day_name,
                week_number,
                month_number,
                month_name,
                quarter_number,
                year_number,
                is_weekend
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                full_date = VALUES(full_date)
        """

        cursor.executemany(query, records)
        connection.commit()

        logger.info(
            "Date dimension loaded successfully: %s records",
            len(records)
        )

    except Exception:
        connection.rollback()
        logger.exception("Date dimension loading failed")
        raise

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    load_date_dimension()
