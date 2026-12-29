import os
import tempfile
import unittest
from pathlib import Path

from src.rag_cache import (
    build_index,
    clear_index_cache,
    indexed_lines,
)


class ContentCacheTests(unittest.TestCase):

    def setUp(self):
        clear_index_cache()

    def tearDown(self):
        clear_index_cache()

    def test_same_size_same_mtime_update(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.md"

            path.write_text("alpha", encoding="utf-8")
            before = path.stat()

            first = indexed_lines(path, str.split)

            path.write_text("bravo", encoding="utf-8")

            os.utime(
                path,
                ns=(before.st_atime_ns, before.st_mtime_ns),
            )

            after = path.stat()

            self.assertEqual(before.st_size, after.st_size)
            self.assertEqual(
                before.st_mtime_ns,
                after.st_mtime_ns,
            )

            second = indexed_lines(path, str.split)

            self.assertEqual(first[0][2], frozenset({"alpha"}))
            self.assertEqual(second[0][2], frozenset({"bravo"}))

    def test_line_token_preservation(self):
        result = build_index(
            "return\nplan\ncar",
            str.split,
        )

        self.assertEqual(
            [row[2] for row in result],
            [
                frozenset({"return"}),
                frozenset({"plan"}),
                frozenset({"car"}),
            ],
        )
