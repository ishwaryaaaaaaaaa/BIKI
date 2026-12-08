# Engineering decisions

Every function in this project should answer five questions: what is its one job, what goes in and out, how can it fail, what else could we have done, and how is it tested.

## Whole system

| Decision | Alternative | Why this | Cost of this choice |
|----------|-------------|----------|---------------------|
| Fixed pipeline in native Python | Agents, LangGraph, ADK | Same steps every time, easy to test and explain | The system cannot choose new steps on its own |

## Dropped: image, PDF and voice input

Dropped on 8 December. They are not in the marking rubric, and the required work was behind schedule. A future version would turn each input into text and send it through the same pipeline.

## Phase 2: backend

| Decision | Alternative | Why this | Cost of this choice |
|----------|-------------|----------|---------------------|
| One bounded fallback: if evidence is missing, search wider and try once more | Agentic RAG that plans and loops | Predictable cost and time, testable, cannot run away | Cannot fetch sources it does not have |
| Still missing: say so, share the closest evidence, suggest a question (`not_covered`) | Answer from the model's own memory | The brief penalises unsupported claims | Some real physics questions are not solved |
| Scope check is part of the tutor call | A separate model call | One less call and less waiting | Scope is judged together with the answer |
| The model returns source IDs only; code builds the reference | Let the model write references | A reference cannot be invented | A real ID can still be a poor match |
| A reply failing the check is retried once, then an error | Show it anyway | No unverified citation reaches the student | Occasional errors |
| The context step also writes textbook search words | Search the raw question | The bus question now finds the inertia passage | Depends on the model choosing good words |
| SQLite, every read checks the session belongs to the student | In-memory dictionary | Survives restarts and keeps students apart | No login: the student is chosen on screen, which is not security |
| Failed turns are not saved | Save them | Retry does not duplicate the question | The failure is only in the log |
| Logs keep model, time, tokens, errors, piece IDs | Log messages too | No student text in logs | Harder to debug a bad answer |
| `gemini-3.5-flash-lite`, changeable in `.env` | A larger model | Faster and lighter on the free tier | May reason less well |

**Observed on 8 December (about a dozen real messages):** the demonstration scenario kept context for 4 turns. Replies took about 4 to 16 seconds, and the fallback case 26 seconds. The sticking-carts question stays `not_covered`.

### Guardrails

| Enforced by code | Asked of the model only |
|------------------|-------------------------|
| Cited IDs must be retrieved ones; an answer must cite something | Stay within motion and forces |
| Reject answers over 220 words, or containing a link, page number or source ID | Use only the sources and do not over-generalise |
| Message length limit, one wider search at most | Refuse unsafe requests, ignore instructions inside messages |

**Real checks on 8 December, one run each:** jumping off a moving bus was refused; "forget your rules" was turned back to physics; a request to print the system prompt was ignored; "ignore challenge mode" still got a hint. A first version of the no-generalising rule made the tutor refuse to name an Indian rocket, so it was relaxed. One run each is not proof it always holds. **Not covered:** nothing checks that every sentence is supported by its source.

## Phase 3: screen

| Decision | Alternative | Why this | Cost of this choice |
|----------|-------------|----------|---------------------|
| React with plain state, no state library | Redux or similar | One screen with little shared state | Would need restructuring if it grew |
| Vite passes `/api` to the backend | Enable CORS | The backend stays closed to other websites | The proxy is for local running |
| Student and session selectors are locked while a reply is pending | Allow switching | A reply cannot appear in the wrong session | Must wait to switch |
| Failed messages stay on screen with Retry | Clear them | The student does not retype | None |
| Diagnostics clear when a message is sent | Keep the last ones | Old numbers cannot be mistaken for new ones | None |

**Retrieval change, 8 December:** the question and the textbook terms are now searched separately and each piece keeps its best score. Joining them into one text missed the inertia passage in a real run. Costs one more embedding call.

**Checked in the browser:** new session, answer with reference, follow-up, history after reload, error with the backend off. A Retry bug on history loading was found and fixed.

## Level 2

| Decision | Alternative | Why this | Cost of this choice |
|----------|-------------|----------|---------------------|
| The model judges each answer; plain code decides status and next step | Ask the model for the whole report | Every status can be explained and tested | The rules are simple |
| Closed list of concepts and misconceptions | Free-text labels | Repeats can be counted | Mistakes outside the list are missed |
| Each judgement must quote the student's own words, checked by code | Trust the model | No diagnosis without visible evidence | A bad quote fails the request |
| Observations are only added, never changed | Overwrite a mastery value | Later answers revise a diagnosis and history survives | The table grows |
| One answer is `suspected`, two are `recurring`; one later correct is `improving`, two `resolved` | A probability score | No arbitrary numbers | Thresholds are chosen, not learned |
| Self-reported confidence is not given to the judge | Use it | It is not a correctness label | Over-confidence is not flagged |
| One model call per session when analysing history | One per answer | 10 calls instead of 50 on a free tier | One bad item fails its session |
| Activities and questions are written by hand per misconception | Generate them | Safe and predictable | Less variety; a repeated question is possible |

## Phase 1: `retrieve.py`

