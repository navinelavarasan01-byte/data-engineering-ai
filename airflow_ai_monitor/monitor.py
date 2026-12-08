
import os
import sys
import time
import json
import ssl
import smtplib
import logging
import subprocess

from pathlib import Path
from datetime import datetime, timezone, timedelta
from email.message import EmailMessage

import torch
from dotenv import load_dotenv
from transformers import AutoTokenizer, AutoModelForCausalLM

from airflow.models import DagRun, TaskInstance
from airflow.utils.session import create_session
from airflow.utils.state import State


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path.home() / "airflow"
MONITOR_DIR = BASE_DIR / "monitoring"
LOG_DIR = BASE_DIR / "logs"

STATE_FILE = MONITOR_DIR / "monitor_state.json"

MODEL_NAME = "Qwen/Qwen2.5-0.5B-Instruct"

CHECK_INTERVAL = 30

load_dotenv(MONITOR_DIR / ".env")


# --------------------------------------------------
# LOGGING
# --------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(MONITOR_DIR / "monitor.log"),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger("AirflowMonitor")


print("Airflow monitoring configuration loaded.")

# --------------------------------------------------
# LOAD AI MODEL
# --------------------------------------------------

def load_ai_model():

    logger.info("Loading Qwen AI model...")

    tokenizer = AutoTokenizer.from_pretrained(
        MODEL_NAME,
        local_files_only=True
    )

    model = AutoModelForCausalLM.from_pretrained(
        MODEL_NAME,
        local_files_only=True
    )

    model.eval()

    logger.info("AI model loaded successfully.")

    return tokenizer, model



# --------------------------------------------------
# AI ERROR DIAGNOSIS
# --------------------------------------------------

def diagnose_error(tokenizer, model, error_details, extracted_error=None):
    if extracted_error:
        error_details += (
            "\n\nVERIFIED ERROR INFORMATION FROM PYTHON:\n"
            + json.dumps(extracted_error, indent=4)
        )

    messages = [
        {
            "role": "system",
            "content": (
                "You are a precise Apache Airflow incident analyst. "
                "Your job is to diagnose the specific incident using "
                "only the supplied logs and evidence. "
                "Do not give generic Airflow troubleshooting advice. "
                "Do not assume the scheduler, database, network, or "
                "configuration is faulty unless the logs prove it. "
                "Identify the exact exception and error message. "
                "Identify the failing DAG, task, file, and line number "
                "when available. "
                "Explain the direct cause supported by the traceback. "
                "Distinguish confirmed facts from possibilities. "
                "Provide specific investigation steps and safe fixes. "
                "If the evidence is insufficient, say so explicitly. "
                "Never invent missing details or recommend destructive "
                "actions. "
                "CRITICAL EVIDENCE RULES: "
                "Python-extracted exception type, error message, source "
                "file and line number are verified facts. "
                "Do not treat words inside an error message as proof "
                "that the named system actually failed. "
                "For example, a message saying simulated database failure "
                "does not prove a real database connection failed. "
                "Do not invent credentials, variables, network problems, "
                "database outages or configuration issues. "
                "If the traceback shows an intentional exception raised "
                "in DAG code, identify that as the direct cause. "
                "Clearly label every unconfirmed explanation as a possibility. "
                "When evidence is insufficient, recommend investigation "
                "rather than claiming a root cause. "
                "Use this exact response structure:\n"
                "1. INCIDENT SUMMARY\n"
                "2. EXACT ERROR\n"
                "3. ROOT CAUSE\n"
                "4. LOG EVIDENCE\n"
                "5. RECOMMENDED ACTIONS\n"
                "6. CONFIDENCE LEVEL"
            )
        },
        {
            "role": "user",
            "content": (
                "Diagnose this specific Airflow incident. "
                "Focus on the actual exception, not general Airflow issues.\n\n"
                + error_details
            )
        }
    ]

    prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True
    )

    inputs = tokenizer(
        prompt,
        return_tensors="pt"
    )

    with torch.inference_mode():

        outputs = model.generate(
            **inputs,
            max_new_tokens=350,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id
        )

    response = tokenizer.decode(
        outputs[0][inputs["input_ids"].shape[1]:],
        skip_special_tokens=True
    )

    return response


# --------------------------------------------------
# SEND GMAIL ALERT
# --------------------------------------------------

