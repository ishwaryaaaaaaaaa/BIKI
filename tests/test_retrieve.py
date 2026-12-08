"""Tests for retrieve.py with tiny made-up vectors."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

import retrieve


def make_index(kinds_and_vectors):
    pieces = [{"id": f"p{n}", "type": kind, "text": "x"}
              for n, (kind, _) in enumerate(kinds_and_vectors)]
    vectors = np.array([v for _, v in kinds_and_vectors], dtype=np.float32)
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    return {"pieces": pieces, "vectors": vectors}


class SearchTests(unittest.TestCase):
    def test_closest_piece_comes_first(self):
        index = make_index([("textbook", [0, 1]), ("textbook", [1, 0])])
        found = retrieve.search(index, "q", lambda text: [5, 0])
        self.assertEqual([p["id"] for p in found], ["p1", "p0"])
        self.assertEqual(found[0]["score"], 1.0)

    def test_supplementary_cannot_crowd_out_textbook(self):
        index = make_index([("supplementary", [1, 0])] * 5 + [("textbook", [0, 1])] * 5)
        found = retrieve.search(index, "q", lambda text: [1, 0])
        kinds = [p["type"] for p in found]
        self.assertEqual((kinds.count("textbook"), kinds.count("supplementary")), (4, 2))

    def test_wrong_size_or_empty_vector_is_an_error(self):
        index = make_index([("textbook", [1, 0])])
        for bad in ([1, 0, 0], [0, 0]):
            with self.subTest(bad=bad), self.assertRaises(RuntimeError):
                retrieve.search(index, "q", lambda text: bad)


class LoadTests(unittest.TestCase):
    def test_missing_files_give_a_clear_message(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(RuntimeError, "Run ingest.py"):
                retrieve.load_index(Path(folder))

    def test_mismatched_files_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            (data / "chunks.json").write_text(json.dumps([{}, {}]), encoding="utf-8")
            (data / "manifest.json").write_text('{"pieces": 2}', encoding="utf-8")
            np.save(data / "vectors.npy", np.zeros((1, 2)))
            with self.assertRaisesRegex(RuntimeError, "do not match"):
                retrieve.load_index(data)


if __name__ == "__main__":
    unittest.main()
