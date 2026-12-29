import unittest

from src.query_expansion import expand_query


class QueryExpansionTests(unittest.TestCase):

    def test_synonym_expansion(self):
        result = expand_query("Verify the single acknowledgment")

        self.assertIn("confirm", result)
        self.assertIn("one", result)
        self.assertIn("receipt", result)

    def test_unknown_query_unchanged(self):
        query = "Cafeteria opening hours"

        self.assertEqual(expand_query(query), query)

    def test_no_duplicate_expansion(self):
        query = "Verify and confirm receipt acknowledgment"

        self.assertEqual(expand_query(query), query)

    def test_missing_condition(self):
        self.assertIn(
            "missing",
            expand_query("The acknowledgment never arrives"),
        )

        self.assertNotIn(
            "missing",
            expand_query("The acknowledgment arrives"),
        )


if __name__ == "__main__":
    unittest.main()
