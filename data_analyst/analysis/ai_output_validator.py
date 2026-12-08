
import logging
import re
from decimal import Decimal, InvalidOperation

import pandas as pd


logger = logging.getLogger(__name__)


class AIOutputValidator:

    REQUIRED_SECTIONS = [
        "Possible Explanations",
        "Limitations",
        "Suggested Further Investigation"
    ]

    UNSUPPORTED_BUSINESS_TERMS = [
        "fraud",
        "market saturation",
        "inventory management inefficiencies",
        "pricing strategies",
        "pricing irregularities",
        "product categorization bias",
        "customer dissatisfaction",
        "customer behavior",
        "operational failure",
        "revenue loss",
        "profit loss",
        "illegal transactions",
        "suspicious behavior",
        "suspicious activities"
    ]

    NUMBER_WORDS = {
        "zero": 0,
        "one": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5,
        "six": 6,
        "seven": 7,
        "eight": 8,
        "nine": 9,
        "ten": 10
    }

    NUMBER_PATTERN = re.compile(
        r"(?<![\w.])"
        r"[-+]?(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)"
        r"(?:[eE][-+]?\d+)?"
        r"(?:%|x)?"
        r"(?!\w|\.\d)",
        re.IGNORECASE
    )

    def __init__(self):
        pass

    # --------------------------------------------------
    # Numeric evidence helpers
    # --------------------------------------------------

    @staticmethod
    def normalize_number(value):

        if value is None or isinstance(value, bool):
            return None

        try:
            cleaned = str(value).strip()
            cleaned = cleaned.replace(",", "")
            cleaned = cleaned.rstrip("%xX")

            number = Decimal(cleaned)

            if not number.is_finite():
                return None

            return number.normalize()

        except (InvalidOperation, ValueError, TypeError):
            return None

    def extract_numbers(self, text):

        if not isinstance(text, str):
            text = str(text)

        numbers = set()

        for match in self.NUMBER_PATTERN.findall(text):

            normalized = self.normalize_number(match)

            if normalized is not None:
                numbers.add(normalized)

        return numbers

    def collect_evidence_numbers(self, value, supported_numbers):

        if value is None or isinstance(value, bool):
            return

        if isinstance(value, dict):

            for nested_value in value.values():
                self.collect_evidence_numbers(
                    nested_value,
                    supported_numbers
                )

            return

        if isinstance(value, (list, tuple, set)):

            for nested_value in value:
                self.collect_evidence_numbers(
                    nested_value,
                    supported_numbers
                )

            return

        if isinstance(value, str):

            supported_numbers.update(
                self.extract_numbers(value)
            )

            return

        normalized = self.normalize_number(value)

        if normalized is not None:
            supported_numbers.add(normalized)

    # --------------------------------------------------
    # Text helpers
    # --------------------------------------------------

    @staticmethod
    def split_sentences(response):

        return re.split(
            r"(?<=[.!?])\s+(?=[A-Z#])",
            response
        )

    @staticmethod
    def column_is_mentioned(text, column):

        column = str(column).lower()
        text = text.lower()

        escaped = re.escape(column)

        pattern = (
            r"(?<!\w)"
            + escaped
            + r"s?"
            + r"(?!\w)"
        )

        return re.search(pattern, text) is not None

    # --------------------------------------------------
    # 1. Structure validation
    # --------------------------------------------------

    def validate_structure(self, response):

        if not isinstance(response, str) or not response.strip():
            return False, "AI response is empty."

        missing_sections = []

        for section in self.REQUIRED_SECTIONS:

            pattern = (
                r"(?im)^\s*(?:#{1,6}\s*)?"
                + re.escape(section)
                + r"\s*:?\s*$"
            )

            if not re.search(pattern, response):
                missing_sections.append(section)

        if missing_sections:

            return (
                False,
                "Missing sections: " + ", ".join(missing_sections)
            )

        return True, "All required sections are present."

    # --------------------------------------------------
    # 2. Unsupported business claims
    # --------------------------------------------------

    def check_unsupported_business_claims(self, response):

        text = response.lower()
        detected_claims = []

        for term in self.UNSUPPORTED_BUSINESS_TERMS:

            if term.lower() in text:
                detected_claims.append(term)

        if detected_claims:

            return (
                False,
                "Potentially unsupported business claims: "
                + ", ".join(sorted(set(detected_claims)))
            )

        return True, "No configured unsupported business terms detected."

    # --------------------------------------------------
    # 3. Numeric claim validation
    # --------------------------------------------------

    def check_numeric_claims(
        self,
        response,
        intelligence,
        df=None,
        evidence_context=None
    ):

        supported_numbers = set()

        self.collect_evidence_numbers(
            intelligence,
            supported_numbers
        )

        if evidence_context is not None:

            self.collect_evidence_numbers(
                evidence_context,
                supported_numbers
            )

        if isinstance(df, pd.DataFrame):

            numeric_df = df.select_dtypes(include="number")

            for column in numeric_df.columns:

                for value in numeric_df[column].dropna().tolist():

                    normalized = self.normalize_number(value)

                    if normalized is not None:
                        supported_numbers.add(normalized)

        cleaned_response = re.sub(
            r"(?m)^\s*(?:#{1,6}\s*)?\d+[.)]\s+",
            "",
            response
        )

        ai_numbers = self.extract_numbers(cleaned_response)

        unsupported_numbers = sorted(
            number
            for number in ai_numbers
            if number not in supported_numbers
        )

        if unsupported_numbers:

            return (
                False,
                "Potentially unsupported numerical claims: "
                + ", ".join(
                    str(number)
                    for number in unsupported_numbers
                )
            )

        return (
            True,
            "All numerical claims match available verified evidence."
        )

    # --------------------------------------------------
    # 4. Contradiction validation
    # --------------------------------------------------

    def check_direct_contradictions(
        self,
        response,
        intelligence,
        evidence_context=None
    ):

        text = response.lower()
        detected = []

        # Read actual anomaly detection evidence.
        anomaly_evidence = {}

        if isinstance(evidence_context, dict):
            anomaly_evidence = evidence_context.get(
                "anomaly_evidence", {}
            )

        anomaly_status = str(
            anomaly_evidence.get("status", "UNKNOWN")
        ).upper()

        anomaly_count = anomaly_evidence.get("anomaly_count")

        # Check anomaly claims only when detection completed.
        if anomaly_status == "COMPLETED" and anomaly_count is not None:

            try:
                anomaly_count = int(anomaly_count)
            except (ValueError, TypeError):
                anomaly_count = None

            if anomaly_count is not None:

                no_anomaly_patterns = [
                    r"\bno anomalies\b",
                    r"\bzero anomalies\b",
                    r"\bno anomaly was detected\b",
                    r"\bno anomalies were detected\b",
                    r"\bthere were no anomalies\b"
                ]

                anomaly_found_patterns = [
                    r"\banomalies were detected\b",
                    r"\banomaly was detected\b",
                    r"\banomaly was found\b",
                    r"\banomalies were found\b",
                    r"\bdetected anomalies\b",
                    r"\bidentified anomalies\b",
                    r"\bfound anomalies\b"
                ]

                if anomaly_count > 0:

                    if any(
                        re.search(pattern, text)
                        for pattern in no_anomaly_patterns
                    ):
                        detected.append(
                            "AI claims no anomalies, but Python detected anomalies."
                        )

                elif anomaly_count == 0:

                    if any(
                        re.search(pattern, text)
                        for pattern in anomaly_found_patterns
                    ):
                        detected.append(
                            "AI claims anomalies were detected, but Python detected none."
                        )

        # Do not infer anomaly results from intelligence categories.
        # SKIPPED and NOT_ANALYZED must not be treated as zero anomalies.

        # Check other configured contradictions.
        contradiction_patterns = [
            r"\bno duplicates\b",
            r"\bno missing values\b",
            r"\bno outliers\b",
            r"\bzero duplicates\b"
        ]

        insights = intelligence.get("insights", [])

        categories = {
            str(insight.get("category", "")).upper()
            for insight in insights
        }

        if "DATA_QUALITY" in categories:

            for pattern in contradiction_patterns[:2]:

                if re.search(pattern, text):
                    detected.append(
                        "Possible data-quality contradiction"
                    )
                    break

        if "OUTLIER" in categories:

            if re.search(
                r"\bno outliers\b|\bno extreme values\b",
                text
            ):
                detected.append(
                    "Possible outlier contradiction"
                )

        if "CORRELATION" in categories:

            if re.search(
                r"\bno correlation\b|\bzero correlation\b",
                text
            ):
                detected.append(
                    "Possible correlation contradiction"
                )

        if detected:

            return (
                False,
                "; ".join(sorted(set(detected)))
            )

        return True, "No configured direct contradictions detected."

    # --------------------------------------------------
    # 5. Dataset context validation
    # --------------------------------------------------

    def check_dataset_context(self, response, df):

        if df is None:
            return True, "Dataset context was not supplied."

        text = response.lower()
        detected = []

        row_count = len(df)
        column_count = len(df.columns)

        number_pattern = (
            r"\b("
            + "|".join(self.NUMBER_WORDS.keys())
            + r"|\d+"
            + r")\b"
        )

        def extract_number(value):

            value = value.lower()

            if value in self.NUMBER_WORDS:
                return self.NUMBER_WORDS[value]

            if value.isdigit():
                return int(value)

            return None

        row_patterns = [
            rf"{number_pattern}\s+rows?\b",
            rf"{number_pattern}\s+records?\b",
            rf"dataset contains only\s+{number_pattern}\b"
        ]

        for pattern in row_patterns:

            for match in re.finditer(pattern, text):

                claimed_count = extract_number(match.group(1))

                if (
                    claimed_count is not None
                    and claimed_count != row_count
                ):

                    detected.append(
                        f"Incorrect dataset row count: "
                        f"claimed {claimed_count}, actual {row_count}"
                    )

        column_patterns = [
            rf"{number_pattern}\s+columns?\b",
            rf"contains only\s+{number_pattern}\s+columns?\b"
        ]

        for pattern in column_patterns:

            for match in re.finditer(pattern, text):

                claimed_count = extract_number(match.group(1))

                if (
                    claimed_count is not None
                    and claimed_count != column_count
                ):

                    detected.append(
                        f"Incorrect dataset column count: "
                        f"claimed {claimed_count}, actual {column_count}"
                    )

        categorical_columns = [
            column
            for column in df.columns
            if (
                not pd.api.types.is_numeric_dtype(df[column])
                and not pd.api.types.is_datetime64_any_dtype(df[column])
            )
        ]

        numeric_columns = [
            column
            for column in df.columns
            if pd.api.types.is_numeric_dtype(df[column])
        ]

        if categorical_columns and re.search(
            r"\bno categorical columns?\b|\bno categories\b",
            text
        ):

            detected.append(
                "AI claims no categorical columns, "
                "but categorical columns exist."
            )

        if numeric_columns and re.search(
            r"\bno numerical columns?\b|\bno numeric columns?\b",
            text
        ):

            detected.append(
                "AI claims no numerical columns, "
                "but numerical columns exist."
            )

        actual_columns = {
            str(column).lower()
            for column in df.columns
        }

        quoted_columns = re.findall(
            r"""['"]([a-zA-Z_][a-zA-Z0-9_]*)['"]""",
            response
        )

        for column in quoted_columns:

            if column.lower() not in actual_columns:

                detected.append(
                    f"Unknown column referenced: {column}"
                )

        if detected:

            return (
                False,
                "; ".join(sorted(set(detected)))
            )

        return True, (
            f"Dataset context checks passed | "
            f"Rows: {row_count} | "
            f"Columns: {column_count}"
        )

    # --------------------------------------------------
    # 6. Response completeness
    # --------------------------------------------------

    def check_response_completeness(self, response):

        if not isinstance(response, str) or not response.strip():
            return False, "AI response is empty."

        text = response.strip()

        if re.search(r"(?m)^\s*\d+[.)]?\s*$", text):
            return False, "AI response appears incomplete."

        if text.endswith((",", ":", "-", "—")):
            return False, "AI response may end mid-sentence."

        section_pattern = (
            r"(?im)^\s*(?:#{1,6}\s*)?"
            r"Suggested Further Investigation\s*:?\s*$"
        )

        match = re.search(section_pattern, text)

        if not match:
            return False, "Final required section is missing."

        remaining_text = text[match.end():].strip()

        if not remaining_text:
            return False, "Final section contains no content."

        return True, "Response appears structurally complete."

    # --------------------------------------------------
    # 7. Semantic evidence validation
    # --------------------------------------------------

    def check_semantic_evidence(
        self,
        response,
        evidence_context
    ):

        if not isinstance(evidence_context, dict):

            return (
                True,
                "Semantic evidence context was not supplied."
            )

        detected = []

        statistics = evidence_context.get(
            "statistical_evidence", {}
        )

        numerical_summary = statistics.get(
            "numerical_summary", {}
        )

        correlation = statistics.get("correlation", {})

        sentences = self.split_sentences(response)

        # Check 1: Statistical value-to-column associations

        metric_fields = {
            "mean": ("mean", r"\bmean\b"),
            "median": ("median", r"\bmedian\b"),
            "std_dev": (
                "std_dev",
                r"\bstandard\s+deviation\b|\bstd\.?\s*dev\b"
            ),
            "minimum": ("minimum", r"\bminimum\b|\bmin\b"),
            "maximum": ("maximum", r"\bmaximum\b|\bmax\b")
        }

        for sentence in sentences:

            sentence_numbers = self.extract_numbers(sentence)

            for column, summary in numerical_summary.items():

                if not self.column_is_mentioned(sentence, column):
                    continue

                for field, (evidence_field, pattern) in metric_fields.items():

                    if not re.search(pattern, sentence, re.IGNORECASE):
                        continue

                    expected_value = summary.get(evidence_field)

                    if expected_value is None:
                        continue

                    expected_number = self.normalize_number(
                        expected_value
                    )

                    if (
                        expected_number is not None
                        and expected_number not in sentence_numbers
                    ):

                        detected.append(
                            f"Statistical value mismatch for "
                            f"'{column}' ({field}). "
                            f"Expected {expected_number}."
                        )

        # Check 2: Median interpretation must be statistically correct

        misleading_median_patterns = [
            r"\bmajority\b.{0,100}\b(?:fall|lie|remain|are|stay)\b"
            r".{0,60}\b(?:within|inside)\b.{0,40}"
            r"\b(?:range|interval|band)\b",

            r"\bmost\s+(?:of\s+the\s+)?"
            r"(?:values|observations|records|prices|quantities)\b"
            r".{0,100}\b(?:fall|lie|remain|are|stay)\b"
            r".{0,60}\b(?:within|inside)\b.{0,40}"
            r"\b(?:range|interval|band)\b",

            r"\bmedian\b.{0,120}\bmajority\b.{0,80}"
            r"\b(?:range|interval|band)\b",

            r"\bmedian\b.{0,100}"
            r"\b(?:represents|indicates|shows|means)\b"
            r".{0,60}\bmajority\b"
        ]

        for sentence in sentences:

            if not re.search(r"\bmedian\b", sentence, re.I):
                continue

            for pattern in misleading_median_patterns:

                if re.search(pattern, sentence, re.I | re.S):

                    detected.append(
                        "Median is incorrectly interpreted as a range "
                        "containing the majority of observations."
                    )
                    break

        # Check 3: Skewness claims must have explicit evidence

        for sentence in sentences:

            if not re.search(
                r"\bskewness\b|\bskewed\b",
                sentence,
                re.I
            ):
                continue

            mentioned_columns = [
                column
                for column in numerical_summary
                if self.column_is_mentioned(sentence, column)
            ]

            if not mentioned_columns:
                continue

            for column in mentioned_columns:

                structured_skewness = numerical_summary[
                    column
                ].get("skewness")

                if structured_skewness is not None:

                    expected = self.normalize_number(
                        structured_skewness
                    )

                    if (
                        expected is not None
                        and expected not in self.extract_numbers(sentence)
                    ):

                        detected.append(
                            f"Skewness value mismatch for '{column}'. "
                            f"Expected {expected}."
                        )

                else:

                    intelligence = evidence_context.get(
                        "python_intelligence", {}
                    )

                    matching_evidence = []

                    for insight in intelligence.get("insights", []):

                        insight_text = str(insight).lower()

                        if (
                            "skew" in insight_text
                            and self.column_is_mentioned(
                                insight_text, column
                            )
                        ):
                            matching_evidence.append(insight_text)

                    if not matching_evidence:

                        detected.append(
                            f"Unsupported skewness claim for '{column}'."
                        )

                    else:

                        ai_numbers = self.extract_numbers(sentence)

                        evidence_numbers = set()

                        for item in matching_evidence:
                            evidence_numbers.update(
                                self.extract_numbers(item)
                            )

                        if not ai_numbers.intersection(evidence_numbers):

                            detected.append(
                                f"Skewness value for '{column}' "
                                "does not match its Python intelligence evidence."
                            )

        # Check 4: Correlation direction must match evidence

        for first_column, row in correlation.items():

            if not isinstance(row, dict):
                continue

            for second_column, correlation_value in row.items():

                if first_column == second_column:
                    continue

                if second_column not in correlation:
                    continue

                value = self.normalize_number(correlation_value)

                if value is None:
                    continue

                if str(first_column) > str(second_column):
                    continue

                for sentence in sentences:

                    if not re.search(
                        r"\bcorrelation\b",
                        sentence,
                        re.I
                    ):
                        continue

                    if not (
                        self.column_is_mentioned(sentence, first_column)
                        and self.column_is_mentioned(sentence, second_column)
                    ):
                        continue

                    negative_claim = re.search(
                        r"\bnegative\s+correlation\b",
                        sentence,
                        re.I
                    )

                    positive_claim = re.search(
                        r"\bpositive\s+correlation\b",
                        sentence,
                        re.I
                    )

                    if value > 0 and negative_claim:

                        detected.append(
                            f"Incorrect correlation direction between "
                            f"'{first_column}' and '{second_column}': "
                            "evidence is positive."
                        )

                    elif value < 0 and positive_claim:

                        detected.append(
                            f"Incorrect correlation direction between "
                            f"'{first_column}' and '{second_column}': "
                            "evidence is negative."
                        )

        # Check 5: Covariance must not be confused with correlation

        if "covariance" not in statistics:

            if re.search(r"\bcovariance\b", response, re.I):

                detected.append(
                    "Covariance is claimed, but covariance evidence "
                    "was not supplied."
                )

        # Check 6: Unsupported anomaly causes

        unsupported_cause_patterns = [
            r"\bcaused by (?:a )?(?:system malfunction|system failure|mistake)\b",
            r"\bresult of (?:a )?(?:system malfunction|system failure)\b",
            r"\bdue to (?:a )?(?:system malfunction|system failure)\b",
            r"\bwas likely caused by\b",
            r"\bthe anomaly was caused by\b",
            r"\bthe outlier was caused by\b"
        ]

        for pattern in unsupported_cause_patterns:

            if re.search(pattern, response, re.I):

                detected.append(
                    "AI assigns an unsupported cause to an anomaly."
                )
                break

        # Check 7: Recommendations must respect available columns

        dataset = evidence_context.get("dataset_context", {})

        categorical_columns = dataset.get(
            "categorical_columns", []
        )

        date_columns = dataset.get("date_columns", [])

        recommendation_match = re.search(
            r"(?im)^\s*(?:#{1,6}\s*)?"
            r"Suggested Further Investigation\s*:?\s*$",
            response
        )

        if recommendation_match:

            recommendations = response[recommendation_match.end():]

            if not categorical_columns and re.search(
                r"\b(?:review|investigate|create|add|use|collect)"
                r".{0,60}\b(?:categorical columns|dummy variables|categories)\b",
                recommendations,
                re.I | re.S
            ):

                detected.append(
                    "Recommendation relies on unavailable categorical data."
                )

            if not date_columns and re.search(
                r"\b(?:perform|conduct|analyze|analyse|use|collect)"
                r".{0,60}\b(?:time[- ]series|time[- ]based|date[- ]based) analysis\b",
                recommendations,
                re.I | re.S
            ):

                detected.append(
                    "Recommendation relies on unavailable date or time data."
                )

        if detected:

            return (
                False,
                "; ".join(sorted(set(detected)))
            )

        return (
            True,
            "Configured statistical associations, median interpretation, "
            "correlation direction, unsupported causes and "
            "dataset-aware recommendations passed."
        )

    # --------------------------------------------------
    # Run all validation checks
    # --------------------------------------------------

    def validate(
        self,
        response,
        intelligence,
        df=None,
        evidence_context=None
    ):

        checks = {

            "structure": self.validate_structure(response),

            "completeness": self.check_response_completeness(
                response
            ),

            "business_claims": self.check_unsupported_business_claims(
                response
            ),

            "numeric_claims": self.check_numeric_claims(
                response,
                intelligence,
                df,
                evidence_context
            ),

            "contradictions": self.check_direct_contradictions(
                response,
                intelligence,
                evidence_context
            ),

            "dataset_context": self.check_dataset_context(
                response,
                df
            ),

            "semantic_evidence": self.check_semantic_evidence(
                response,
                evidence_context
            )
        }

        failed_checks = []

        for check_name, result in checks.items():

            passed, message = result

            if not passed:

                failed_checks.append(
                    f"{check_name}: {message}"
                )

        is_valid = len(failed_checks) == 0

        if is_valid:

            logger.info("AI output validation passed.")

            message = "All configured validation checks passed."

        else:

            logger.warning(
                "AI output validation rejected interpretation: %s",
                failed_checks
            )

            message = " | ".join(failed_checks)

        return {

            "is_valid": is_valid,

            "message": message,

            "checks": {

                name: {
                    "passed": result[0],
                    "message": result[1]
                }

                for name, result in checks.items()
            }
        }
