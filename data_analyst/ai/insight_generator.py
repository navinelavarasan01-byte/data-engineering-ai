
import json
import logging

from ai.llm_engine import LLMEngine
from ai.evidence_context_builder import EvidenceContextBuilder
from ai.verified_interpretation_builder import VerifiedInterpretationBuilder

from analysis.findings_validator import build_verified_findings
from analysis.report_generator import generate_verified_report
from analysis.intelligence_engine import generate_intelligence
from analysis.ai_output_validator import AIOutputValidator


logger = logging.getLogger(__name__)


class InsightGenerator:

    def __init__(self, enable_ai=True):

        self.enable_ai = enable_ai
        self.llm = LLMEngine() if enable_ai else None

        self.ai_validator = AIOutputValidator()
        self.evidence_builder = EvidenceContextBuilder()
        self.interpretation_builder = VerifiedInterpretationBuilder()

    def generate_insights(
        self,
        df,
        profile_report,
        quality_report,
        statistics_report,
        anomaly_report
    ):

        # Step 1: Build verified findings

        findings = build_verified_findings(
            df,
            profile_report,
            quality_report,
            statistics_report,
            anomaly_report
        )

        # Step 2: Generate deterministic report

        verified_report = generate_verified_report(findings)

        # Step 3: Generate Python intelligence

        logger.info("Generating Python intelligence insights.")

        intelligence = generate_intelligence(findings, df)

        logger.info(
            "Python intelligence completed | Insights: %d",
            intelligence["total_insights"]
        )

        # Step 4: Build structured evidence context

        logger.info("Building structured evidence context.")

        evidence_context = self.evidence_builder.build(
            findings,
            intelligence,
            df
        )

        # Step 5: Build deterministic verified interpretations

        logger.info("Building verified analytical interpretations.")

        verified_interpretations = self.interpretation_builder.build(
            evidence_context
        )

        logger.info(
            "Verified analytical interpretations completed | Sections: %d",
            len(verified_interpretations)
        )

        # Step 6: Initialize optional AI outputs

        ai_interpretation = None
        ai_validation = None

        # Step 7: Generate optional AI interpretation

        if self.enable_ai:

            try:

                evidence_json = json.dumps(
                    evidence_context,
                    indent=2,
                    default=str
                )

                interpretations_json = json.dumps(
                    verified_interpretations,
                    indent=2,
                    default=str
                )

                prompt = f"""
You are a careful and conservative data analyst.

Your task is to explain analytical findings that have
already been calculated and verified by Python.

You are an analytical interpreter, not a data generator.

Python is the authoritative source of all factual
findings and statistical calculations.

VERIFIED EVIDENCE CONTEXT:

{evidence_json}


PYTHON-VERIFIED INTERPRETATIONS:

{interpretations_json}


PRIMARY INSTRUCTIONS:

1. Treat the Python-verified interpretations as the
   authoritative analytical conclusions.

2. Explain these interpretations in clear language.

3. Do not create new statistical conclusions.

4. Do not calculate or estimate new numerical values.

5. Do not contradict the supplied evidence or
   Python-verified interpretations.

6. Do not invent dataset properties, records,
   columns, categories or business context.

7. If a conclusion cannot be established from the
   evidence, explicitly state that limitation.

8. Do not assume causes for observed patterns.

STATISTICAL REASONING RULES:

1. MEAN:
   The mean is the arithmetic average.
   It does not represent the most common value.

2. MEDIAN:
   The median is the middle value.
   It does not prove that every record is close
   to that value.

3. STANDARD DEVIATION:
   Standard deviation measures dispersion.
   Greater standard deviation indicates greater
   spread relative to the measurement scale.

4. SKEWNESS:
   Only discuss skewness when explicitly supplied
   in the evidence or verified interpretations.
   Positive skewness indicates a longer right tail.

5. CORRELATION:
   Explain correlation as an observed relationship.
   Correlation does not establish causation.

6. ANOMALIES:
   An unusual record is not automatically an error.
   Recommend verification rather than automatic deletion.

7. DUPLICATES:
   Duplicate records are not automatically invalid.
   Their validity depends on business rules.

DATASET AWARENESS:

1. Use only columns actually present in the dataset.

2. Do not recommend categorical comparisons when
   categorical columns are unavailable.

3. Do not recommend time-based analysis when
   date or time columns are unavailable.

4. Do not recommend analysis involving unavailable fields.

5. Do not repeat analysis that Python has already completed.

6. When anomaly detection is complete, explain the
   existing results instead of requesting another
   anomaly detection run.

7. When duplicate detection is complete, recommend
   reviewing the identified records and business rules.

8. When correlation after anomaly exclusion is available,
   explain what that comparison shows without claiming
   that duplicate records were also removed.

OUTPUT REQUIREMENTS:

Produce exactly these three sections:

### Possible Explanations

Explain the verified statistical patterns in plain language.
Distinguish observations from possible explanations.
Do not invent business causes.

### Limitations

Explain what cannot be established from the dataset.
Mention relevant limitations such as unavailable
categorical or date columns.

### Suggested Further Investigation

Recommend practical checks based on existing findings.
Prioritize reviewing unusual records and data quality.
Do not repeat completed analysis.

FORMATTING RULES:

- Use concise paragraphs and bullet points.
- Do not use numbered lists.
- Do not add extra sections.
- Do not add a separate recommendation rules section.
- Avoid unnecessary repetition of numerical values.
- Do not invent additional statistics.
"""


                logger.info("Generating AI interpretation.")

                response = self.llm.generate_response(
                    prompt,
                    max_new_tokens=900
                )

                if self.llm.last_response_truncated:

                    ai_validation = {
                        "is_valid": False,
                        "message": (
                            "AI response was truncated at the token limit."
                        ),
                        "checks": {
                            "generation": {
                                "passed": False,
                                "message": "Token limit reached."
                            }
                        }
                    }

                    logger.warning(
                        "AI interpretation rejected because it was truncated."
                    )

                else:

                    ai_validation = self.ai_validator.validate(
                        response,
                        intelligence,
                        df,
                        evidence_context
                    )

                    if ai_validation["is_valid"]:

                        ai_interpretation = response

                        logger.info(
                            "AI interpretation passed all validation checks."
                        )

                    else:

                        logger.warning(
                            "AI interpretation rejected: %s",
                            ai_validation["message"]
                        )

            except Exception:

                logger.exception(
                    "AI interpretation generation failed."
                )

                ai_interpretation = None

                ai_validation = {
                    "is_valid": False,
                    "message": "AI interpretation generation failed.",
                    "checks": {}
                }

        # Step 8: Return analysis outputs

        return {
            "verified_report": verified_report,
            "verified_findings": findings,
            "intelligence": intelligence,
            "evidence_context": evidence_context,
            "verified_interpretations": verified_interpretations,
            "ai_interpretation": ai_interpretation,
            "ai_validation": ai_validation,
            "anomaly_results": anomaly_report["results"],
        }
