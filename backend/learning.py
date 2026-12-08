"""Level 2: plain rules that turn stored judgements into a learning report.

No model calls and no made-up scores. Every status can be traced to the
observations listed with it, and observations are never changed or deleted.
"""

import json
from pathlib import Path

from taxonomy import CONCEPTS, MISCONCEPTIONS, RESOURCE_TAGS

DATA = Path(__file__).parent.parent / "data"


def misconception_status(observations, name):
    """observations are oldest first. Returns None if never seen."""
    seen = [i for i, o in enumerate(observations) if o["misconception"] == name]
    if not seen:
        return None
    concept = MISCONCEPTIONS[name][0]
    # Correct answers on the same concept given after the last time it appeared
    correct_since = sum(
        o["concept"] == concept and o["verdict"] == "correct"
        for o in observations[seen[-1] + 1:]
    )
    if correct_since >= 2:
        status = "resolved"
    elif correct_since == 1:
        status = "improving"
    elif len(seen) >= 2:
        status = "recurring"
    else:
        status = "suspected"  # one answer is not enough to call it a pattern
    return {
        "id": name, "idea": MISCONCEPTIONS[name][1], "concept": concept,
        "status": status, "times_seen": len(seen),
        "correct_since": correct_since,
        "evidence": [observations[i] for i in seen],
    }


def understanding(observations):
    """A word, not a score, for one concept's observations."""
    judged = [o["verdict"] for o in observations
              if o["verdict"] != "insufficient_evidence"]
    if not judged:
        return "not enough evidence"
    if judged[-1] == "incorrect":
        return "needs work"
    if judged[-1] == "correct":
        return "secure so far" if judged[-2:] == ["correct", "correct"] else "shown once"
    return "developing"


def resource_for(concept):
    items = json.loads((DATA / "recommended_resources.json").read_text(encoding="utf-8"))
    return next((i for i in items if i["concept"] == RESOURCE_TAGS[concept]), None)


def recommend(observations, misconceptions, concepts):
    """The most urgent next step, with the reason for choosing it."""
    def step(concept, activity, question, reason):
        return {"concept": concept, "activity": activity, "question": question,
                "reason": reason, "resource": resource_for(concept)}

    for status in ("recurring", "suspected", "improving"):
        found = [m for m in misconceptions if m["status"] == status]
        if found:
            m = found[-1]  # the one that appeared most recently comes last
            _, idea, activity, question = MISCONCEPTIONS[m["id"]]
            return step(m["concept"], activity, question,
                        f"'{idea}' is {status}: seen {m['times_seen']} time(s), "
                        f"{m['correct_since']} correct answer(s) since.")

    for wanted, activity, ask in [
        ("needs work", "Re-read the textbook idea, then solve one example.",
         "Explain the main idea of {} in your own words with an example."),
        ("developing", "Practise explaining why, not only the result.",
         "Give an example about {} and explain why it works."),
        ("not enough evidence", "Say what you do know, even if unsure.",
         "What can you tell me about {}?"),
        ("shown once", "Try the same idea in a new situation.",
         "Describe a new everyday situation that shows {}."),
    ]:
        for concept in concepts:
            if concept["level"] == wanted:
                name = concept["name"].lower()
                return step(concept["id"], activity, ask.format(name),
                            f"{concept['name']} is '{wanted}' from "
                            f"{concept['answers']} answer(s).")

    if observations:
        return step("momentum", "Stretch task: predict, then test with a simulation.",
                    "What happens to total momentum when two carts collide and stick?",
                    "Every concept answered so far is secure.")
    return None


def build_report(student_id, observations):
    misconceptions = sorted(
        filter(None, (misconception_status(observations, n) for n in MISCONCEPTIONS)),
        key=lambda m: m["evidence"][-1]["id"],
    )
    concepts = []
    for concept_id, name in CONCEPTS.items():
        mine = [o for o in observations if o["concept"] == concept_id]
        if mine:
            concepts.append({"id": concept_id, "name": name,
                             "level": understanding(mine), "answers": len(mine),
                             "history": mine})
    return {
        "student_id": student_id,
        "answers_judged": len(observations),
        "concepts": concepts,
        "misconceptions": misconceptions,
        "next_step": recommend(observations, misconceptions, concepts),
    }
