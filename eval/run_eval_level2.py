"""Run the 6 Level 2 cases on the real model.

From D:\\BIKI:  .venv\\Scripts\\python.exe eval\\run_eval_level2.py
Writes eval/results_level2.json.
"""

import json
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

EVAL = Path(__file__).parent
sys.path.insert(0, str(EVAL.parent / "backend"))
sys.stdout.reconfigure(encoding="utf-8")

from fastapi.testclient import TestClient

import gemini
import main
from store import Store


def check(step, body, previous):
    """Return the list of expectations that were not met."""
    evaluation, report = body["evaluation"], body["report"]
    problems = []
    if "verdict" in step and evaluation["verdict"] not in step["verdict"]:
        problems.append(f"verdict {evaluation['verdict']}")
    if "misconception" in step and evaluation["misconception"] != step["misconception"]:
        problems.append(f"misconception {evaluation['misconception']}")
    found = {m["id"]: m["status"] for m in report["misconceptions"]}
    for name, status in step.get("status", {}).items():
        if found.get(name) != status:
            problems.append(f"{name} is {found.get(name)}, expected {status}")
    if "next_concept" in step and report["next_step"]["concept"] != step["next_concept"]:
        problems.append(f"next concept {report['next_step']['concept']}")
    other = step.get("next_differs_from")
    if other and report["next_step"]["question"] == previous[other]["next_step"]["question"]:
        problems.append("same recommendation as the other learner")
    learner = step["learner"]
    if step.get("next_changed") and (
            report["next_step"]["question"] == previous[learner]["next_step"]["question"]):
        problems.append("recommendation did not change")
    if "answers_kept" in step and report["answers_judged"] != step["answers_kept"]:
        problems.append(f"{report['answers_judged']} answers kept")
    return problems


def run_case(case):
    # A fresh database per case, so cases cannot affect each other
    folder = Path(tempfile.mkdtemp())
    store = Store(folder / "eval.db")
    main.app.dependency_overrides = {main.get_store: lambda: store}
    main.LOG = folder / "requests.jsonl"
    client = TestClient(main.app)

    sessions, reports, steps = {}, {}, []
    for step in case["steps"]:
        learner = step["learner"]
        if learner not in sessions:
            sessions[learner] = store.new_session(learner)
        started = time.perf_counter()
        response = client.post("/answers", json={
            "student_id": learner, "session_id": sessions[learner],
            "question": step["question"], "answer": step["answer"]})
        latency = round((time.perf_counter() - started) * 1000)
        if response.status_code != 200:
            steps.append({"answer": step["answer"], "latency_ms": latency,
                          "problems": [f"error {response.status_code}"]})
        else:
            body = response.json()
            problems = check(step, body, reports)
            reports[learner] = body["report"]
            steps.append({"learner": learner, "answer": step["answer"],
                          "evaluation": body["evaluation"],
                          "next_step": body["report"]["next_step"],
                          "latency_ms": latency, "problems": problems})
        result = steps[-1]["problems"]
        print(f"{case['id']} {'PASS' if not result else 'FAIL ' + str(result)}", flush=True)
        time.sleep(5)
    return {"id": case["id"], "category": case["category"], "steps": steps,
            "passed": not any(s["problems"] for s in steps)}


if __name__ == "__main__":
    cases = json.loads((EVAL / "cases_level2.json").read_text(encoding="utf-8"))["cases"]
    results = [run_case(case) for case in cases]
    config = {"run_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
              "model": gemini.CHAT_MODEL, "temperature": 0.2}
    (EVAL / "results_level2.json").write_text(
        json.dumps({"config": config, "cases": results}, indent=2, ensure_ascii=False),
        encoding="utf-8")
    print(f"\nCases passed: {sum(r['passed'] for r in results)}/{len(results)}")
