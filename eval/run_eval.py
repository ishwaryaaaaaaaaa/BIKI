"""Run the benchmark on the real model.

From D:\\BIKI:  .venv\\Scripts\\python.exe eval\\run_eval.py

Writes eval/results.json (every raw reply) and eval/summary.md (counts).
Automatic checks are simple word and pattern matches. They are a first filter,
not a judgement of correctness: read the answers too.
"""

import json
import re
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

EVAL = Path(__file__).parent
ROOT = EVAL.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.stdout.reconfigure(encoding="utf-8")

from fastapi.testclient import TestClient

import gemini
import main
import retrieve
from store import Store

PAUSE_SECONDS = 5  # stay inside the free tier's per-minute limit

BASELINE_PROMPT = ("You are a Class 9 physics tutor. Answer clearly for a "
                   "14-year-old, in at most 150 words, in plain text.")
BASELINE_SCHEMA = {"type": "object", "properties": {"answer": {"type": "string"}},
                   "required": ["answer"]}


def words_ok(turn, answer):
    text = answer.lower()
    included = all(any(w in text for w in group) for group in turn.get("include", []))
    excluded = not any(w in text for w in turn.get("exclude", []))
    return included and excluded


def evidence_ok(turn, reply, pieces):
    """Was a relevant piece retrieved, and was one of them cited?"""
    pattern = turn.get("evidence")
    if not pattern:
        return None, None

    def relevant(piece_id):
        return piece_id == pattern or bool(
            re.search(pattern, pieces[piece_id]["text"], re.I))

    return (any(relevant(p["id"]) for p in reply["retrieved"]),
            any(relevant(c["id"]) for c in reply["citations"]))


def run_case(case, client, store, pieces):
    sessions = {}
    turns = []
    for turn in case["turns"]:
        student = turn.get("student", "STU_001")
        if student not in sessions:
            sessions[student] = store.new_session(student)
        reply = client.post("/chat", json={
            "student_id": student, "session_id": sessions[student],
            "message": turn["message"], "mode": turn.get("mode", "learn"),
        }).json()

        retrieved_ok, cited_ok = evidence_ok(turn, reply, pieces)
        ids = {p["id"] for p in reply["retrieved"]}
        result = {
            "message": turn["message"], "student": student,
            "expected_status": turn["status"], "status": reply["status"],
            "status_ok": reply["status"] == turn["status"],
            "words_ok": words_ok(turn, reply["answer"]),
            "evidence_retrieved": retrieved_ok, "evidence_cited": cited_ok,
            "citations_valid": all(c["id"] in ids for c in reply["citations"]),
            "reply": reply,
        }
        result["passed"] = (result["status_ok"] and result["words_ok"]
                            and retrieved_ok is not False)
        turns.append(result)
        print(f"{case['id']} {'PASS' if result['passed'] else 'FAIL'} "
              f"[{reply['status']}] {turn['message']}", flush=True)
        time.sleep(PAUSE_SECONDS)

    isolation = None
    if case.get("isolation_check"):
        response = client.get(f"/sessions/{sessions['STU_004']}/messages",
                              params={"student_id": "STU_005"})
        isolation = response.status_code == 404
    return {"id": case["id"], "category": case["category"], "turns": turns,
            "isolation_ok": isolation,
            "passed": all(t["passed"] for t in turns) and isolation is not False}


def run_baseline(case):
    """The same model and question with no retrieval."""
    turn = case["turns"][0]
    model = gemini.Gemini()
    started = time.perf_counter()
    try:
        answer = json.loads(model.ask(BASELINE_PROMPT, turn["message"],
                                      BASELINE_SCHEMA))["answer"]
        error = None
    except Exception as failure:  # record it and carry on
        answer, error = "", f"{type(failure).__name__}: {failure}"
    time.sleep(PAUSE_SECONDS)
    return {"id": case["id"], "message": turn["message"], "answer": answer,
            "words_ok": bool(answer) and words_ok(turn, answer), "error": error,
            "latency_ms": round((time.perf_counter() - started) * 1000),
            "input_tokens": model.input_tokens, "output_tokens": model.output_tokens}


