import logging
import re

import pandas as pd


logger = logging.getLogger(__name__)


class QueryEngine:
    """
    Rule-based natural-language query engine for Pandas DataFrames.

    Supports:
    - Aggregations: average, sum, count, minimum, maximum
    - Top-N and Bottom-N
    - Sorting and ranking
    - Single and multiple numerical filters
    - Filter followed by another analytical operation
    - Missing-value and duplicate analysis
    """

    FILTER_PATTERNS = [
        (
            r"(?:greater\s+than\s+or\s+equal\s+to|"
            r"greater\s+than\s+or\s+equal|at\s+least|"
            r"no\s+less\s+than|>=)\s*"
            r"(-?\d[\d,]*(?:\.\d+)?)",
            ">=",
        ),
        (
            r"(?:less\s+than\s+or\s+equal\s+to|"
            r"less\s+than\s+or\s+equal|at\s+most|"
            r"no\s+more\s+than|<=)\s*"
            r"(-?\d[\d,]*(?:\.\d+)?)",
            "<=",
        ),
        (
            r"(?:not\s+equal\s+to|not\s+equals|"
            r"does\s+not\s+equal|is\s+not\s+equal\s+to|!=)\s*"
            r"(-?\d[\d,]*(?:\.\d+)?)",
            "!=",
        ),
        (
            r"(?:greater\s+than|more\s+than|above|over|>)\s*"
            r"(-?\d[\d,]*(?:\.\d+)?)",
            ">",
        ),
        (
            r"(?:less\s+than|below|under|<)\s*"
            r"(-?\d[\d,]*(?:\.\d+)?)",
            "<",
        ),
        (
            r"(?:equal\s+to|equals|is\s+equal\s+to|==)\s*"
            r"(-?\d[\d,]*(?:\.\d+)?)",
            "==",
        ),
    ]

    ACTION_SUFFIX_PATTERN = re.compile(
        r"(?:"
        r"\b(?:and|then)\s+(?="
        r"(?:sort|order|arrange|rank|"
        r"show\s+(?:the\s+)?(?:top|bottom)|"
        r"(?:top|bottom)\s+\d+|"
        r"calculate|compute|"
        r"find\s+(?:the\s+)?(?:average|mean|sum|total|count|minimum|maximum)|"
        r"get\s+(?:the\s+)?(?:average|mean|sum|total|count)))\b"
        r"|"
        r"\b(?:sorted|sort|ordered|order|arranged|arrange|ranked|rank)\s+(?:by|in)\b"
        r")",
        re.IGNORECASE,
    )

    def __init__(self):
        self.supported_operations = [
            "average",
            "sum",
            "count",
            "minimum",
            "maximum",
            "top_n",
            "bottom_n",
            "sort",
            "rank",
            "filter",
            "multi_condition_filter",
            "filtered_sort",
            "filtered_rank",
            "filtered_top_n",
            "filtered_bottom_n",
            "filtered_average",
            "filtered_sum",
            "filtered_count",
            "filtered_minimum",
            "filtered_maximum",
            "missing_values",
            "duplicates",
        ]

    # =====================================================
    # 1. PUBLIC QUERY HANDLER
    # =====================================================

    def answer_question(self, df, question):

        if not isinstance(df, pd.DataFrame):
            raise TypeError("A Pandas DataFrame is required.")

        if df.empty:
            return {
                "success": False,
                "answer": "The dataset is empty.",
                "data": None,
            }

        if not isinstance(question, str) or not question.strip():
            return {
                "success": False,
                "answer": "Please provide a valid question.",
                "data": None,
            }

        try:
            result = self._process_question(df, question.strip())

            return {
                "success": True,
                "answer": result["answer"],
                "data": result.get("data"),
            }

        except ValueError as error:
            logger.warning("Query could not be processed: %s", error)

            return {
                "success": False,
                "answer": str(error),
                "data": None,
            }

        except Exception:
            logger.exception("Unexpected query engine error.")

            return {
                "success": False,
                "answer": "Unable to process this question.",
                "data": None,
            }

    # =====================================================
    # 2. MAIN QUESTION PROCESSOR
    # =====================================================

    def _process_question(self, df, question):

        normalized = question.lower().strip()

        if re.search(r"\b(missing|null|empty)\b", normalized):
            return self._missing_values(df)

        if re.search(r"\b(duplicate|duplicated)\b", normalized):
            return self._duplicates(df)

        if re.search(
            r"\b(how many records|number of records|"
            r"total records|row count|record count)\b",
            normalized,
        ):
            return {
                "answer": f"The dataset contains {len(df)} records.",
                "data": len(df),
            }

        # Detect and execute a filter-first analytical pipeline.
        filter_info = self._extract_filter_clause(question)

        if filter_info is not None:
            filtered_df, filter_description, filter_columns = (
                self._apply_filter_conditions(
                    df,
                    filter_info["expression"],
                )
            )

            action = self._detect_action(normalized)

            if action is None:
                return self._format_filter_result(
                    filtered_df,
                    filter_description,
                )

            return self._execute_action(
                filtered_df,
                question,
                action,
                filter_columns=filter_columns,
                filter_description=filter_description,
            )

        # Ordinary operations without filtering.
        action = self._detect_action(normalized)

        if action is not None:
            return self._execute_action(
                df,
                question,
                action,
                filter_columns=[],
            )

        raise ValueError(
            "I could not understand this question. "
            "Try questions such as 'What is the average price?' "
            "or 'Show products where price is above 1000.'"
        )

    # =====================================================
    # 3. OPERATION RECOGNITION
    # =====================================================

    def _detect_action(self, question):

        bottom_match = re.search(
            r"\b(?:bottom|lowest|smallest)\s+(\d+)\b",
            question,
        )

        if bottom_match:
            return {
                "operation": "bottom_n",
                "limit": int(bottom_match.group(1)),
            }

        top_match = re.search(
            r"\btop\s+(\d+)\b",
            question,
        )

        if top_match:
            return {
                "operation": "top_n",
                "limit": int(top_match.group(1)),
            }

        if re.search(r"\b(sort|sorted|order|ordered|arrange|arranged)\b", question):
            return {
                "operation": "sort",
                "ascending": self._get_sort_direction(question),
            }

        if re.search(r"\b(rank|ranking)\b", question):
            return {
                "operation": "rank",
                "ascending": self._get_sort_direction(question),
            }

        if re.search(r"\b(average|mean)\b", question):
            return {"operation": "average"}

        if re.search(r"\b(total|sum)\b", question):
            return {"operation": "sum"}

        if re.search(
            r"\b(highest|largest|maximum|max)\b",
            question,
        ):
            return {"operation": "maximum"}

        if re.search(
            r"\b(lowest|smallest|minimum|min)\b",
            question,
        ):
            return {"operation": "minimum"}

        if re.search(r"\b(count|number of)\b", question):
            return {"operation": "count"}

        return None

    # =====================================================
    # 4. FILTER-CLAUSE EXTRACTION
    # =====================================================

    def _detect_filter(self, question):

        for pattern, operator in self.FILTER_PATTERNS:
            match = re.search(pattern, question, re.IGNORECASE)

            if match:
                value = float(match.group(1).replace(",", ""))
                return operator, value

        return None

    def _extract_filter_clause(self, question):

        first_filter = None

        for pattern, operator in self.FILTER_PATTERNS:
            for match in re.finditer(pattern, question, re.IGNORECASE):
                if first_filter is None or match.start() < first_filter.start():
                    first_filter = match

        if first_filter is None:
            return None

        # Find the nearest WHERE or WITH marker before the first condition.
        marker_matches = list(
            re.finditer(
                r"\b(where|with)\b",
                question[:first_filter.start()],
                re.IGNORECASE,
            )
        )

        if marker_matches:
            clause_start = marker_matches[-1].start()
            expression_start = marker_matches[-1].end()
        else:
            clause_start = 0
            expression_start = 0

        # Stop the filter clause when a subsequent analytical action begins.
        clause_end = len(question)

        for match in self.ACTION_SUFFIX_PATTERN.finditer(
            question,
            first_filter.end(),
        ):
            clause_end = match.start()
            break

        expression = question[expression_start:clause_end].strip()

        if not expression:
            raise ValueError("A filtering condition is required.")

        return {
            "start": clause_start,
            "end": clause_end,
            "expression": expression,
        }

    # =====================================================
    # 5. MULTIPLE CONDITION PARSING
    # =====================================================

    def _split_conditions(self, question):

        parts = re.split(
            r"\s+(and|or)\s+",
            question,
            flags=re.IGNORECASE,
        )

        if len(parts) == 1:
            return None

        conditions = [
            parts[index].strip()
            for index in range(0, len(parts), 2)
        ]

        connectors = [
            parts[index].lower().strip()
            for index in range(1, len(parts), 2)
        ]

        if not all(conditions):
            raise ValueError(
                "Please provide a valid condition before and after "
                "AND or OR."
            )

        return {
            "conditions": conditions,
            "connectors": connectors,
        }

    def _parse_filter_conditions(self, df, expression):

        split_result = self._split_conditions(expression)

        if split_result is None:
            condition_texts = [expression]
            connectors = []
        else:
            condition_texts = split_result["conditions"]
            connectors = split_result["connectors"]

        masks = []
        descriptions = []
        columns = []

        for condition_text in condition_texts:

            detected = self._detect_filter(condition_text)

            if detected is None:
                raise ValueError(
                    f"Could not understand filtering condition: "
                    f"'{condition_text}'."
                )

            column = self._find_column(
                df,
                condition_text,
                prefer_numeric=True,
            )

            operator, value = detected

            mask = self._build_condition_mask(
                df,
                column,
                operator,
                value,
            )

            masks.append(mask)
            columns.append(column)

            descriptions.append(
                f"{column} {operator} {value:g}"
            )

        if not connectors:
            combined_mask = masks[0]
        else:
            # Standard logical precedence: AND is evaluated before OR.
            or_groups = []
            current_group = masks[0]

            for connector, next_mask in zip(connectors, masks[1:]):

                if connector == "and":
                    current_group = current_group & next_mask

                elif connector == "or":
                    or_groups.append(current_group)
                    current_group = next_mask

                else:
                    raise ValueError(
                        f"Unsupported logical connector: {connector}"
                    )

            or_groups.append(current_group)

            combined_mask = or_groups[0]

            for group_mask in or_groups[1:]:
                combined_mask = combined_mask | group_mask

        description = self._build_filter_description(
            descriptions,
            connectors,
        )

        return combined_mask, description, columns

    def _build_filter_description(self, descriptions, connectors):

        result = descriptions[0]

        for connector, description in zip(
            connectors,
            descriptions[1:],
        ):
            result += f" {connector.upper()} {description}"

        return result

    # =====================================================
    # 6. FILTER EXECUTION
    # =====================================================

    def _build_condition_mask(
        self,
        df,
        column,
        operator,
        value,
    ):

        self._get_numeric_column(df, column)

        if operator == ">":
            return df[column] > value

        if operator == "<":
            return df[column] < value

        if operator == ">=":
            return df[column] >= value

        if operator == "<=":
            return df[column] <= value

        if operator == "==":
            return df[column] == value

        if operator == "!=":
            return df[column] != value

        raise ValueError("Unsupported filtering operator.")

    def _apply_filter_conditions(self, df, expression):

        mask, description, columns = (
            self._parse_filter_conditions(df, expression)
        )

        filtered_df = df.loc[mask].copy()

        return filtered_df, description, columns

    def _format_filter_result(self, filtered_df, description):

        records = filtered_df.to_dict(orient="records")

        if filtered_df.empty:
            answer = (
                f"No records found matching: {description}."
            )
        else:
            answer = (
                f"Found {len(filtered_df)} record(s) matching "
                f"{description}:\n\n"
                f"{filtered_df.to_string(index=False)}"
            )

        return {
            "answer": answer,
            "data": records,
        }

    # =====================================================
    # 7. ACTION COLUMN IDENTIFICATION
    # =====================================================

    def _find_column(
        self,
        df,
        question,
        prefer_numeric=False,
    ):

        normalized = question.lower()
        matches = []

        for column in df.columns:

            column_name = str(column)

            pattern = (
                r"(?<![a-zA-Z0-9_])"
                + re.escape(column_name.lower())
                + r"(?![a-zA-Z0-9_])"
            )

            if re.search(pattern, normalized):
                matches.append(column)

        if len(matches) == 1:
            return matches[0]

        if len(matches) > 1 and prefer_numeric:

            numeric_matches = [
                column
                for column in matches
                if pd.api.types.is_numeric_dtype(df[column])
            ]

            if len(numeric_matches) == 1:
                return numeric_matches[0]

            if len(numeric_matches) > 1:
                raise ValueError(
                    "Multiple numerical columns were mentioned. "
                    "Please specify one numerical column."
                )

        if len(matches) > 1:
            raise ValueError(
                "Multiple columns were mentioned. "
                "Please ask about one column at a time."
            )

        raise ValueError(
            "I could not identify a dataset column. "
            "Available columns: "
            + ", ".join(str(column) for column in df.columns)
        )

    def _find_action_column(
        self,
        df,
        question,
        filter_columns=None,
    ):

        filter_columns = filter_columns or []

        # Remove the filter expression so its columns are not mistaken
        # for the column used by the final operation.
        filter_info = self._extract_filter_clause(question)

        if filter_info:
            action_context = (
                question[:filter_info["start"]]
                + " "
                + question[filter_info["end"]:]
            )
        else:
            action_context = question

        try:
            return self._find_column(
                df,
                action_context,
                prefer_numeric=True,
            )
        except ValueError as error:
            # If the operation column is omitted, infer it only when
            # exactly one numerical column remains after excluding
            # the filtering columns.
            if "could not identify" not in str(error).lower():
                raise

        numeric_columns = [
            column
            for column in df.columns
            if pd.api.types.is_numeric_dtype(df[column])
            and column not in filter_columns
        ]

        if len(numeric_columns) == 1:
            return numeric_columns[0]

        if not numeric_columns:
            raise ValueError(
                "No numerical operation column could be identified."
            )

        raise ValueError(
            "Please specify the column for the final operation. "
            "For example: 'Show top 3 products by price where "
            "quantity is above 2.'"
        )

    # =====================================================
    # 8. NUMERICAL VALIDATION
    # =====================================================

    def _get_numeric_column(self, df, column):

        if not pd.api.types.is_numeric_dtype(df[column]):
            raise ValueError(
                f"Column '{column}' is not numerical. "
                "This operation requires a numerical column."
            )

        values = df[column].dropna()

        if values.empty:
            raise ValueError(
                f"Column '{column}' has no available numerical values."
            )

        return values

    # =====================================================
    # 9. SORT DIRECTION
    # =====================================================

    def _get_sort_direction(self, question):

        if re.search(
            r"\b(descending|desc|highest\s+to\s+lowest|"
            r"largest\s+to\s+smallest|high\s+to\s+low)\b",
            question,
        ):
            return False

        if re.search(
            r"\b(ascending|asc|lowest\s+to\s+highest|"
            r"smallest\s+to\s+largest|low\s+to\s+high)\b",
            question,
        ):
            return True

        return False

    # =====================================================
    # 10. CENTRAL ACTION EXECUTION
    # =====================================================

    def _execute_action(
        self,
        df,
        question,
        action,
        filter_columns=None,
        filter_description=None,
    ):

        operation = action["operation"]

        prefix = (
            f"After filtering ({filter_description}), "
            if filter_description
            else ""
        )

        if operation == "count":

            # Count rows when the user asks to count filtered products
            # without specifying a particular column.
            if filter_description:
                try:
                    column = self._find_action_column(
                        df,
                        question,
                        filter_columns,
                    )
                except ValueError:
                    result = int(len(df))

                    return {
                        "answer": (
                            f"{prefix}the dataset contains "
                            f"{result} matching record(s)."
                        ),
                        "data": result,
                    }

                result = int(df[column].count())

                return {
                    "answer": (
                        f"{prefix}column '{column}' contains "
                        f"{result} non-missing value(s)."
                    ),
                    "data": result,
                }

        column = self._find_action_column(
            df,
            question,
            filter_columns,
        )

        if operation == "sort":
            result = self._sort(
                df,
                column,
                action["ascending"],
            )

        elif operation == "rank":
            result = self._rank(
                df,
                column,
                action["ascending"],
            )

        elif operation == "top_n":
            result = self._top_n(
                df,
                column,
                action["limit"],
            )

        elif operation == "bottom_n":
            result = self._bottom_n(
                df,
                column,
                action["limit"],
            )

        elif operation == "average":
            result = self._average(df, column)

        elif operation == "sum":
            result = self._sum(df, column)

        elif operation == "count":
            result = self._count(df, column)

        elif operation == "minimum":
            result = self._minimum(df, column)

        elif operation == "maximum":
            result = self._maximum(df, column)

        else:
            raise ValueError(
                f"Unsupported operation: {operation}"
            )

        if filter_description:
            result["answer"] = prefix + result["answer"]

        return result

    # =====================================================
    # 11. SORTING
    # =====================================================

    def _sort(self, df, column, ascending=True):

        self._get_numeric_column(df, column)

        result = df.sort_values(
            by=column,
            ascending=ascending,
            na_position="last",
        )

        records = result.to_dict(orient="records")

        direction = (
            "ascending (lowest to highest)"
            if ascending
            else "descending (highest to lowest)"
        )

        return {
            "answer": (
                f"Dataset sorted by '{column}' in {direction} order:\n\n"
                f"{result.to_string(index=False)}"
            ),
            "data": records,
        }

    # =====================================================
    # 12. RANKING
    # =====================================================

    def _rank(self, df, column, ascending=False):

        self._get_numeric_column(df, column)

        result = df.copy()

        result["rank"] = result[column].rank(
            method="dense",
            ascending=ascending,
            na_option="keep",
        )

        result = result.sort_values(
            by="rank",
            ascending=True,
            na_position="last",
        )

        result["rank"] = result["rank"].astype("Int64")

        records = result.to_dict(orient="records")

        direction = (
            "lowest to highest"
            if ascending
            else "highest to lowest"
        )

        return {
            "answer": (
                f"Ranking by '{column}' "
                f"({direction}):\n\n"
                f"{result.to_string(index=False)}"
            ),
            "data": records,
        }

    # =====================================================
    # 13. AGGREGATIONS
    # =====================================================

    def _average(self, df, column):

        values = self._get_numeric_column(df, column)
        result = float(values.mean())

        return {
            "answer": f"The average of '{column}' is {result:.2f}.",
            "data": result,
        }

    def _sum(self, df, column):

        values = self._get_numeric_column(df, column)
        result = float(values.sum())

        return {
            "answer": f"The total of '{column}' is {result:.2f}.",
            "data": result,
        }

    def _count(self, df, column):

        result = int(df[column].count())

        return {
            "answer": (
                f"Column '{column}' contains "
                f"{result} non-missing values."
            ),
            "data": result,
        }

    def _minimum(self, df, column):

        values = self._get_numeric_column(df, column)
        minimum = float(values.min())

        matching_rows = df.loc[df[column] == minimum]
        records = matching_rows.to_dict(orient="records")

        return {
            "answer": (
                f"The minimum value in '{column}' is "
                f"{minimum:.2f}. Matching record(s): {records}"
            ),
            "data": records,
        }

    def _maximum(self, df, column):

        values = self._get_numeric_column(df, column)
        maximum = float(values.max())

        matching_rows = df.loc[df[column] == maximum]
        records = matching_rows.to_dict(orient="records")

        return {
            "answer": (
                f"The maximum value in '{column}' is "
                f"{maximum:.2f}. Matching record(s): {records}"
            ),
            "data": records,
        }

    # =====================================================
    # 14. TOP-N AND BOTTOM-N
    # =====================================================

    def _validate_limit(self, limit):

        if limit < 1 or limit > 100:
            raise ValueError(
                "The requested number of records must be "
                "between 1 and 100."
            )

    def _top_n(self, df, column, limit):

        self._validate_limit(limit)
        self._get_numeric_column(df, column)

        result = df.nlargest(limit, column)
        records = result.to_dict(orient="records")

        return {
            "answer": (
                f"Here are the top {len(result)} records "
                f"by '{column}':\n\n"
                f"{result.to_string(index=False)}"
            ),
            "data": records,
        }

    def _bottom_n(self, df, column, limit):

        self._validate_limit(limit)
        self._get_numeric_column(df, column)

        result = df.nsmallest(limit, column)
        records = result.to_dict(orient="records")

        return {
            "answer": (
                f"Here are the bottom {len(result)} records "
                f"by '{column}':\n\n"
                f"{result.to_string(index=False)}"
            ),
            "data": records,
        }

    # =====================================================
    # 15. DATA QUALITY OPERATIONS
    # =====================================================

    def _missing_values(self, df):

        missing = df.isnull().sum()

        result = {
            str(column): int(count)
            for column, count in missing.items()
            if count > 0
        }

        total = int(missing.sum())

        if total == 0:
            answer = "The dataset contains no missing values."
        else:
            answer = (
                f"The dataset contains {total} missing values. "
                f"Columns affected: {result}."
            )

        return {
            "answer": answer,
            "data": result,
        }

    def _duplicates(self, df):

        result = int(df.duplicated().sum())

        return {
            "answer": (
                f"The dataset contains {result} duplicate rows."
            ),
            "data": result,
        }
