
def generate_verified_report(findings):

    dataset = findings["dataset"]
    quality = findings["data_quality"]
    statistics = findings["statistics"]
    anomalies = findings["anomaly_detection"]

    report = []

    report.append("AI DATA ANALYST - VERIFIED REPORT")
    report.append("=" * 45)

    # 1. Dataset overview
    report.append("\n1. DATASET OVERVIEW")
    report.append(f"Total rows: {dataset['rows']}")
    report.append(f"Total columns: {dataset['columns']}")
    report.append(
        f"Column names: {', '.join(dataset['column_names'])}"
    )

    # 2. Statistical findings
    report.append("\n2. STATISTICAL FINDINGS")
    report.append(
        f"Numeric columns: {statistics['numeric_columns']}"
    )
    report.append(
        f"Categorical columns: {statistics['categorical_columns']}"
    )

    for column, values in statistics["numerical_summary"].items():
        report.append(f"\n{column.upper()}")

        for metric, value in values.items():
            report.append(f"  {metric}: {value}")

    # 3. Data quality
    report.append("\n3. DATA QUALITY")
    report.append(f"Missing values: {quality['missing_values']}")
    report.append(f"Duplicate rows: {quality['duplicate_rows']}")
    report.append(f"Total issues: {quality['total_issues']}")
    report.append(f"Quality status: {quality['quality_status']}")

    # 4. Correlation analysis
    report.append("\n4. CORRELATION ANALYSIS")

    for column, correlations in statistics["correlation"].items():
        for other_column, value in correlations.items():
            if column < other_column:
                report.append(
                    f"{column} vs {other_column}: {value}"
                )

    if anomalies["status"] == "COMPLETED":

        report.append("\nCorrelation without detected anomalies:")

        for column, correlations in findings[
            "correlation_without_anomalies"
        ].items():
            for other_column, value in correlations.items():
                if column < other_column:
                    report.append(
                        f"{column} vs {other_column}: {value}"
                    )

    else:
        report.append(
            "\nCorrelation without detected anomalies: NOT AVAILABLE"
        )

    # 5. Anomaly detection
    report.append("\n5. ANOMALY DETECTION")
    report.append(f"Detection status: {anomalies['status']}")
    report.append(f"Total records: {anomalies['total_records']}")
    report.append(f"Analyzed records: {anomalies['analyzed_records']}")
    report.append(f"Skipped records: {anomalies['skipped_records']}")

    if anomalies["status"] == "COMPLETED":

        report.append(
            f"Anomalies detected: {anomalies['anomaly_count']}"
        )
        report.append(
            f"Normal records: {anomalies['normal_count']}"
        )

        for anomaly in anomalies["anomalies"]:
            report.append(f"Anomaly record: {anomaly}")

    else:
        report.append(
            f"Skip reason: {anomalies['skip_reason']}"
        )
        report.append(
            "Anomaly results: NOT AVAILABLE"
        )

    report.append("\n" + "=" * 45)
    report.append("END OF VERIFIED REPORT")

    return "\n".join(report)
