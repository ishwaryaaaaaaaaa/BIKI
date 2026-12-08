"""Tests for ingest.py. They use a fake model, so they need no key or internet."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

import ingest
from google.genai import errors


def sentences(*sizes):
    """Make fake sentences with the given number of words, all on page 1."""
    return [(" ".join(f"s{i}w{n}" for n in range(size)), 1)
            for i, size in enumerate(sizes)]


class FakeClient:
    """Fails with the given error codes first, then answers."""

    def __init__(self, fail_codes=(), short=0):
        self.fail_codes = list(fail_codes)
        self.short = short  # how many vectors to leave out
        self.calls = 0
        self.models = self

    def embed_content(self, model, contents, config):
        self.calls += 1
        if self.fail_codes:
            raise errors.APIError(self.fail_codes.pop(0), {})
        vectors = [SimpleNamespace(values=[3.0, 4.0]) for _ in contents]
        return SimpleNamespace(embeddings=vectors[self.short:])


class ChunkTests(unittest.TestCase):
    def test_no_sentence_is_lost_and_no_chunk_is_too_big(self):
        original = sentences(4, 4, 4, 4, 4)
        chunks = ingest.make_chunks(original, max_words=10, overlap_words=4)

        self.assertEqual({s for c in chunks for s in c}, set(original))
        self.assertTrue(all(ingest.count_words(c) <= 10 for c in chunks))

    def test_next_chunk_repeats_the_last_sentence(self):
        chunks = ingest.make_chunks(sentences(4, 4, 4), max_words=10, overlap_words=4)
        self.assertEqual(chunks[0][-1], chunks[1][0])

    def test_overlap_as_big_as_the_chunk_is_rejected(self):
        with self.assertRaises(ValueError):
            ingest.make_chunks(sentences(4), max_words=10, overlap_words=10)

    def test_huge_sentence_is_cut(self):
        parts = ingest.split_sentences("word " * 400, page_number=2)
        self.assertEqual([ingest.count_words([p]) for p in parts], [180, 180, 40])


class EmbedTests(unittest.TestCase):
    @patch("ingest.time.sleep")
    def test_busy_service_is_retried(self, sleep):
        client = FakeClient(fail_codes=[429])
        vectors = ingest.embed(client, ["a", "b"])

        self.assertEqual(client.calls, 2)
        self.assertAlmostEqual(float((vectors[0] ** 2).sum()), 1.0, places=5)

    def test_bad_request_is_not_retried(self):
        client = FakeClient(fail_codes=[400])
        with self.assertRaises(errors.APIError):
            ingest.embed(client, ["a"])
        self.assertEqual(client.calls, 1)

    def test_missing_vector_is_detected(self):
        with self.assertRaises(RuntimeError):
            ingest.embed(FakeClient(short=1), ["a", "b"])


if __name__ == "__main__":
    unittest.main()
