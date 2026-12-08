# BIKI: Adaptive Learning Intelligence Engine

A Class 9 physics tutor for **Motion** and **Forces**. It keeps conversation context, answers from NCERT and checked supplementary sources with references, and (Level 2) tracks what a learner seems to misunderstand and suggests a next step.

- Python + FastAPI backend, React + TypeScript frontend
- Gemini for answers and embeddings
- A **fixed pipeline in plain Python**, not agentic
- Evaluation: [eval/REPORT.md](eval/REPORT.md) · Design decisions: [DECISIONS.md](DECISIONS.md) · AI usage: [AI_USAGE.md](AI_USAGE.md)

## Live demo

**<https://biki-tutor.onrender.com/>**

- **Username:** anything, for example `demo`
- **Password:** `TYPE-YOUR-PASSWORD-HERE`

**Please give it time to load.** The free server sleeps when idle, so the first visit can take a minute or more. If the learning report is empty, open the **Learning** tab and press **Analyse past answers**. Chats and reports reset when the server restarts.

## Architecture

```mermaid
flowchart LR
  UI[React screen] -->|/api| API[FastAPI main.py]
  API --> DB[(SQLite: chats and observations)]
  API --> C[1. context.py: resolve or ask]
  C --> R[2. retrieve.py: NumPy search]
  R --> T[3. tutor.py: scope and answer]
  T --> K[4. check: citations and format]
  K --> API
  R --- IDX[(chunks.json + vectors.npy)]
  ING[ingest.py, run once] --> IDX
  API --> E[evaluator.py: judge an answer]
  E --> L[learning.py: rules and report]
  C & T & E -.-> G[gemini.py]
```

| Step | What happens | Possible outcome |
|------|--------------|------------------|
| Context | Rewrites follow-ups ("that", "it") into a full question and adds textbook search terms | `clarify` if the meaning is unclear |
| Retrieval | Up to 4 textbook and 2 supplementary pieces, by cosine similarity | |
| Tutor | Answers in Learn, Challenge or Research mode from those pieces only | `unsupported` for off-topic or unsafe |
| Fallback | If evidence is missing, searches wider **once** | `not_covered` |
| Check | Cited IDs must be retrieved ones; no links or page numbers in the text; length limit | One retry, then `error` |

The model names source IDs only. **Code builds the references**, so a reference cannot be invented.

## Setup (Windows PowerShell)

