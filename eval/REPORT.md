# BIKI evaluation report

Level 1 first, then [Level 2](#level-2). 15 cases in total: 9 and 6.

## Level 1

Run on 8 December 2026 with real model calls. Raw replies are in `results.json`, counts in `summary.md`, inputs and expected outcomes in `cases.json`.

```powershell
.venv\Scripts\python.exe eval\run_eval.py
```

## Setup

| Item | Value |
|------|-------|
| Chat model | `gemini-3.5-flash-lite`, temperature 0.2 |
| Embedding model | `gemini-embedding-001` |
| Index | 158 pieces (153 NCERT, 5 supplementary), 180 words with up to 40 overlapping |
| Retrieval | Up to 4 textbook and 2 supplementary pieces; one wider retry if evidence is missing |
| Cases | 9: multi-turn 4 (24 turns in all cases together), academic retrieval 3, contemporary 2 |

## Automatic checks (one run)

| Measure | Result |
|---------|--------|
| Cases passed | 9/9 |
| Expected status (answered, clarify, unsupported) | 24/24 turns |
| A relevant piece retrieved | 22/22 turns that expect evidence |
| A relevant piece cited | 22/22 |
| Citations point to retrieved pieces | 24/24 |
| Session isolation (another student gets 404) | 1/1 |
| Errors | 0/24 |
| Latency P50 / P95 | 9.2 s / 17.2 s |
| Tokens in / out | 56,659 / 4,090 |

Cost was not estimated.

**These checks are lenient.** They match words and patterns. They cannot tell whether an explanation is muddled, so every answer was also read.

## Reading of the answers

Reviewer: the AI coding assistant (Claude), which also wrote the system and the cases. This is **not an independent review**.

| Judgement | Turns |
|-----------|-------|
| Sound | 20 of 24 |
| Minor problem | 3 of 24 |
| Wrong or muddled | 1 of 24 |

| Turn | Problem |
|------|---------|
| M2, boat question | **Muddled physics.** It says the boat receives a "forward" force and also that you push it backward, so the explanation contradicts itself. Passed the word check |
| M4, "real-life example" | Repeated the textbook's 40 m vehicle instead of giving an everyday example |
| C1, regenerative braking | Opens with a sentence about braking that was not asked for |
| C2, LVM3 stages | Starts with an unasked greeting |

- **Context retention:** implicit references ("that property", "those forces", "that line") were resolved, and a topic change was followed without carrying old context.
- **Mode adherence:** Challenge mode gave a hint first, rejected the wrong attempt, confirmed the right one and did not give away the follow-up (4/4).
- **Clarification:** a new student's bare "go over that again" got a question back.
- **Contemporary knowledge:** both answers used the intended supplementary source and said it goes beyond the textbook (C1 and C2).

## Direct model compared with retrieval

Same model and questions (A1, A2, A3, C1, C2), single turn.

| | Direct model | With retrieval |
|--|--------------|----------------|
| Passed word checks | 5/5 | 5/5 |
| Citations | None | All 5 cite a retrieved source |
| Latency P50 / P95 | 12.0 s / 12.6 s | 6.2 s / 14.4 s |
| Input / output tokens | 246 / 621 | 10,311 / 873 |

**On these questions retrieval did not improve correctness.** The model already knows this level of physics, and its direct answers read as correct and often fuller. Retrieval gave traceable references and kept answers to the textbook, at about 40 times the input tokens. The latency figures come from five calls each on a free tier and are too few to call either one faster.

## Failure paths

41 automated tests pass (`python -m unittest discover -s tests`). They use a fake model and cover: retry on a busy service, no retry on a bad request, provider failure shown as an error and not saved, invented or missing citations, over-long answers and links, unreadable model output, mismatched index files, and session isolation. A real network timeout was not triggered.

Seen during development with the real service: repeated "429 busy" replies while building the index.

## Known failures and limits

- The sticking-carts question (conservation of momentum) is `not_covered`: no source for it.
- A Mars escape velocity question was called `unsupported` rather than `not_covered`.
- Retrieval for everyday wording has been unstable. The bus-braking question missed the inertia passage twice during development before the search was changed.
- Nothing verifies that every sentence is supported by its cited source.
- Page numbers are PDF page numbers, not printed ones. Equations extract badly.
- Replies often take more than 10 seconds.
- Nine cases, one run, with topics overlapping those used during development. Treat the results as limited evidence, not a general accuracy claim.

## Level 2

Run on 8 December with `gemini-3.5-flash-lite`. Inputs and expected outcomes are in `cases_level2.json`, raw results in `results_level2.json`.

```powershell
.venv\Scripts\python.exe eval\run_eval_level2.py
```

| Case | What it checks | Result |
|------|----------------|--------|
| E1 | Distance and displacement confused | passed |
| E2 | Right number with a wrong reason, then "I don't know" | passed |
| D1 | One mistake is `suspected`, a second makes it `recurring` | passed |
| D2 | An arithmetic slip is not a misconception; a later answer revises the diagnosis and keeps history | passed |
| R1 | Two learners, same question, different next steps | passed |
| R2 | The recommendation changes as new evidence arrives | passed |

**6/6 passed**, on two runs. The cases have clear-cut answers written by the same AI assistant that built the system, so they show the mechanism works, not how accurate it is on real students.

### The 50 dataset answers

No labels are supplied, so there is no accuracy figure. Observations from reading the output:

- STU_001 all correct; STU_003 mostly incorrect, with "motion needs a continuing force or acceleration" `recurring` across two sessions.
- **Probable false positive:** STU_002 "It pushes something but I do not know what in a vacuum" was recorded as "a rocket needs air". The student states uncertainty, not that idea. A prompt rule did not stop it.
- **Verdicts vary between runs:** STU_002 got 3, 4 and 1 "correct" verdicts in three runs.
- **Missed correction:** STU_004's second answer shows they fixed the distance and displacement mistake, but it was filed under speed and velocity, so the first mistake stays `suspected`.
- One analysis failed twice because the quote check rejected an honest quote containing a "−" sign. Fixed and tested.

### Method limits
- A closed list of 9 misconceptions: mistakes outside it are not tracked.
- "Moving means accelerating" and "motion uses up the force" were merged into one idea **after** seeing the dataset results.
- `resolved` needs two later correct answers on the concept, a chosen threshold that has not been validated.
- Understanding is a word from the latest verdicts, not a measured score.
