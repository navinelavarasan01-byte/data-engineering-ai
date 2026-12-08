
import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


def load_csv(file_path: str) -> pd.DataFrame:
    """
    Load a CSV file into a pandas DataFrame.

    Args:
        file_path: Path to the CSV file.

    Returns:
        pandas DataFrame.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {file_path}")

    if not path.is_file():
        raise ValueError(f"Path is not a file: {file_path}")

    if path.suffix.lower() != ".csv":
        raise ValueError(f"Expected a CSV file: {file_path}")

    try:
        try:
            df = pd.read_csv(path, encoding="utf-8")
        except UnicodeDecodeError:
            df = pd.read_csv(path, encoding="latin-1")

        if df.empty:
            logger.warning("CSV file contains no data: %s", file_path)
        else:
            logger.info(
                "Successfully loaded CSV: %s | Rows: %d | Columns: %d",
                file_path,
                len(df),
                len(df.columns),
            )

        return df

    except pd.errors.EmptyDataError as exc:
        raise ValueError("CSV file is empty or contains no readable data.") from exc

    except pd.errors.ParserError as exc:
        raise ValueError(f"Invalid CSV format: {exc}") from exc