Needs Python 3.12, Node 22 and a [Gemini API key](https://aistudio.google.com/apikey). On macOS or Linux use `.venv/bin/python` and `cp`.

**1. Backend packages**

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

**2. Key.** Copy the example file, then put your key in `.env`.

```powershell
Copy-Item .env.example .env
```

**3. Textbook.** The textbook is not in this repository. Download these two files into `data\sources\` (create the folder), keeping their names:

- [iesc104.pdf](https://ncert.nic.in/textbook/pdf/iesc104.pdf): Chapter 4, Describing Motion Around Us
- [iesc106.pdf](https://ncert.nic.in/textbook/pdf/iesc106.pdf): Chapter 6, How Forces Affect Motion

**4. Build the search index** (about 1 to 3 minutes; "busy, retrying" messages are normal on the free tier)

```powershell
.venv\Scripts\python.exe backend\ingest.py
```

**5. Run the backend** (keep this window open)

```powershell
.venv\Scripts\python.exe -m uvicorn main:app --app-dir backend --port 8000
```

**6. Run the screen** in a second window

```powershell
npm --prefix frontend install
```

```powershell
npm --prefix frontend run dev
```

Open <http://localhost:5173>.

## Using the screen

1. Pick a synthetic student, then resume a session or press **+ New session**.
2. Pick **Learn**, **Challenge** or **Research** and ask a question.
3. The **AI diagnostics** tab on the right shows model, latency, tokens and the retrieved pieces with scores.
4. **Learning** tab: press **Analyse past answers** (about a minute the first time), then answer the suggested question and watch the report change.

Try the demonstration scenario: *"What is Newton's third law?"* → *"How does that give a rocket its thrust?"* → *"Does it work where there is no air?"* → *"Which Indian rocket uses this?"*

## Hosted demo on Render (optional)

[render.yaml](render.yaml) describes one free web service. The build downloads the textbook from NCERT and creates the index; [backend/serve.py](backend/serve.py) serves the screen and the API behind a shared password.

1. In Render choose **New > Blueprint** and connect this repository.
2. When asked, enter `GEMINI_API_KEY` and `APP_PASSWORD`.
3. Open the service address. Any username works; the password is `APP_PASSWORD`.

The shared password only keeps strangers out; it does not separate students. On the free plan the service sleeps when idle, and chats and reports are lost on restart.

**Sticker art:** the images in `frontend/public/stickers/` are not my work (they appear to be the "Flork" meme character) and no licence for them is claimed. They are used only to illustrate this non-commercial demo. Delete the folder and the screen uses a character drawn in code.

## API

Interactive documentation: <http://localhost:8000/docs>

| Method and path | Body or query | Returns |
|-----------------|---------------|---------|
| `GET /students` | | Students and their session IDs |
| `POST /sessions` | `student_id` | `session_id` |
| `GET /sessions/{id}/messages` | `?student_id=` | History; 404 if the session is another student's |
| `POST /chat` | `student_id`, `session_id`, `message`, `mode` | Reply (below) |
| `POST /students/{id}/analyze` | | Judges unjudged dataset answers; returns the report |
| `POST /answers` | `student_id`, `session_id`, `question`, `answer` | `evaluation` and updated `report` |
| `GET /students/{id}/report` | | Learning Intelligence Report |

`POST /chat` reply:

```json
{
  "status": "answered | clarify | not_covered | unsupported | error",
  "answer": "text",
  "standalone_question": "what the system understood, or null",
  "citations": [{"id": "", "type": "textbook | supplementary", "label": "", "url": ""}],
  "resources": [{"type": "", "title": "", "url": "", "why": "", "safety_note": ""}],
  "retrieved": [{"id": "", "type": "", "score": 0.0, "excerpt": ""}],
  "diagnostics": {"model": "", "embedding_model": "", "latency_ms": 0,
                  "input_tokens": 0, "output_tokens": 0, "model_calls": 0, "error": null}
}
```

`model_calls` counts every request to Gemini, including embeddings and retries.

## Structured model outputs

All model replies must follow a JSON schema and are checked again in code.

| Step | Fields | Extra checks |
|------|--------|--------------|
| Context | `clear`, `standalone_question`, `clarification`, `search_words` | Types and non-empty text |
| Tutor | `status`, `answer`, `sources_used` | Known IDs, no links or page numbers, at most 220 words |
| Evaluator | `verdict`, `concept`, `misconception`, `quote`, `explanation`, `sources_used` | Closed lists; the quote must appear in the student's answer |

## Level 2 method

The model judges one answer at a time. Plain rules in `learning.py` decide the rest, and observations are only ever added.

| Evidence | Misconception status |
|----------|----------------------|
| Seen once | suspected |
| Seen twice or more | recurring |
| Then one correct answer on that concept | improving |
| Then two | resolved |

The next step goes to a recurring mistake first, then a suspected one, then the weakest concept. Concepts and misconceptions are a closed, hand-written list in `taxonomy.py`.

## Model and configuration

| Setting | Value |
|---------|-------|
| Chat model | `gemini-3.5-flash-lite` (change with `GEMINI_MODEL` in `.env`), temperature 0.2 |
| Embedding model | `gemini-embedding-001` |
| Timeout and retry | 30 s; two retries on 429, 500, 503, 504 |
| Chunking | Whole sentences, up to 180 words, up to 40 overlapping |
| History used | Last 6 messages, 500 characters each |

Requests are logged to `logs/requests.jsonl` with model, latency, tokens, errors and piece IDs, without message text.

## Sources

**Primary:** NCERT, Class 9 Science (*Exploration*), Chapters 4 and 6, from ncert.nic.in. The downloaded files are dated April 2026 (modified May 2026). No edition year was found in their extracted text. Accessed 8 December 2026.

**Supplementary** (short notes written in our own words, in [data/knowledge_sources.json](data/knowledge_sources.json), accessed 8 December 2026):

| Source | Date shown |
|--------|-----------|
| [NASA Glenn: Rocket Thrust](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/rocket-thrust) | Updated 24 June 2024 |
| [ISRO: LVM3](https://www.isro.gov.in/GSLVmk3_CON.html) | None |
| [Montana Driver Education: How Seat Belts Work](https://opifiles.mt.gov/portals/182/Page%20Files/Driver%20Education/Curriculum/Module%202%20all%20files/2.1-How-Seat-Belts-Work.pdf) (based on HowStuffWorks) | File 2006, modified 2013 |
| [IIHS: Egg Crash lesson](https://classroom.iihs.org/wp-content/uploads/2019/03/Egg-Crash_Teacher.pdf) | File 2018 |
| [US Department of Energy: EV technology](https://www.energy.gov/femp/articles/federal-fleet-training-electric-vehicle-technology-overview) | 28 June 2022 |

Links to simulations, videos and activities (PhET, PBS, IIHS, NASA, ComPADRE) are in [data/recommended_resources.json](data/recommended_resources.json). They are shown, never quoted.

**Student data:** `data/student_interactions.json` is the synthetic file supplied with the assessment. No real student data is used.

## Tests and evaluation

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests
```

Tests use a fake model and need no key. The benchmarks call the real model:

```powershell
.venv\Scripts\python.exe eval\run_eval.py
```

```powershell
.venv\Scripts\python.exe eval\run_eval_level2.py
```

## Choices that differ from the preferred stack

| Preferred | Used | Why |
|-----------|------|-----|
| pgvector or Vertex AI Vector Search | NumPy over a local file | 158 pieces; nothing to install; the search is a few lines. Does not suit a large library |
| LangGraph or ADK | Native Python | The steps never change |
| Docker | Not provided | Time; local setup is the six steps above |

## Mapping to Google Cloud (not implemented)

| Local | On GCP | Change needed |
|-------|--------|---------------|
| Gemini API with a key | Vertex AI Gemini | Client construction in `gemini.py` |
| `gemini-embedding-001` | The same model on Vertex AI | Same file; rebuild the index |
| `chunks.json` + `vectors.npy` | Cloud SQL for PostgreSQL with pgvector, or Vertex AI Vector Search | Replace `retrieve.py` and the save step in `ingest.py` |
| SQLite | Cloud SQL | Replace `store.py` |
| uvicorn and Vite | Cloud Run for the API; built frontend on Cloud Storage | Containers and routing for `/api` |
| `.env` | Secret Manager and a service account | No key in images |
| `logs/` | Cloud Logging | Write to standard output |

**Login and authorisation must be added before any deployment:** today anyone using the screen can choose any student.

### Approximate model cost

From the Level 1 benchmark, an average turn used about 2,360 input and 170 output tokens. At the Gemini API paid price for `gemini-3.5-flash-lite` seen on 8 December 2026 ($0.30 per million input, $2.50 per million output, [pricing page](https://ai.google.dev/gemini-api/docs/pricing)), that is about **$0.0011 per turn, or $1.10 per 1,000 turns**. Embedding costs are small and not included. Vertex AI prices and the cost of Cloud Run, Cloud SQL and storage were not estimated.

## Limitations

- Nothing verifies that every sentence is supported by its cited source.
- Conservation of momentum has no source, so the sticking-carts question is `not_covered`.
- Level 2 verdicts vary between runs, and at least one false positive is known.
- Replies often take 10 seconds or more.
- Page numbers are PDF page numbers. Equations and figures extract badly.
- Prompt-based guardrails were each tried once; they are not guarantees.
- No login. The student selector is not security.

Next steps: harder curriculum-specific benchmark questions, a minimum retrieval score based on measurements, a sentence-level support check, and a concept graph to link related ideas during retrieval.
