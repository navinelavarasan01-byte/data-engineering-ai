
import logging
from pathlib import Path

from ingestion.csv_loader import load_csv
from ingestion.excel_loader import load_excel
from ingestion.sql_loader import load_sql_query, load_table

from analysis.data_profiler import profile_dataset
from analysis.data_quality import analyze_data_quality
from analysis.statistical_analysis import analyze_statistics
from analysis.anomaly_detection import detect_anomalies
from analysis.output_manager import save_analysis_outputs

from ai.insight_generator import InsightGenerator
from ai.query_engine import QueryEngine

from powerbi.export_manager import export_powerbi_data


BASE_DIR = Path(__file__).resolve().parent

# Ensure the log directory exists
(BASE_DIR / "logs").mkdir(
    parents=True,
    exist_ok=True
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(BASE_DIR / "logs" / "agent.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class AIDataAnalystAgent:

    def __init__(self, enable_ai=True):

        self.enable_ai = enable_ai

        self.insight_generator = InsightGenerator(
            enable_ai=enable_ai
        )

        # Interactive question-answering engine
        self.query_engine = QueryEngine()

    # ==========================================
    # STEP 1: DATA INGESTION
    # ==========================================

    def load_dataset(
        self,
        source,
        file_path=None,
        query=None,
        table_name=None,
        sheet_name=0
    ):

        source = source.lower()

        if source == "csv":

            if not file_path:
                raise ValueError("CSV file path is required.")

            path = Path(file_path)

            if not path.is_absolute():
                path = BASE_DIR / path

            return load_csv(str(path))

        elif source == "excel":

            if not file_path:
                raise ValueError("Excel file path is required.")

            path = Path(file_path)

            if not path.is_absolute():
                path = BASE_DIR / path

            return load_excel(
                str(path),
                sheet_name=sheet_name
            )

        elif source == "sql_query":

            if not query:
                raise ValueError("SQL SELECT query is required.")

            return load_sql_query(query)

        elif source == "sql_table":

            if not table_name:
                raise ValueError("SQL table name is required.")

            return load_table(table_name)

        else:

            raise ValueError(
                "Unsupported source. Use csv, excel, sql_query, or sql_table."
            )

    # ==========================================
    # STEP 2: DATA ANALYSIS
    # ==========================================

    def analyze(
        self,
        df,
        source="unknown",
        dataset_name="unknown"
    ):

        if df.empty:
            raise ValueError("The supplied dataset is empty.")

        logger.info(
            "Starting analysis | Rows: %d | Columns: %d",
            len(df),
            len(df.columns)
        )

        # Run core analysis modules
        profile = profile_dataset(df)

        quality = analyze_data_quality(df)

        statistics = analyze_statistics(df)

        # Run anomaly detection
        try:

            anomalies = detect_anomalies(df)

        except ValueError as error:

            logger.warning(
                "Anomaly detection skipped: %s",
                error
            )

            anomalies = {
                "total_records": len(df),
                "analyzed_records": 0,
                "skipped_records": len(df),
                "anomaly_count": 0,
                "normal_count": 0,
                "detection_status": "SKIPPED",
                "skip_reason": str(error),
                "results": df.assign(
                    anomaly_status="NOT_ANALYZED"
                ),
            }

        # Generate verified reports and intelligence
        result = self.insight_generator.generate_insights(
            df,
            profile,
            quality,
            statistics,
            anomalies
        )

        # Save outputs and update analysis history
        output_dir = save_analysis_outputs(
            result=result,
            anomaly_results=result["anomaly_results"],
            base_dir=BASE_DIR,
            source=source,
            dataset_name=dataset_name
        )

        result["output_directory"] = str(output_dir)

        logger.info(
            "Analysis outputs saved to: %s",
            output_dir
        )

        # Export analysis results for Power BI
        powerbi_dir = export_powerbi_data(
            df=df,
            findings=result["verified_findings"],
            intelligence=result["intelligence"],
            anomaly_results=result["anomaly_results"],
            output_dir=output_dir
        )

        result["powerbi_directory"] = str(powerbi_dir)

        logger.info(
            "Power BI exports saved to: %s",
            powerbi_dir
        )

        logger.info("Dataset analysis completed.")

        return result

    # ==========================================
    # STEP 3: INTERACTIVE DATA QUESTION ANSWERING
    # ==========================================

    def ask_question(self, df, question):

        logger.info(
            "Processing user question: %s",
            question
        )

        result = self.query_engine.answer_question(
            df,
            question
        )

        if result["success"]:

            logger.info(
                "Question answered successfully."
            )

        else:

            logger.warning(
                "Question could not be answered: %s",
                result["answer"]
            )

        return result

    # ==========================================
    # STEP 4: MAIN AGENT EXECUTION
    # ==========================================

    def run(
        self,
        source,
        file_path=None,
        query=None,
        table_name=None,
        sheet_name=0
    ):

        logger.info("AI Data Analyst Agent started.")

        source = source.lower()

        # Load dataset
        df = self.load_dataset(
            source=source,
            file_path=file_path,
            query=query,
            table_name=table_name,
            sheet_name=sheet_name
        )

        # Identify dataset name
        if source in ("csv", "excel"):

            dataset_name = Path(file_path).name

        elif source == "sql_table":

            dataset_name = table_name

        elif source == "sql_query":

            dataset_name = "custom_sql_query"

        else:

            dataset_name = "unknown"

        # Run analysis
        result = self.analyze(
            df,
            source=source,
            dataset_name=dataset_name
        )

        return result


# ==========================================
# STEP 5: DIRECT EXECUTION
# ==========================================

if __name__ == "__main__":

    agent = AIDataAnalystAgent(
        enable_ai=False
    )

    result = agent.run(
        source="csv",
        file_path="test_data/quality_test.csv"
    )

    print("\n========== VERIFIED ANALYSIS REPORT ==========")

    print(result["verified_report"])

    print("\n========== OUTPUT DIRECTORY ==========")

    print(result["output_directory"])

    print("\n========== POWER BI DIRECTORY ==========")

    print(result["powerbi_directory"])

    print("\n========== AI INTERPRETATION ==========")

    print(result["ai_interpretation"])