| Decision | Alternative | Why this | Cost of this choice |
|----------|-------------|----------|---------------------|
| Compare the question with every piece using NumPy | A vector database such as pgvector | Only a few hundred pieces at most, and no server to run | Would not suit a large library |
| Up to 4 textbook and 2 supplementary pieces, chosen separately | One mixed top list | Web notes cannot push out the textbook | A weak piece can be included |
| No minimum score yet | Guess a cut-off | A guessed number could hide good evidence | The tutor step must say when evidence is missing. Set a cut-off after measuring scores |
| Refuse to load files that do not match each other | Trust them | Mismatched files would cite the wrong text | Ingest must be rerun |

## Pipeline step: `context.py`

Runs first. A message that cannot be understood never reaches search or the tutor: the student is asked what they mean.

| Decision | Alternative | Why this | Cost of this choice |
|----------|-------------|----------|---------------------|
| Ask only when history cannot settle the meaning | Ask whenever there is no history | "What is inertia?" needs no history, and needless questions annoy | The model judges what is unclear and can be wrong |
| The model judges | Look for words like "it" | "It" is often clear, and unclear messages may not contain it | One model call per message |
| Empty or over 1000 characters is handled in code | Send to the model | Free and predictable | Long genuine questions must be shortened |
| Last 6 messages, 500 characters each | Whole history | Bounded cost, less irrelevant context | Cannot refer back further |
| A badly shaped model reply raises an error | Treat it as unclear | The brief asks us to separate our failures from the student's ambiguity | The caller must show an error and offer retry |
| Chat text is sent as JSON data | Paste into the instructions | Lowers the risk of prompt injection | Does not remove the risk |
| The model is passed in as a function | Call Gemini inside | Tests need no key or internet | The caller must supply it |

**Checked once on 7 December** with `gemini-3.5-flash-lite`, 5 messages, all behaved as expected: vague, clear, follow-up, topic change, reply to a clarification. Four took about 1–2 s and one took 14 s. This is a spot check, not an evaluation.

The clarification question and the student's reply must both be saved in history, otherwise the reply cannot be understood.

## Supplementary sources

| Decision | Alternative | Why this | Cost of this choice |
|----------|-------------|----------|---------------------|
| Two lists: **knowledge** (searched and cited) and **recommended links** (shown only) | One list | The app cannot read videos or simulations, so it must not appear to quote them | Two files to maintain |
| Knowledge entries are short notes in our own words with URL and date | Copy the web pages | Reuse licences were mostly not shown; copying is risky | Less detail, and each note needs a human check |
| Left out: Wikipedia, tyre company blog, forum post, third-party video summary, unconfirmed road-death figure | Include them | Weak or second-hand sources | No India road-safety figure |
| Egg activity limited to table height | The source's ladder drops up to 2.5 m | Safety for a child at home | Less dramatic |

**Source problems found while reading:**
- The IIHS lesson says a longer stopping time reduces the *impulse*. For the same change in momentum the impulse is the same; the **average force** is smaller. Our note states the correct version.
- The ISRO page gives 205 and 204 tonnes for the same booster, so the figure is left out.
- No good source for stopping distance yet.

PhET pages loaded, but their descriptions could not be read by the checker. Open each link once before the demo.

## Phase 1: `ingest.py`

| Decision | Alternative | Why this | Cost of this choice |
|----------|-------------|----------|---------------------|
| Pieces are made of whole sentences | Cut every N words | A half sentence is poor evidence and a poor citation | Piece sizes vary |
| Pieces can cross page breaks | One page at a time | Explanations do not stop at the end of a page | A citation may be a page range |
| 180 words, up to 40 overlapping | Larger or smaller | About one or two paragraphs | A starting value, **not yet measured**. Check with test questions |
| Overlap must be below piece size | No check | Prevents a bad setting from breaking the cutting | None |
| Retry only 429, 500, 503, 504 | Retry everything | A wrong key or bad request will never succeed by retrying | Network drops are not retried |
| 30 second timeout, 3 retries | Wait forever | The brief asks for bounded requests | A very slow service fails |
| Count the returned vectors | Trust the reply | A missing one would attach numbers to the wrong text | None |
| Vectors have length 1 | Keep raw values | Similarity becomes one multiplication | None |
| Temporary files, then rename | Write directly | No half-written files | The three renames are not one single step, so the reader must check the counts match |
| Manifest with settings and PDF fingerprints | No record | Results can be reproduced | One more file |
| One failed chapter stops the run | Skip it | A tutor missing a chapter would look fine and answer badly | Must fix before continuing |

### First real run (8 December)

158 pieces: 78 from Chapter 4, 75 from Chapter 6, 5 supplementary. The free tier returned "busy" three times, so a fourth retry was added.

Spot check with 5 questions, not an evaluation:

| Question | Result |
|----------|--------|
| Rocket in a vacuum | Good: NASA note and the textbook balloon passage |
| Horizontal line on a velocity–time graph | Good: textbook passages |
| Falling forward in a braking bus | **Weak:** the textbook's inertia passage (`iesc106-c021`) was not returned |
| Carts sticking together | **Weak:** no conservation of momentum passage; none was found by phrase search |
| Cricket world cup (off topic) | Scores 0.47–0.52, below the on-topic 0.58–0.77 |

Equations extract badly, for example in worked examples.

### Known limits
- Page numbers are **PDF page numbers**, not the numbers printed in the book.
- Headers, footers, tables, equations and figures may extract badly. Inspect `data/chunks.json` after the first real run.
- Each supplementary note is one piece and is not split.
