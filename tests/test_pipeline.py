"""Failure paths and session isolation, with a fake model. No key or internet."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from fastapi.testclient import TestClient

import gemini
import main
import tutor
from context import BadModelOutput
from store import NotFound, Store

PIECE = {"id": "iesc106-c001", "type": "textbook", "source": "NCERT Class 9 Science",
         "chapter": "How Forces Affect Motion", "pdf_page_start": 1,
         "pdf_page_end": 1, "text": "Inertia resists change."}
INDEX = {"pieces": [PIECE], "vectors": np.array([[1.0, 0.0]], dtype=np.float32)}


def tutor_reply(status="answered", sources=("iesc106-c001",)):
    return json.dumps({"status": status, "answer": "Because of inertia.",
                       "sources_used": list(sources)})


class FakeModel:
    input_tokens = 10
    output_tokens = 5
    calls = 2

    def __init__(self, tutor_text=None, fail=False):
        self.tutor_text = tutor_text or tutor_reply()
        self.fail = fail

    def ask(self, instructions, content, schema):
        if self.fail:
            raise gemini.ProviderError("Gemini did not respond in time")
        if "clear" in schema["properties"]:
            return json.dumps({"clear": True, "standalone_question": "What is inertia?",
                               "clarification": "", "search_words": "inertia"})
        return self.tutor_text

    def embed_query(self, text):
        return [1.0, 0.0]


class CheckTests(unittest.TestCase):
    def test_invented_or_missing_citation_is_rejected(self):
        for reply in [tutor_reply(sources=["made-up"]), tutor_reply(sources=[]),
                      "not json"]:
            with self.subTest(reply=reply), self.assertRaises(BadModelOutput):
                tutor.check(reply, [PIECE])

    def test_long_answers_links_and_page_numbers_are_rejected(self):
        for text in ["word " * 300, "See https://example.com", "It is on page 12.",
                     "As iesc106-c001 says."]:
            reply = json.dumps({"status": "answered", "answer": text,
                                "sources_used": ["iesc106-c001"]})
            with self.subTest(text=text[:30]), self.assertRaises(BadModelOutput):
                tutor.check(reply, [PIECE])

    def test_unsupported_answers_carry_no_citations(self):
        self.assertEqual(tutor.check(tutor_reply("unsupported"), [PIECE])[2], [])


class ApiTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = Store(Path(folder.name) / "test.db")
        self.model = FakeModel()
        main.app.dependency_overrides = {
            main.get_store: lambda: self.store,
            main.get_model: lambda: (lambda: self.model),
        }
        for patcher in [patch("main.get_index", lambda: INDEX),
                        patch("main.LOG", Path(folder.name) / "log.jsonl")]:
            patcher.start()
            self.addCleanup(patcher.stop)
        self.client = TestClient(main.app)
        self.session = self.store.new_session("STU_001")

    def chat(self, student="STU_001"):
        return self.client.post("/chat", json={
            "student_id": student, "session_id": self.session,
            "message": "What is inertia?", "mode": "learn"})

    def test_answer_has_a_real_citation_and_is_saved(self):
        body = self.chat().json()
        self.assertEqual(body["status"], "answered")
        self.assertIn("PDF page 1", body["citations"][0]["label"])
        self.assertEqual(len(self.store.messages("STU_001", self.session)), 2)

    def test_another_student_cannot_use_the_session(self):
        self.assertEqual(self.chat(student="STU_002").status_code, 404)
        with self.assertRaises(NotFound):
            self.store.messages("STU_002", self.session)

    def test_provider_failure_is_reported_and_not_saved(self):
        self.model = FakeModel(fail=True)
        body = self.chat().json()
        self.assertEqual(body["status"], "error")
        self.assertIn("ProviderError", body["diagnostics"]["error"])
        self.assertEqual(self.store.messages("STU_001", self.session), [])

    def test_fake_citation_becomes_an_error(self):
        self.model = FakeModel(tutor_text=tutor_reply(sources=["made-up"]))
        self.assertEqual(self.chat().json()["status"], "error")

    def test_missing_evidence_widens_the_search_only_once(self):
        model = FakeModel(tutor_text=tutor_reply("not_covered", sources=[]))
        asked = []
        real_ask = model.ask
        model.ask = lambda i, c, s: asked.append(s) or real_ask(i, c, s)
        self.model = model
        self.assertEqual(self.chat().json()["status"], "not_covered")
        self.assertEqual(len(asked), 3)  # context, tutor, one retry

    def test_unknown_mode_is_refused(self):
        response = self.client.post("/chat", json={
            "student_id": "STU_001", "session_id": self.session,
            "message": "hi", "mode": "cheat"})
        self.assertEqual(response.status_code, 422)

    def test_synthetic_history_is_loaded(self):
        self.assertEqual(len(self.store.messages("STU_003", "STU_003_S02")), 15)


if __name__ == "__main__":
    unittest.main()
