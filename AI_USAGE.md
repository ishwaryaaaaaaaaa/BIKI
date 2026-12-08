# AI usage declaration

## Tools and models

| Tool | Model | Used for |
|------|-------|----------|
| Claude Code (Claude desktop app) | Claude Sonnet 5.5 (`claude-sonnet-5-5`) | Development, see below. Its web-reading subagents checked source links and pricing |
| Gemini API (inside the application) | `gemini-3.5-flash-lite`, `gemini-embedding-001` | Runtime answers, judgements and embeddings |

<!-- TODO before submitting: add any other AI tool you used (for example for the
     source list or the pipeline outline), or delete this comment if none. -->

## Who did what

**AI assistant (Claude Code):** proposed the design and phases; wrote the backend, frontend, tests, benchmark cases and scripts; ran them; reviewed the model's answers; wrote the supplementary notes and these documents.

**Candidate:** set the goal and scope; chose a fixed pipeline over an agentic one; supplied the pipeline outline and the list of supplementary resources; asked for guardrails, clarification handling and recorded engineering decisions; chose what to drop (image, PDF and voice input); downloaded the textbook; managed the API key and commits.

## Verification and its limits

- 41 automated tests and 15 benchmark cases, run with the results in `eval/`.
- The screen was checked in a browser by the assistant.
- The review of answer quality was done by the same assistant that built the system. It is **not independent**.

## Threads and reports

<!-- TODO before submitting -->
- AI thread link: _add if shareable_
- YC Paxel technical report: _add link or file_
