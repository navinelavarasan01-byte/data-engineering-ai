
import logging
import re

import pandas as pd
from sqlalchemy import create_engine, text

from config import get_mysql_url

logger = logging.getLogger(__name__)

engine = create_engine(
    get_mysql_url(),
    pool_pre_ping=True,
)


def load_sql_query(query: str, params=None) -> pd.DataFrame:
    """
    Execute a read-only SELECT query and return a DataFrame.
    """

    normalized_query = query.strip().lower()

    if not normalized_query.startswith("select"):
        raise ValueError("Only SELECT queries are permitted.")

    if ";" in query.rstrip().rstrip(";"):
        raise ValueError("Multiple SQL statements are not permitted.")

    try:
        with engine.connect() as connection:

            result = connection.execute(
                text(query),
                params or {},
            )

            rows = result.fetchall()
            columns = result.keys()

            df = pd.DataFrame(
                rows,
                columns=columns,
            )

        logger.info(
            "SQL query successful | Rows: %d | Columns: %d",
            len(df),
            len(df.columns),
        )

        return df

    except Exception:
        logger.exception("MySQL query failed")
        raise


def load_table(table_name: str) -> pd.DataFrame:
    """
    Load a table using a validated table name.
    """

    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", table_name):
        raise ValueError("Invalid table name.")

    query = f"SELECT * FROM `{table_name}`"

    return load_sql_query(query)
