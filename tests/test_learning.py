"""Level 2 rules and the evaluator's checks. No model calls."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

import evaluator
import learning
from context import BadModelOutput


def seen(n, verdict, misconception="none", concept="third_law"):
    return {"id": n, "verdict": verdict, "misconception": misconception,
            "concept": concept, "quote": "q", "explanation": "e", "sources": []}


AIR = "third_law_needs_air"


class RuleTests(unittest.TestCase):
    def status(self, *observations):
        return learning.misconception_status(list(observations), AIR)["status"]

    def test_status_changes_with_new_evidence(self):
        wrong = [seen(1, "incorrect", AIR), seen(2, "incorrect", AIR)]
        self.assertEqual(self.status(wrong[0]), "suspected")
        self.assertEqual(self.status(*wrong), "recurring")
        self.assertEqual(self.status(*wrong, seen(3, "correct")), "improving")
        self.assertEqual(self.status(*wrong, seen(3, "correct"), seen(4, "correct")),
                         "resolved")

    def test_history_is_kept_after_it_is_resolved(self):
        history = [seen(1, "incorrect", AIR), seen(2, "correct"), seen(3, "correct")]
        report = learning.build_report("S", history)
        self.assertEqual(len(report["concepts"][0]["history"]), 3)
        self.assertEqual(report["misconceptions"][0]["evidence"][0]["id"], 1)

    def test_correct_answer_on_another_concept_does_not_count(self):
        self.assertEqual(self.status(seen(1, "incorrect", AIR),
                                     seen(2, "correct", concept="momentum")), "suspected")

    def test_numerical_slip_is_not_a_misconception(self):
        report = learning.build_report("S", [seen(1, "incorrect", concept="acceleration")])
        self.assertEqual(report["misconceptions"], [])
        self.assertEqual(report["concepts"][0]["level"], "needs work")

    def test_different_evidence_gives_different_next_steps(self):
        a = learning.build_report("A", [seen(1, "incorrect", AIR)])
        b = learning.build_report("B", [seen(1, "correct"), seen(2, "correct")])
        self.assertNotEqual(a["next_step"]["question"], b["next_step"]["question"])

    def test_no_answers_means_no_recommendation(self):
        self.assertIsNone(learning.build_report("S", [])["next_step"])


class CheckTests(unittest.TestCase):
    ANSWERS = [{"question": "q", "answer": "It needs air to push on."}]

    def reply(self, **changes):
        result = {"turn": 1, "verdict": "incorrect", "concept": "third_law",
                  "misconception": AIR, "quote": "needs air", "explanation": "e",
                  "sources_used": ["made-up"], **changes}
        return json.dumps({"results": [result]})

    def test_quote_must_come_from_the_student(self):
        with self.assertRaises(BadModelOutput):
            evaluator.check(self.reply(quote="rockets are magic"), self.ANSWERS, [])

    def test_quote_may_differ_only_in_typing(self):
        answers = [{"question": "q", "answer": "(10 − 2)/4 = 2 m/s²."}]
        reply = self.reply(quote="(10 - 2)/4 = 2 m/s2")
        self.assertEqual(len(evaluator.check(reply, answers, [])), 1)

    def test_invented_sources_are_removed(self):
        self.assertEqual(evaluator.check(self.reply(), self.ANSWERS, [])[0]["sources"], [])

    def test_correct_answer_cannot_carry_a_misconception(self):
        result = evaluator.check(self.reply(verdict="correct"), self.ANSWERS, [])[0]
        self.assertEqual(result["misconception"], "none")

    def test_missing_or_unknown_results_are_rejected(self):
        for bad in ['{"results": []}', "no", self.reply(concept="optics")]:
            with self.subTest(bad=bad), self.assertRaises(BadModelOutput):
                evaluator.check(bad, self.ANSWERS, [])


if __name__ == "__main__":
    unittest.main()
