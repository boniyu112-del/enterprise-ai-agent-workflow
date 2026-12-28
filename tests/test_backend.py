import unittest

from pydantic import ValidationError

from src.main import TaskRequest, process_task
from src.rag_api import SearchRequest, search, KB_ROOT


class TestTaskAPI(unittest.TestCase):

    def make_task(self, count):
        return TaskRequest(
            task_id="demo-001",
            task_type="demo",
            record_count=count,
            status="pending"
        )

    def test_small_task(self):
        result = process_task(self.make_task(50))
        self.assertEqual(result["result"], "small_task_detected")

    def test_threshold_100(self):
        result = process_task(self.make_task(100))
        self.assertEqual(result["result"], "small_task_detected")

    def test_large_task(self):
        result = process_task(self.make_task(101))
        self.assertEqual(result["result"], "large_task_detected")

    def test_negative_record_count(self):
        with self.assertRaises(ValidationError):
            self.make_task(-1)


class TestKnowledgeAPI(unittest.TestCase):

    def test_recovery_checklist(self):
        result = search(SearchRequest(query="recovery checklist"))
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["results"][0]["score"], 2)

    def test_source_citation(self):
        result = search(SearchRequest(query="recovery checklist"))
        source = result["results"][0]["source"]

        self.assertEqual(source["path"], "it_incident.md")
        self.assertEqual(source["start_line"], 7)

        document = (KB_ROOT / source["path"]).read_text(
            encoding="utf-8"
        )

        actual = document[
            source["start_char"]:source["end_char"]
        ]

        self.assertEqual(actual, source["text"])

    def test_no_match(self):
        result = search(SearchRequest(query="satellite telemetry"))
        self.assertEqual(result["status"], "no_match")
        self.assertEqual(result["results"], [])

    def test_empty_query(self):
        with self.assertRaises(ValidationError):
            SearchRequest(query="")

    def test_query_too_long(self):
        with self.assertRaises(ValidationError):
            SearchRequest(query="x" * 513)


if __name__ == "__main__":
    unittest.main()
