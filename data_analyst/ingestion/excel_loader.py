
import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


def load_excel(file_path: str, sheet_name=0) -> pd.DataFrame:
    """
    Load an Excel worksheet into a pandas DataFrame.

    Args:
        file_path: Path to the Excel file.
        sheet_name: Worksheet name or index. Defaults to first sheet.

    Returns:
        pandas DataFrame.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Excel file not found: {file_path}")

    if not path.is_file():
        raise ValueError(f"Path is not a file: {file_path}")

    if path.suffix.lower() not in (".xlsx", ".xls"):
        raise ValueError(f"Expected an Excel file: {file_path}")

    try:
        df = pd.read_excel(path, sheet_name=sheet_name)

        logger.info(
            "Successfully loaded Excel: %s | Rows: %d | Columns: %d",
            file_path,
            len(df),
            len(df.columns),
        )

        return df

    except ImportError as exc:
        raise RuntimeError(
            "Excel engine is missing. Install openpyxl for .xlsx files."
        ) from exc

    except ValueError as exc:
        raise ValueError(f"Unable to read Excel worksheet: {exc}") from exc
