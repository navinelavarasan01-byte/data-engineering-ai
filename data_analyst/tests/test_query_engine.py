import unittest

import pandas as pd

from ai.query_engine import QueryEngine


class TestQueryEngine(unittest.TestCase):

    def setUp(self):
        self.engine = QueryEngine()

        self.df = pd.DataFrame({
            "order_id": [101, 102, 103, 104],
            "product": ["Laptop", "Mouse", "Keyboard", "Monitor"],
            "quantity": [2, 5, 3, 1],
            "price": [50000, 500, 1500, 12000],
        })

    def query(self, question):
        return self.engine.answer_question(self.df, question)

    def assert_success(self, question):
        result = self.query(question)
        self.assertTrue(
            result["success"],
            msg=f"{question}\nReturned: {result['answer']}",
        )
        return result

    # -----------------------------------------
    # Existing functionality
    # -----------------------------------------

    def test_average(self):
        result = self.assert_success("What is the average price?")
        self.assertAlmostEqual(result["data"], 16000.0)

    def test_sum(self):
        result = self.assert_success("What is the total quantity?")
        self.assertAlmostEqual(result["data"], 11.0)

    def test_minimum(self):
        result = self.assert_success("Find the lowest price")
        self.assertEqual(result["data"][0]["product"], "Mouse")

    def test_maximum(self):
        result = self.assert_success("Find the highest price")
        self.assertEqual(result["data"][0]["product"], "Laptop")

    def test_top_n(self):
        result = self.assert_success("Show the top 3 products by price")
        self.assertEqual(
            [row["product"] for row in result["data"]],
            ["Laptop", "Monitor", "Keyboard"],
        )

    def test_bottom_n(self):
        result = self.assert_success("Show the bottom 2 products by price")
        self.assertEqual(
            [row["product"] for row in result["data"]],
            ["Mouse", "Keyboard"],
        )

    def test_sort_descending(self):
        result = self.assert_success(
            "Sort products by price from highest to lowest"
        )
        prices = [row["price"] for row in result["data"]]
        self.assertEqual(prices, [50000, 12000, 1500, 500])

    def test_sort_ascending(self):
        result = self.assert_success(
            "Sort products by quantity from lowest to highest"
        )
        quantities = [row["quantity"] for row in result["data"]]
        self.assertEqual(quantities, [1, 2, 3, 5])

    def test_rank(self):
        result = self.assert_success("Rank products by quantity")
        self.assertEqual(
            [row["product"] for row in result["data"]],
            ["Mouse", "Keyboard", "Laptop", "Monitor"],
        )

    def test_record_count(self):
        result = self.assert_success("How many records are there?")
        self.assertEqual(result["data"], 4)

    def test_missing_values(self):
        result = self.assert_success("Are there any missing values?")
        self.assertEqual(result["data"], {})

    def test_duplicates(self):
        result = self.assert_success("Are there duplicate records?")
        self.assertEqual(result["data"], 0)

    # -----------------------------------------
    # Existing filtering functionality
    # -----------------------------------------

    def test_single_filter(self):
        result = self.assert_success(
            "Show products where price is above 10000"
        )
        self.assertEqual(
            [row["product"] for row in result["data"]],
            ["Laptop", "Monitor"],
        )

    def test_and_filter(self):
        result = self.assert_success(
            "Show products where price is above 1000 "
            "and quantity is greater than 2"
        )
        self.assertEqual(
            [row["product"] for row in result["data"]],
            ["Keyboard"],
        )

    def test_or_filter(self):
        result = self.assert_success(
            "Show products where price is below 1000 "
            "or quantity is greater than 3"
        )
        self.assertEqual(
            [row["product"] for row in result["data"]],
            ["Mouse"],
        )

    def test_three_conditions(self):
        result = self.assert_success(
            "Show products where price is above 1000 "
            "and quantity is greater than 1 "
            "and order_id is above 100"
        )
        self.assertEqual(
            [row["product"] for row in result["data"]],
            ["Laptop", "Keyboard"],
        )

    def test_no_matching_records(self):
        result = self.assert_success(
            "Show products where price is above 100000"
        )
        self.assertEqual(result["data"], [])

    # -----------------------------------------
    # New multi-step analytical functionality
    # -----------------------------------------

    def test_filter_then_sort(self):
        result = self.assert_success(
            "Find products where price is above 1000 "
            "and sort by price descending"
        )

        self.assertEqual(
            [row["product"] for row in result["data"]],
            ["Laptop", "Monitor", "Keyboard"],
        )

    def test_filter_then_top_n(self):
        result = self.assert_success(
            "Show top 2 products by price "
            "where quantity is above 1"
        )

        self.assertEqual(
            [row["product"] for row in result["data"]],
            ["Laptop", "Keyboard"],
        )

    def test_filter_then_bottom_n(self):
        result = self.assert_success(
            "Show bottom 2 products by price "
            "where quantity is above 1"
        )

        self.assertEqual(
            [row["product"] for row in result["data"]],
            ["Mouse", "Keyboard"],
        )

    def test_filter_then_average(self):
        result = self.assert_success(
            "Calculate average price for products "
            "where quantity is above 2"
        )

        self.assertAlmostEqual(result["data"], 1000.0)

    def test_filter_then_sum(self):
        result = self.assert_success(
            "Calculate total quantity for products "
            "where price is below 20000"
        )

        self.assertAlmostEqual(result["data"], 9.0)

    def test_filter_then_count(self):
        result = self.assert_success(
            "Count products where price is above 1000"
        )

        self.assertEqual(result["data"], 3)

    def test_filter_then_rank(self):
        result = self.assert_success(
            "Rank products by price "
            "where quantity is above 1"
        )

        self.assertEqual(
            [row["product"] for row in result["data"]],
            ["Laptop", "Keyboard", "Mouse"],
        )

    def test_multiple_filters_then_top_n(self):
        result = self.assert_success(
            "Show top 2 products by price "
            "where price is above 1000 and quantity is above 1"
        )

        self.assertEqual(
            [row["product"] for row in result["data"]],
            ["Laptop", "Keyboard"],
        )

    # -----------------------------------------
    # Validation and error handling
    # -----------------------------------------

    def test_invalid_top_limit(self):
        result = self.query("Show top 0 products by price")
        self.assertFalse(result["success"])

    def test_unknown_column(self):
        result = self.query("What is the average revenue?")
        self.assertFalse(result["success"])

    def test_non_numeric_sort(self):
        result = self.query("Sort products by product")
        self.assertFalse(result["success"])

    def test_ambiguous_operation_column(self):
        result = self.query(
            "Show top 2 products where quantity is above 1"
        )
        self.assertFalse(result["success"])

    def test_empty_dataframe(self):
        result = self.engine.answer_question(
            pd.DataFrame(),
            "What is the average price?",
        )
        self.assertFalse(result["success"])


if __name__ == "__main__":
    unittest.main()
