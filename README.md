<div align="center">

# ✏️ BIKI

### An adaptive physics tutor for Class 9 · Motion and Forces

*It remembers the conversation, shows where every answer came from, and notices what you keep getting wrong.*

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-frontend-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-flash--lite-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)

![Tests](https://img.shields.io/badge/tests-41%20passing-brightgreen)
![Level 1](https://img.shields.io/badge/Level%201%20benchmark-9%2F9-brightgreen)
![Level 2](https://img.shields.io/badge/Level%202%20benchmark-6%2F6-brightgreen)
![Pipeline](https://img.shields.io/badge/pipeline-fixed%2C%20not%20agentic-orange)

**[🚀 Live demo](https://biki-tutor.onrender.com/)** · [📊 Evaluation](eval/REPORT.md) · [🧠 All decisions](DECISIONS.md) · [🤖 AI usage](AI_USAGE.md)

<img src="docs/screenshots/chat-and-diagnostics.jpg" alt="A cited answer about rocket thrust, with the AI diagnostics panel beside it" width="850">

</div>

## 🚀 Live demo

**<https://biki-tutor.onrender.com/>**

| | |
|--|--|
| **Username** | anything, for example `demo` |
| **Password** | `TYPE-YOUR-PASSWORD-HERE` |

> [!IMPORTANT]
> **Please give it time to load.** The free server sleeps when idle, so the first visit can take a minute or more. If the learning report is empty, open the **Learning** tab and press **Analyse past answers**. Chats and reports reset when the server restarts.

## ✨ What it does

| | Feature | In one line |
|--|---------|-------------|
| 💬 | **Remembers context** | "How does *that* give a rocket thrust?" is understood from the earlier turn |
| 📚 | **Cites its sources** | NCERT pages and checked web sources, clearly labelled apart |
| 🎭 | **Three modes** | Learn explains, Challenge makes you think first, Research explores real uses |
| 🙋 | **Asks when unsure** | A vague question gets a question back, not a guess |
| 🛑 | **Knows its limits** | Says "not in our sources" or declines off-topic and unsafe requests |
| 🔍 | **Shows its working** | Latency, tokens, retrieved passages and scores |
| 📈 | **Tracks misconceptions** | From suspected to recurring, improving and resolved, with your own words as evidence |

## 📸 Screens

<table>
<tr>
<td width="50%" align="center"><img src="docs/screenshots/welcome.jpg" alt="Welcome screen with starter questions"><br><b>Welcome</b><br>Starter questions for each mode</td>
<td width="50%" align="center"><img src="docs/screenshots/learning-report.jpg" alt="Learning report with next step and misconceptions"><br><b>Learning report</b><br>Next step, misconceptions and concept history</td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/screenshots/answer-check.jpg" alt="A wrong answer being explained"><br><b>Answer check</b><br>A verdict, the quoted evidence and why</td>
<td width="50%" align="center"><img src="docs/screenshots/error-retry.jpg" alt="Error message with a Retry button"><br><b>When something breaks</b><br>The message is kept, with Retry</td>
</tr>
</table>

## 🏗️ How it works

```mermaid
flowchart LR
  UI[🖥️ React screen] -->|/api| API[⚙️ FastAPI]
  API --> C[1 · Understand or ask]
  C --> R[2 · Search]
  R --> T[3 · Answer]
  T --> K[4 · Check citations]
  K --> API
  ING[ingest.py, run once] --> IDX[(158 passages)]
  IDX --- R
  API --> DB[(SQLite)]
  API --> E[Judge a student's answer]
  E --> L[Rules build the report]

  classDef ui fill:#a9e3dc,stroke:#1b1b1b,color:#1b1b1b
  classDef step fill:#edf1bf,stroke:#1b1b1b,color:#1b1b1b
  classDef data fill:#e3c9ee,stroke:#1b1b1b,color:#1b1b1b
  classDef learn fill:#ffd4cc,stroke:#1b1b1b,color:#1b1b1b
  class UI,API ui
  class C,R,T,K step
  class IDX,DB,ING data
  class E,L learn
```

| Step | What happens | Possible outcome |
|------|--------------|------------------|
| 1 · Understand | Rewrites follow-ups into a full question and adds textbook search terms | `clarify` |
| 2 · Search | Up to 4 textbook and 2 supplementary passages, by cosine similarity | |
| 3 · Answer | Learn, Challenge or Research, from those passages only | `unsupported` |
| Fallback | If evidence is missing, search wider **once** | `not_covered` |
| 4 · Check | Cited IDs must be retrieved ones; no links or page numbers; length limit | one retry, then `error` |

> [!TIP]
> The model only names source IDs. **Code builds the references**, so a reference cannot be invented.

## 🧠 Key decisions

| Decision | Instead of | Why | What it costs |
|----------|-----------|-----|---------------|
| Fixed pipeline in plain Python | Agents, LangGraph, ADK | Same steps every time; easy to test and explain | It cannot invent new steps |
| One bounded fallback | An agent that loops | Predictable time and cost | It cannot fetch sources it does not have |
| Say "not covered" | Answer from model memory | No unsupported claims | Some real questions stay unsolved |
| NumPy over a local file | pgvector, Vector Search | 158 passages; nothing to install | Would not suit a large library |
| Model judges, **code** decides status | Model writes the whole report | Every status can be explained and tested | The rules are simple |
| Closed list of misconceptions | Free-text labels | Repeats can be counted | Mistakes outside the list are missed |
| Every judgement quotes the student | Trusting the model | No diagnosis without visible evidence | A bad quote fails the request |
| Own-words notes from web sources | Copying pages | Reuse licences were mostly not shown | Less detail |

## 🛠️ How we got here

What broke, and what changed because of it:

| 😬 What went wrong | 💡 What changed |
|--------------------|-----------------|
| "Why do I fall forward when a bus brakes?" missed the textbook's inertia passage, twice | The question and textbook search words are now searched **separately**, keeping the best score |
| Research mode refused to discuss a hypothesis | A research-mode rule was added |
| A strict "don't generalise" rule refused to name an Indian rocket | The rule was relaxed |
| An honest quote containing a "−" sign failed the quote check | Look-alike characters are normalised, with a test |
| Retry did not reload chat history | Fixed on the screen |
| The IIHS lesson says longer stopping time reduces *impulse* | Our note states the correct version: it reduces the average **force** |
| The deploy server could not verify NCERT's certificate and downloads were cut off | Downloads resume, and a file is kept only if its SHA-256 matches |

**Considered and left out:** image, PDF and voice input (not in the marking rubric, and time was short), and GraphRAG (a next step).

## 📊 Results

### Level 1 · real model calls

| Measure | Result |
|---------|--------|
| Benchmark cases | ✅ **9 / 9** |
| Expected reply type | ✅ **24 / 24** turns |
| Relevant passage retrieved and cited | ✅ **22 / 22** |
| Another student's session blocked | ✅ 1 / 1 |
| Latency, typical (P50) / slow (P95) | ⏱️ 9.2 s / 17.2 s |
| Answers read by hand | 🟢 20 sound · 🟡 3 minor · 🔴 1 muddled |

### Direct model vs retrieval · 5 questions

| | Direct model | With retrieval |
|--|--------------|----------------|
| Passed word checks | 5/5 | 5/5 |
| Citations | none | all 5 |
| Input tokens | 246 | 10,311 |

**Retrieval did not make these answers more correct.** It made them traceable and kept them to the textbook, at about 40 times the input tokens.

### Level 2

✅ **6 / 6** cases on two runs, covering evaluation, misconception tracking and changing recommendations.

> [!WARNING]
> These are small tests. The checks match words and patterns, the cases and the hand review were done by the same AI assistant that wrote the system, and one probable false positive is known. Details are in the [evaluation report](eval/REPORT.md).

## ⚡ Run it yourself

<details>
<summary><b>Local setup (Windows PowerShell)</b></summary>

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

</details>

<details>
<summary><b>Using the screen</b></summary>

1. Pick a synthetic student, then resume a session or press **+ New session**.
2. Pick **Learn**, **Challenge** or **Research** and ask a question.
3. The **AI diagnostics** tab shows model, latency, tokens and the retrieved passages with scores.
4. **Learning** tab: press **Analyse past answers** (about a minute the first time), then answer the suggested question and watch the report change.

Demonstration scenario: *"What is Newton's third law?"* → *"How does that give a rocket its thrust?"* → *"Does it work where there is no air?"* → *"Which Indian rocket uses this?"*

</details>

<details>
<summary><b>Tests and benchmarks</b></summary>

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

</details>

<details>
<summary><b>Hosting on Render</b></summary>

[render.yaml](render.yaml) describes one free web service. The build downloads the textbook from NCERT and creates the index; [backend/serve.py](backend/serve.py) serves the screen and the API behind a shared password.

1. In Render choose **New > Blueprint** and connect this repository.
2. When asked, enter `GEMINI_API_KEY` and `APP_PASSWORD`.
3. Open the service address. Any username works; the password is `APP_PASSWORD`.

The shared password only keeps strangers out; it does not separate students.

</details>

## 🔌 API

Interactive documentation when running locally: <http://localhost:8000/docs>

| Method and path | Body or query | Returns |
|-----------------|---------------|---------|
| `GET /students` | | Students and their session IDs |
| `POST /sessions` | `student_id` | `session_id` |
| `GET /sessions/{id}/messages` | `?student_id=` | History; 404 if the session is another student's |
| `POST /chat` | `student_id`, `session_id`, `message`, `mode` | Reply (below) |
| `POST /students/{id}/analyze` | | Judges unjudged dataset answers; returns the report |
| `POST /answers` | `student_id`, `session_id`, `question`, `answer` | `evaluation` and updated `report` |
| `GET /students/{id}/report` | | Learning Intelligence Report |

<details>
<summary><b>Reply shape and structured model outputs</b></summary>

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

All model replies must follow a JSON schema and are checked again in code.

| Step | Fields | Extra checks |
|------|--------|--------------|
| Context | `clear`, `standalone_question`, `clarification`, `search_words` | Types and non-empty text |
| Tutor | `status`, `answer`, `sources_used` | Known IDs, no links or page numbers, at most 220 words |
| Evaluator | `verdict`, `concept`, `misconception`, `quote`, `explanation`, `sources_used` | Closed lists; the quote must appear in the student's answer |

</details>

## 📈 Level 2 method

The model judges one answer at a time. Plain rules in [learning.py](backend/learning.py) decide the rest, and observations are only ever added.

| Evidence | Misconception status |
|----------|----------------------|
| Seen once | 🟡 suspected |
| Seen twice or more | 🔴 recurring |
| Then one correct answer on that concept | 🔵 improving |
| Then two | 🟢 resolved |

The next step goes to a recurring mistake first, then a suspected one, then the weakest concept. Concepts and misconceptions are a closed, hand-written list in [taxonomy.py](backend/taxonomy.py).

## ⚙️ Model and configuration

| Setting | Value |
|---------|-------|
| Chat model | `gemini-3.5-flash-lite` (change with `GEMINI_MODEL` in `.env`), temperature 0.2 |
| Embedding model | `gemini-embedding-001` |
| Timeout and retry | 30 s; two retries on 429, 500, 503, 504 |
| Chunking | Whole sentences, up to 180 words, up to 40 overlapping |
| History used | Last 6 messages, 500 characters each |

Requests are logged to `logs/requests.jsonl` with model, latency, tokens, errors and passage IDs, without message text.

## 📚 Sources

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

**Sticker art:** the images in `frontend/public/stickers/`, also visible in the screenshots, are not my work (they appear to be the "Flork" meme character) and no licence for them is claimed. They are used only to illustrate this non-commercial demo. Delete the folder and the screen uses a character drawn in code.

## ☁️ Mapping to Google Cloud (not implemented)

| Local | On GCP | Change needed |
|-------|--------|---------------|
| Gemini API with a key | Vertex AI Gemini | Client construction in `gemini.py` |
| `gemini-embedding-001` | The same model on Vertex AI | Same file; rebuild the index |
| `chunks.json` + `vectors.npy` | Cloud SQL for PostgreSQL with pgvector, or Vertex AI Vector Search | Replace `retrieve.py` and the save step in `ingest.py` |
| SQLite | Cloud SQL | Replace `store.py` |
| uvicorn and Vite | Cloud Run for the API; built frontend on Cloud Storage | Containers and routing for `/api` |
| `.env` | Secret Manager and a service account | No key in images |
| `logs/` | Cloud Logging | Write to standard output |

Docker is not provided. **Real login and authorisation must be added before any real use:** today anyone with the demo password can choose any student.

**Approximate model cost:** an average benchmark turn used about 2,360 input and 170 output tokens. At the Gemini API paid price for `gemini-3.5-flash-lite` seen on 8 December 2026 ($0.30 per million input, $2.50 per million output, [pricing page](https://ai.google.dev/gemini-api/docs/pricing)), that is about **$0.0011 per turn, or $1.10 per 1,000 turns**. Embedding costs are small and not included. Vertex AI, Cloud Run, Cloud SQL and storage were not estimated.

## 🚧 Limitations and next steps

- Nothing verifies that every sentence is supported by its cited source.
- Conservation of momentum has no source, so the sticking-carts question is `not_covered`.
- Level 2 verdicts vary between runs, and at least one false positive is known.
- Replies often take 10 seconds or more.
- Page numbers are PDF page numbers. Equations and figures extract badly.
- Prompt-based guardrails were each tried once; they are not guarantees.
- No login. The student selector is not security.

**Next:** harder benchmark questions, a measured minimum retrieval score, a sentence-level support check, and a concept graph to link related ideas during retrieval.
