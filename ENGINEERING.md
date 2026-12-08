# BIKI engineering design

What each phase builds, file by file. Timings and reports are in `PLAN.md`.

## The whole system

```
React screen  →  FastAPI (main.py)  →  pipeline.py  →  Gemini
                        │                   │
                   store.py (SQLite)   retrieve.py (textbook pieces)
```

## Phase 1: textbook search

| File | Job | Takes in | Gives out |
|------|-----|----------|-----------|
| `backend/ingest.py` | Run once to prepare the book | Chapter PDFs, supplementary notes | `data/chunks.json`, `data/vectors.npy` |
| `backend/retrieve.py` | Find the closest pieces | A question | Up to 4 textbook and 2 supplementary pieces, each with its score |

- Confirm the current NCERT Class 9 edition and chapter names before downloading.
- The textbook PDFs and extracted text stay out of Git. The brief forbids redistributing restricted material.

**Done when:** "Why do I fall forward in a bus?" returns the inertia paragraph.

## Phase 2: tutor backend

| File | Job |
|------|-----|
| `backend/gemini.py` | The only place that calls the model: timeout, retry, token count, latency |
| `backend/context.py` | **Built.** Rewrites a follow-up into a full question, or asks the student what they mean |
| `backend/pipeline.py` | Runs the steps in order: context, scope, retrieval, tutor, check |
| `backend/store.py` | Saves sessions and messages, one history per student session |
| `backend/main.py` | The web addresses the screen calls |

| Request | Purpose |
|---------|---------|
| `GET /students` | List students and their sessions |
| `POST /sessions` | Start a new session |
| `GET /sessions/{id}/messages` | Resume a session |
| `POST /chat` | Send a question with a mode |

Every `/chat` reply has the same shape:

- `status`: `answered`, `clarify`, `not_covered`, `unsupported` or `error`
- `answer`: the text
- `citations`: source, page or URL
- `diagnostics`: model, latency, tokens, retrieved piece IDs and scores

**Done when:** a 4-turn conversation keeps its context, and two students never see each other's messages.

**Out of scope:** image, PDF and voice input were dropped on 8 December to protect the required work.

## Phase 3: screen

| File (in `frontend/src`) | Job |
|--------------------------|-----|
| `types.ts` | The shapes of the data from the backend |
| `api.ts` | The only place that calls the backend |
| `App.tsx` | Holds the chosen student, session and mode |
| `Chat.tsx` | Messages, input box, loading, error and retry |
| `Diagnostics.tsx` | Model, latency, tokens, sources |

**Done when:** the demonstration scenario works in the browser.

## Phase 4: Level 2

| File | Job |
|------|-----|
| `backend/evaluator.py` | The model judges one answer: correct, partial, incorrect, correct with flawed reasoning, or not enough evidence |
| `backend/learning.py` | Plain Python rules: misconception status, next activity, report |
| `frontend/src/LearningPanel.tsx` | Shows the report |

Requests: `POST /answers`, `GET /students/{id}/report`.

**Done when:** two students on the same topic get different next activities, and a new answer changes the report.

## Phase 5: testing

| File | Job |
|------|-----|
| `eval/cases.json` | 15 cases with expected outcomes, written before running |
| `eval/run_eval.py` | Runs them, with and without retrieval, and saves raw results |
| `tests/test_pipeline.py` | Failure paths with a fake model: timeout, bad output, fake citation, session isolation |
| `eval/REPORT.md` | The evaluation report |

## Phase 6: submission

`README.md`, `AI_USAGE.md`, GitHub repository, demo video (3 minutes maximum), Paxel report.
