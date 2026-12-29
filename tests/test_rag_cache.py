import os
import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock, patch

from src import rag_api
from src.rag_cache import (
    indexed_lines,
    clear_index_cache,
    index_cache_info,
)


def tokenize(text):
    return set(text.lower().split())


class RagCacheTests(unittest.TestCase):

    def setUp(self):
        clear_index_cache()
        self.addCleanup(clear_index_cache)

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.root = Path(directory.name)
        self.path = self.root / "demo.md"

        self.path.write_text(
            "Recovery checklist\n",
            encoding="utf-8",
        )

    def test_cache_reuse(self):
        counter = Mock(side_effect=tokenize)

        first = indexed_lines(self.path, counter)
        second = indexed_lines(self.path, counter)

        self.assertEqual(first, second)
        self.assertEqual(counter.call_count, 1)
        self.assertGreaterEqual(index_cache_info().hits, 1)

    def test_changed_file_invalidates_cache(self):
        indexed_lines(self.path, tokenize)

        self.path.write_text(
            "Updated recovery procedure\n",
            encoding="utf-8",
        )

        result = indexed_lines(self.path, tokenize)

        self.assertIn("updated", result[0][2])

    def test_same_size_file_update(self):
        self.path.write_text(
            "apple", encoding="utf-8"
        )

        indexed_lines(self.path, tokenize)

        previous = self.path.stat()

        self.path.write_text(
            "grape", encoding="utf-8"
        )

        os.utime(
            self.path,
            ns=(
                previous.st_atime_ns,
                previous.st_mtime_ns + 2000000000,
            ),
        )

        result = indexed_lines(self.path, tokenize)

        self.assertEqual(result[0][2], frozenset({"grape"}))

    def test_deleted_file_not_served(self):
        indexed_lines(self.path, tokenize)
        self.path.unlink()

        with self.assertRaises(FileNotFoundError):
            indexed_lines(self.path, tokenize)

    def test_line_semantics_preserved(self):
        self.path.write_bytes(b"first\r\nsecond\n")

        result = indexed_lines(self.path, tokenize)

        self.assertEqual(result[0][0], 1)
        self.assertEqual(result[0][1], "first\n")
        self.assertEqual(result[1][0], 2)
        self.assertEqual(result[1][1], "second\n")

    def test_cache_capacity(self):
        for i in range(70):
            path = self.root / f"{i}.md"
            path.write_text(str(i), encoding="utf-8")
            indexed_lines(path, tokenize)

        self.assertLessEqual(
            index_cache_info().currsize, 64
        )

    def test_concurrent_reads(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(
                lambda _: indexed_lines(
                    self.path, tokenize
                ),
                range(16),
            ))

        self.assertTrue(
            all(result == results[0] for result in results)
        )

    @patch.dict("os.environ", {"RAG_INDEX_CACHE": "1"})
    def test_api_file_changes(self):
        request = rag_api.SearchRequest(
            query="recovery"
        )

        with patch.object(
            rag_api, "KB_ROOT", self.root
        ):
            first = rag_api.search(request)

            self.assertEqual(first["status"], "ok")

            self.path.write_text(
                "Unrelated material\n",
                encoding="utf-8",
            )

            self.assertEqual(
                rag_api.search(request)["status"],
                "no_match",
            )

            added = self.root / "added.md"

            added.write_text(
                "Recovery plan\n",
                encoding="utf-8",
            )

            result = rag_api.search(request)

            self.assertEqual(result["status"], "ok")

            self.assertEqual(
                result["results"][0]["source"]["path"],
                "added.md",
            )

            added.unlink()

            self.assertEqual(
                rag_api.search(request)["status"],
                "no_match",
            )
