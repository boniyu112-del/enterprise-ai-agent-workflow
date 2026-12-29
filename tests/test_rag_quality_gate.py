import json
import unittest
from pathlib import Path

from scripts.check_rag_quality import check_summary


ROOT = Path(__file__).resolve().parents[1]


class QualityGateTests(unittest.TestCase):

    def setUp(self):
        self.policy = json.loads(
            (ROOT / "evaluation/quality_gate.json")
            .read_text(encoding="utf-8")
        )

        self.summary = {
            "total_cases": 12,
            "answerable_cases": 8,
            "unanswerable_cases": 4,
            "hit_at_1": 1.0,
            "hit_at_k": 1.0,
            "mrr_at_k": 1.0,
            "citation_validity": 1.0,
            "negative_no_context_rate": 0.5,
            "api_errors": 0,
        }

    def test_passing_metrics(self):
        self.assertEqual(
            check_summary(self.summary, self.policy), []
        )

    def test_retrieval_regression(self):
        self.summary["hit_at_1"] = 0.875
        self.assertTrue(
            check_summary(self.summary, self.policy)
        )

    def test_negative_regression(self):
        self.summary["negative_no_context_rate"] = 0.25
        self.assertTrue(
            check_summary(self.summary, self.policy)
        )

    def test_api_error(self):
        self.summary["api_errors"] = 1
        self.assertTrue(
            check_summary(self.summary, self.policy)
        )

    def test_missing_metric(self):
        del self.summary["citation_validity"]
        self.assertTrue(
            check_summary(self.summary, self.policy)
        )
