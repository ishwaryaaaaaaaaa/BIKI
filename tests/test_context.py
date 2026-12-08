"""Tests for context.py using a fake model."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

import context


class FakeModel:
    def __init__(self, reply):
        self.reply = reply
        self.sent = []

    def __call__(self, instructions, content, schema):
        self.sent.append(json.loads(content))
        return self.reply


def reply(clear, question="", clarification=""):
    return json.dumps({"clear": clear, "standalone_question": question,
                       "clarification": clarification})


class ContextTests(unittest.TestCase):
    def test_clear_question_goes_forward(self):
        model = FakeModel(reply(True, question="Give an example of inertia."))
        result = context.understand("Give an example of it", [], model)
        self.assertEqual(result, context.Context(True, "Give an example of inertia."))

    def test_unclear_question_stops_and_asks(self):
        model = FakeModel(reply(False, clarification="What does 'it' mean here?"))
        result = context.understand("Why does it happen?", [], model)
        self.assertEqual(result, context.Context(False, "What does 'it' mean here?"))

    def test_empty_message_does_not_call_the_model(self):
        model = FakeModel(reply(True, question="x"))
        self.assertFalse(context.understand("   ", [], model).clear)
        self.assertEqual(model.sent, [])

    def test_only_recent_history_is_sent(self):
        history = [{"role": "student", "text": f"message {n}"} for n in range(10)]
        model = FakeModel(reply(True, question="x"))
        context.understand("and then?", history, model)
        self.assertEqual([m["text"] for m in model.sent[0]["history"]],
                         [f"message {n}" for n in range(4, 10)])

    def test_bad_reply_is_an_error_not_a_clarification(self):
        for bad in ["not json", "{}", "[]", reply(True, question=""),
                    '{"clear": "yes", "standalone_question": "x", "clarification": "x"}']:
            with self.subTest(bad=bad), self.assertRaises(context.BadModelOutput):
                context.understand("What is force?", [], FakeModel(bad))


if __name__ == "__main__":
    unittest.main()