def send_email_alert(subject, incident_details, diagnosis):

    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_username = os.getenv("SMTP_USERNAME")
    smtp_password = os.getenv("SMTP_PASSWORD")
    alert_email = os.getenv("ALERT_EMAIL")

    required = {
        "SMTP_HOST": smtp_host,
        "SMTP_USERNAME": smtp_username,
        "SMTP_PASSWORD": smtp_password,
        "ALERT_EMAIL": alert_email
    }

    missing = [
        key for key, value in required.items()
        if not value
    ]

    if missing:
        raise ValueError(
            f"Missing email configuration: {', '.join(missing)}"
        )

    msg = EmailMessage()

    msg["Subject"] = subject
    msg["From"] = smtp_username
    msg["To"] = alert_email

    msg.set_content(
        f"""
AIRFLOW MONITORING AGENT ALERT

Time:
{datetime.now(timezone.utc).isoformat()}

INCIDENT DETAILS:
{incident_details}

AI-GENERATED ANALYSIS (NOT INDEPENDENTLY VERIFIED):
{diagnosis}

IMPORTANT SAFETY NOTES:
- Python-extracted error facts are the verified evidence.
- AI recommendations may contain inaccuracies.
- Review recommendations against the actual logs before acting.
- The agent does not automatically repair Airflow.

Regards,
Airflow AI Monitoring Agent
"""
    )

    context = ssl.create_default_context()

    with smtplib.SMTP(
        smtp_host,
        smtp_port,
        timeout=30
    ) as server:

        server.ehlo()
        server.starttls(context=context)
        server.ehlo()

        server.login(
            smtp_username,
            smtp_password
        )

        server.send_message(msg)

    logger.info("Gmail alert sent successfully.")



# --------------------------------------------------
# DETECT RECENT AIRFLOW TASK FAILURES
# --------------------------------------------------

def detect_task_failures():

    incidents = []

    cutoff_time = datetime.now(timezone.utc) - timedelta(hours=24)

    with create_session() as session:

        failed_tasks = (
            session.query(TaskInstance)
            .filter(TaskInstance.state == State.FAILED)
            .filter(TaskInstance.end_date >= cutoff_time)
            .all()
        )

        for task in failed_tasks:

            dag_id = task.dag_id
            task_id = task.task_id
            run_id = task.run_id

            incident_id = f"{dag_id}:{run_id}:{task_id}"

            task_log_dir = (
                LOG_DIR
                / f"dag_id={dag_id}"
                / f"run_id={run_id}"
                / f"task_id={task_id}"
            )

            log_files = sorted(
                task_log_dir.glob("attempt=*.log"),
                key=lambda path: path.stat().st_mtime,
                reverse=True
            )

            log_path = (
                str(log_files[0])
                if log_files
                else None
            )

            incidents.append({
                "incident_id": incident_id,
                "dag_id": dag_id,
                "task_id": task_id,
                "run_id": run_id,
                "log_path": log_path,
                "end_date": (
                    task.end_date.isoformat()
                    if task.end_date
                    else None
                )
            })

    return incidents


# --------------------------------------------------
# READ AIRFLOW TASK LOGS
# --------------------------------------------------

def read_task_log(log_path):

    if not log_path:
        return "No task log file was found."

    try:
        with open(log_path, "r", encoding="utf-8", errors="replace") as file:
            content = file.read()

        if not content.strip():
            return "The task log is empty."

        # Keep the most recent log content
        return content[-12000:]

    except Exception as error:

        logger.exception("Unable to read task log.")

        return f"Log reading failed: {error}"


# --------------------------------------------------
# LOAD PREVIOUSLY PROCESSED INCIDENTS
# --------------------------------------------------

def load_monitor_state():

    if not STATE_FILE.exists():
        return {"processed_incidents": []}

    try:
        with open(STATE_FILE, "r", encoding="utf-8") as file:
            state = json.load(file)

        if not isinstance(state, dict):
            raise ValueError("Invalid monitoring state format")

        if not isinstance(state.get("processed_incidents"), list):
            raise ValueError("Invalid incident history")

        return state

    except (OSError, json.JSONDecodeError, ValueError):

        logger.exception("Unable to load monitoring state.")

        return {"processed_incidents": []}


# --------------------------------------------------
# PYTHON ERROR EXTRACTION
# --------------------------------------------------

