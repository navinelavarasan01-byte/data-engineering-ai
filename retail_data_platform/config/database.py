import mysql.connector
from mysql.connector import Error

from config.settings import (
    DB_HOST,
    DB_PORT,
    DB_NAME,
    DB_USER,
    DB_PASSWORD
)
from config.logger import get_logger

logger = get_logger("DATABASE")


def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )

        if connection.is_connected():
            logger.info("MySQL database connection successful")
            return connection

    except Error as error:
        logger.error("MySQL connection failed: %s", error)
        raise
