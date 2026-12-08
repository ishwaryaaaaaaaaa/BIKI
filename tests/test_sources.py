"""Checks on the two source lists, so a bad entry is caught before a demo."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "backend"))

import ingest


def load(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


class SourceTests(unittest.TestCase):
    def test_knowledge_notes_are_complete_and_short(self):
        notes = load("knowledge_sources.json")
        for note in notes:
            with self.subTest(note=note.get("id")):
                for field in ["id", "concept", "publisher", "title", "url",
                              "published", "accessed", "text"]:
                    self.assertTrue(note.get(field), field)
                self.assertTrue(note["url"].startswith("https://"))
                self.assertLessEqual(len(note["text"].split()), ingest.MAX_WORDS)
        self.assertEqual(len({n["id"] for n in notes}), len(notes))

    def test_notes_become_supplementary_pieces(self):
        pieces = ingest.read_supplementary(ROOT / "data" / "knowledge_sources.json")
        self.assertTrue(all(p["type"] == "supplementary" for p in pieces))
        self.assertTrue(all(p["id"].startswith("supp-") for p in pieces))

    def test_recommended_links_are_complete(self):
        for item in load("recommended_resources.json"):
            with self.subTest(item=item.get("title")):
                self.assertIn(item["type"], {"simulation", "video", "activity"})
                self.assertTrue(item["concept"] and item["title"] and item["why"])
                self.assertTrue(item["url"].startswith("https://"))
                if item["type"] == "activity":
                    self.assertTrue(item["safety_note"], "activities need a safety note")


if __name__ == "__main__":
    unittest.main()