def extract_error_details(log_content):

    import re

    error_details = {
        "exception_type": None,
        "error_message": None,
        "source_file": None,
        "line_number": None,
        "traceback": None
    }

    if not log_content:
        return error_details

    lines = log_content.splitlines()

    # Find the last exception reported in the log
    exception_pattern = re.compile(
        r"^([A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception)):\s*(.*)$"
    )

    for index, line in enumerate(lines):

        match = exception_pattern.search(line.strip())

        if match:
            error_details["exception_type"] = match.group(1)
            error_details["error_message"] = match.group(2)

    # Extract the final traceback section
    traceback_start = None

    for index, line in enumerate(lines):
        if "Traceback (most recent call last):" in line:
            traceback_start = index

    if traceback_start is not None:

        error_details["traceback"] = "\n".join(
            lines[traceback_start:]
        )

    # Extract source file and line number from traceback
    if error_details["traceback"]:

        file_matches = re.findall(
            r'File "([^"]+)", line (\d+)',
            error_details["traceback"]
        )

        if file_matches:
            error_details["source_file"] = file_matches[-1][0]
            error_details["line_number"] = int(file_matches[-1][1])

    return error_details


# --------------------------------------------------
# PYTHON INCIDENT CLASSIFICATION
# --------------------------------------------------

def classify_incident(extracted_error, incident=None):

    exception_type = extracted_error.get("exception_type")
    error_message = extracted_error.get("error_message") or ""
    source_file = extracted_error.get("source_file") or ""

    message_lower = error_message.lower()
    file_lower = source_file.lower()

    result = {
        "category": "unclassified_error",
        "confirmed_cause": "An exception was recorded in the Airflow task log.",
        "database_failure_confirmed": False,
        "confidence": "Limited",
        "evidence": []
    }

    if exception_type:
        result["evidence"].append(
            f"Exception type: {exception_type}"
        )

    if error_message:
        result["evidence"].append(
            f"Exception message: {error_message}"
        )

    if source_file:
        result["evidence"].append(
            f"Source file: {source_file}"
        )

    if extracted_error.get("line_number") is not None:
        result["evidence"].append(
            f"Line number: {extracted_error['line_number']}"
        )

    # Recognize the known deliberate monitoring test failure.
    if (
        "monitoring_failure_test.py" in file_lower
        and "simulated database connection failure" in message_lower
        and exception_type == "ValueError"
    ):
        result.update({
            "category": "intentional_test_exception",
            "confirmed_cause": (
                "The monitoring test DAG deliberately raised a "
                "ValueError. The error message alone does not establish "
                "a real database connection failure."
            ),
            "database_failure_confirmed": False,
            "confidence": "High"
        })

    elif exception_type == "TimeoutError":
        result.update({
            "category": "timeout_exception",
            "confirmed_cause": (
                "A TimeoutError was recorded. The underlying reason "
                "for the timeout requires further investigation."
            )
        })

    elif exception_type in ("ConnectionError", "ConnectionRefusedError"):
        result.update({
            "category": "connection_exception",
            "confirmed_cause": (
                "A connection-related exception was recorded. "
                "The affected service and underlying cause are not "
                "yet independently confirmed."
            )
        })

    elif exception_type:
        result.update({
            "category": "application_exception",
            "confirmed_cause": (
                f"The task raised {exception_type}. "
                "Inspect the traceback and source code to establish "
                "the underlying cause."
            )
        })

    return result


# --------------------------------------------------
# VERIFIED ERROR SUMMARY
# --------------------------------------------------

def build_verified_summary(extracted_error):

    exception_type = extracted_error.get("exception_type")
    error_message = extracted_error.get("error_message")
    source_file = extracted_error.get("source_file")
    line_number = extracted_error.get("line_number")

    summary = (
        "VERIFIED INCIDENT FACTS:\n"
        f"Exception: {exception_type or 'Not identified'}\n"
        f"Error message: {error_message or 'Not identified'}\n"
        f"Source file: {source_file or 'Not identified'}\n"
        f"Line number: {line_number or 'Not identified'}\n"
        "\n"
        "These facts were extracted directly from the Airflow log.\n"
        "Do not interpret the error message as proof of an actual "
        "database, network, or credential failure without further evidence."
    )

    return summary


# --------------------------------------------------
# SAVE MONITORING STATE
# --------------------------------------------------

def save_monitor_state(state):

    temporary_file = STATE_FILE.with_suffix(".tmp")

    with open(temporary_file, "w", encoding="utf-8") as file:

        json.dump(state, file, indent=4)

    os.replace(temporary_file, STATE_FILE)

    logger.info("Monitoring state saved.")