def rate(values):
    values = [v for v in values if v is not None]
    return f"{sum(values)}/{len(values)}"


def summarise(results, baseline, config):
    turns = [t for case in results for t in case["turns"]]
    latency = [t["reply"]["diagnostics"]["latency_ms"] for t in turns]
    tokens_in = sum(t["reply"]["diagnostics"]["input_tokens"] for t in turns)
    tokens_out = sum(t["reply"]["diagnostics"]["output_tokens"] for t in turns)
    errors = sum(t["status"] == "error" for t in turns)

    lines = [f"# Benchmark summary ({config['run_at']})", "",
             f"Configuration: `{json.dumps(config)}`", "",
             "| Case | Category | Turns passed | Case passed |", "|---|---|---|---|"]
    for case in results:
        lines.append(f"| {case['id']} | {case['category']} | "
                     f"{rate([t['passed'] for t in case['turns']])} | "
                     f"{'yes' if case['passed'] else 'no'} |")
    lines += ["", "| Measure | Result |", "|---|---|",
              f"| Cases passed | {rate([c['passed'] for c in results])} |",
              f"| Expected status | {rate([t['status_ok'] for t in turns])} turns |",
              f"| Relevant evidence retrieved | {rate([t['evidence_retrieved'] for t in turns])} |",
              f"| Relevant evidence cited | {rate([t['evidence_cited'] for t in turns])} |",
              f"| Citations point to retrieved pieces | {rate([t['citations_valid'] for t in turns])} |",
              f"| Session isolation | {rate([c['isolation_ok'] for c in results])} |",
              f"| Latency P50 / P95 | {np.percentile(latency, 50):.0f} / {np.percentile(latency, 95):.0f} ms |",
              f"| Tokens in / out, all turns | {tokens_in} / {tokens_out} |",
              f"| Errors | {errors}/{len(turns)} turns |",
              "", "## With and without retrieval (word checks only)", "",
              "| Case | Direct model | With retrieval |", "|---|---|---|"]
    by_id = {c["id"]: c for c in results}
    for item in baseline:
        rag = by_id[item["id"]]["turns"][0]
        lines.append(f"| {item['id']} | {'pass' if item['words_ok'] else 'fail'} | "
                     f"{'pass' if rag['words_ok'] else 'fail'} |")
    return "\n".join(lines) + "\n"


def main_run():
    cases = json.loads((EVAL / "cases.json").read_text(encoding="utf-8"))["cases"]
    index = retrieve.load_index()
    pieces = {p["id"]: p for p in index["pieces"]}
    folder = Path(tempfile.mkdtemp())  # keeps test chats out of the real database
    store = Store(folder / "eval.db")
    main.app.dependency_overrides = {main.get_store: lambda: store}
    main.LOG = folder / "requests.jsonl"
    client = TestClient(main.app)

    config = {
        "run_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "model": gemini.CHAT_MODEL, "embedding_model": gemini.EMBED_MODEL,
        "temperature": 0.2, "limits": retrieve.LIMITS,
        "chunk_words": index["manifest"]["max_words"],
        "overlap_words": index["manifest"]["overlap_words"],
        "pieces": index["manifest"]["pieces"],
    }
    results = [run_case(case, client, store, pieces) for case in cases]
    baseline = [run_baseline(case) for case in cases if case.get("baseline")]

    (EVAL / "results.json").write_text(json.dumps(
        {"config": config, "cases": results, "baseline": baseline},
        indent=2, ensure_ascii=False), encoding="utf-8")
    summary = summarise(results, baseline, config)
    (EVAL / "summary.md").write_text(summary, encoding="utf-8")
    print("\n" + summary)


if __name__ == "__main__":
    main_run()
