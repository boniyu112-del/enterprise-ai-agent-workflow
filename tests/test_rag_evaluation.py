import unittest

from src.rag_evaluation import score_case, summarize


class EvaluationTests(unittest.TestCase):

    def setUp(self):
        self.corpus = {
            "demo.md": [
                "Synthetic training data.",
                "Submit one demo job.",
            ]
        }

        self.positive = {
            "id": "P01",
            "category": "direct",
            "answerable": True,
            "expected_source": "demo.md",
            "expected_line": 2,
            "required_evidence": ["submit one demo job"],
        }

        self.negative = {
            "id": "N01",
            "category": "unanswerable",
            "answerable": False,
        }

        self.empty = {
            "status": "no_match",
            "code": "NO_MATCH",
            "results": [],
        }

    def result(self, line, text):
        return {
            "source": {
                "path": "demo.md",
                "start_line": line,
                "end_line": line,
            },
            "text": text,
        }

    def test_no_match_is_valid(self):
        row = score_case(
            self.negative, self.empty, self.corpus
        )

        self.assertTrue(row["api_ok"])
        self.assertTrue(row["no_context"])

    def test_answerable_no_match_is_retrieval_miss(self):
        row = score_case(
            self.positive, self.empty, self.corpus
        )

        self.assertTrue(row["api_ok"])
        self.assertIsNone(row["evidence_rank"])

    def test_inconsistent_no_match_is_rejected(self):
        payload = {
            **self.empty,
            "results": [
                self.result(2, "Submit one demo job.")
            ],
        }

        row = score_case(
            self.negative, payload, self.corpus
        )

        self.assertFalse(row["api_ok"])

    def test_http_error_is_not_successful_abstention(self):
        row = score_case(
            self.negative,
            self.empty,
            self.corpus,
            http_status=500,
        )

        self.assertFalse(row["api_ok"])
        self.assertFalse(row["no_context"])

    def test_evidence_rank(self):
        payload = {
            "status": "ok",
            "results": [
                self.result(1, "Synthetic training data."),
                self.result(2, "Submit one demo job."),
            ],
        }

        row = score_case(
            self.positive, payload, self.corpus
        )

        self.assertEqual(row["evidence_rank"], 2)
        self.assertEqual(row["valid_citations"], 2)

    def test_invalid_citation(self):
        payload = {
            "status": "ok",
            "results": [
                self.result(1, "Submit one demo job.")
            ],
        }

        row = score_case(
            self.positive, payload, self.corpus
        )

        self.assertIsNone(row["evidence_rank"])
        self.assertEqual(row["valid_citations"], 0)

    def test_summary_metrics(self):
        rows = [
            score_case(
                self.positive,
                {
                    "status": "ok",
                    "results": [
                        self.result(1, "Synthetic training data."),
                        self.result(2, "Submit one demo job."),
                    ],
                },
                self.corpus,
            ),
            score_case(
                self.negative,
                self.empty,
                self.corpus,
            ),
        ]

        summary = summarize(rows)

        self.assertEqual(summary["hit_at_1"], 0)
        self.assertEqual(summary["hit_at_k"], 1)
        self.assertEqual(summary["mrr_at_k"], 0.5)
        self.assertEqual(summary["citation_validity"], 1)
        self.assertEqual(summary["negative_no_context_rate"], 1)
        self.assertEqual(summary["api_errors"], 0)


if __name__ == "__main__":
    unittest.main()
