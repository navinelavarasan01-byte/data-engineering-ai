
import json
import logging
from datetime import datetime, date
from pathlib import Path

import numpy as np
import pandas as pd


logger = logging.getLogger(__name__)


def make_json_safe(value):
    """
    Convert pandas and NumPy values into JSON-compatible values.
    """

    if isinstance(value, dict):
        return {
            str(key): make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [
            make_json_safe(item)
            for item in value
        ]

    if value is pd.NA or value is pd.NaT:
        return None

    if isinstance(value, np.generic):
        value = value.item()

    if isinstance(value, (datetime, date, pd.Timestamp)):
        return value.isoformat()

    if isinstance(value, float) and not np.isfinite(value):
        return None

    return value


def update_analysis_history(output_root, history_entry):
    """
    Add a completed analysis run to the central history file.
    """

    history_path = output_root / "analysis_history.json"

    if history_path.exists():
        with history_path.open("r", encoding="utf-8") as file:
            history = json.load(file)
    else:
        history = []

    if not isinstance(history, list):
        raise ValueError("Analysis history must contain a JSON list.")

    history.append(make_json_safe(history_entry))

    temporary_path = output_root / "analysis_history.tmp"

    with temporary_path.open("w", encoding="utf-8") as file:
        json.dump(
            history,
            file,
            indent=4,
            allow_nan=False
        )

    temporary_path.replace(history_path)

    logger.info(
        "Analysis history updated | Total runs: %d",
        len(history)
    )


def save_analysis_outputs(
    result,
    anomaly_results,
    base_dir,
    source,
    dataset_name
):
    """
    Save analysis outputs and update analysis history.
    """

    output_root = Path(base_dir) / "outputs"

    output_root.mkdir(
        parents=True,
        exist_ok=True
    )

    now = datetime.now()

    timestamp = now.strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    run_id = f"run_{timestamp}"

    run_dir = output_root / run_id

    run_dir.mkdir(
        parents=True,
        exist_ok=False
    )

    try:
        # 1. Save verified report
        report_path = run_dir / "verified_report.txt"

        report_path.write_text(
            result["verified_report"],
            encoding="utf-8"
        )

        # 2. Save verified findings
        findings_path = run_dir / "verified_findings.json"

        with findings_path.open("w", encoding="utf-8") as file:
            json.dump(
                make_json_safe(result["verified_findings"]),
                file,
                indent=4,
                allow_nan=False
            )

        # 3. Save Python intelligence
        intelligence_path = run_dir / "intelligence_report.json"

        with intelligence_path.open("w", encoding="utf-8") as file:
            json.dump(
                make_json_safe(result["intelligence"]),
                file,
                indent=4,
                allow_nan=False
            )

        # 4. Save anomaly results
        anomaly_path = run_dir / "anomaly_results.csv"

        anomaly_results.to_csv(
            anomaly_path,
            index=False
        )

        # 5. Save optional AI interpretation
        ai_interpretation = result.get(
            "ai_interpretation"
        )

        if ai_interpretation:
            ai_path = run_dir / "ai_interpretation.txt"

            ai_path.write_text(
                ai_interpretation,
                encoding="utf-8"
            )

        # 6. Build history record
        findings = result["verified_findings"]
        anomaly = findings["anomaly_detection"]

        history_entry = {
            "run_id": run_id,
            "timestamp": now.isoformat(timespec="seconds"),
            "dataset_name": str(dataset_name),
            "source": str(source),
            "total_rows": findings["dataset"]["rows"],
            "total_columns": findings["dataset"]["columns"],
            "anomaly_status": anomaly["status"],
            "anomalies_detected": anomaly["anomaly_count"],
            "total_insights": result["intelligence"]["total_insights"],
            "output_directory": str(run_dir),
        }

        # 7. Update central history
        update_analysis_history(
            output_root,
            history_entry
        )

        logger.info(
            "Analysis outputs saved successfully: %s",
            run_dir
        )

        return run_dir

    except Exception:
        logger.exception(
            "Failed to save analysis outputs."
        )
        raise