# --------------------------------------------------
# CHECK AIRFLOW PROCESSES
# --------------------------------------------------

def check_airflow_processes():

    services = {
    "scheduler": "airflow scheduler",
    "webserver": "airflow-webserver|airflow webserver"
}

    incidents = []

    for service, pattern in services.items():

        result = subprocess.run(
            ["pgrep", "-f", pattern],
            capture_output=True,
            text=True
        )

        if result.returncode == 1:

            incidents.append({
                "incident_id": f"process:{service}:not_running",
                "service": service,
                "details": (
                    f"The Airflow {service} process "
                    "is not currently running."
                )
            })

        elif result.returncode != 0:

            logger.error(
                "Unable to check %s process: %s",
                service,
                result.stderr
            )

    return incidents

# --------------------------------------------------
# MAIN MONITORING LOOP
# --------------------------------------------------

def run_monitor():

    logger.info("Starting Airflow AI Monitoring Agent")

    # Load the AI model only once
    tokenizer, model = load_ai_model()

    state = load_monitor_state()

    processed = set(state["processed_incidents"])

    while True:

        try:

            logger.info("Checking Airflow health...")

            # Detect task failures
            task_incidents = detect_task_failures()

            # Detect stopped Airflow processes
            process_incidents = check_airflow_processes()

            incidents = task_incidents + process_incidents

            # Allow future alerts if a process recovers
            active_process_ids = {
                item["incident_id"]
                for item in process_incidents
            }

            for item in list(processed):

                if item.startswith("process:"):
                    if item not in active_process_ids:
                        processed.remove(item)
                        logger.info(
                            "Airflow process recovered: %s", item
                        )

            for incident in incidents:

                incident_id = incident["incident_id"]

                if incident_id in processed:
                    continue

                logger.warning(
                    "New incident detected: %s", incident_id
                )

                # Collect incident details and verified error evidence
                extracted_error = None

                if "log_path" in incident:

                    log_content = read_task_log(
                        incident["log_path"]
                    )

                    extracted_error = extract_error_details(
                        log_content
                    )

                    # Classify the incident using Python-verified evidence
                    classification = classify_incident(
                        extracted_error, incident
                    )

                    verified_summary = build_verified_summary(
                        extracted_error
                    )

                    classification_summary = (
                        f"Category: {classification['category']}\n"
                        f"Confirmed cause: {classification['confirmed_cause']}\n"
                        f"Database failure confirmed: "
                        f"{classification['database_failure_confirmed']}\n"
                        f"Confidence: {classification['confidence']}\n"
                        f"Evidence: "
                        f"{'; '.join(classification['evidence'])}"
                    )

                    incident_details = (
                        f"DAG: {incident['dag_id']}\n"
                        f"Task: {incident['task_id']}\n"
                        f"Run: {incident['run_id']}\n"
                        f"Log file: {incident['log_path']}\n\n"
                        f"PYTHON-VERIFIED ERROR FACTS:\n"
                        f"{verified_summary}\n\n"
                        f"PYTHON INCIDENT CLASSIFICATION:\n"
                        f"{classification_summary}\n\n"
                        f"ACTUAL TASK LOG:\n{log_content}"
                    )

                    diagnosis_input = log_content

                    subject = (
                        f"Airflow Task Failure: "
                        f"{incident['dag_id']}.{incident['task_id']}"
                    )

                else:

                    incident_details = incident["details"]
                    diagnosis_input = incident_details

                    subject = (
                        f"Airflow Service Alert: "
                        f"{incident['service']}"
                    )

                # Ask AI to diagnose using verified evidence
                diagnosis = diagnose_error(
                    tokenizer,
                    model,
                    diagnosis_input,
                    extracted_error=extracted_error
                )

                logger.info("AI diagnosis completed.")

                # Send Gmail notification
                send_email_alert(
                    subject,
                    incident_details,
                    diagnosis
                )

                # Mark only successfully emailed incidents
                processed.add(incident_id)

                state["processed_incidents"] = sorted(processed)

                save_monitor_state(state)

            logger.info(
                "Monitoring check completed. "
                "Next check in %s seconds.",
                CHECK_INTERVAL
            )

        except Exception:

            logger.exception(
                "An error occurred during monitoring."
            )

        time.sleep(CHECK_INTERVAL)


# --------------------------------------------------
# APPLICATION ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":

    try:
        run_monitor()

    except KeyboardInterrupt:
        logger.info("Monitoring agent stopped by user.")
