// Level 2: the learning report for one student, and a box to answer the next question

import { useEffect, useRef, useState } from "react";
import { analyzeHistory, getReport, sendAnswer } from "./api";
import Mascot, { type Mood } from "./Mascot";
import type { Observation, Report } from "./types";

const words = (id: string) => id.replaceAll("_", " ");

// How Bouncy reacts to a checked answer: kind, but never praising a wrong one
const REACTION: Record<string, [Mood, string]> = {
  correct: ["cheer", "Fantastic!"],
  partially_correct: ["happy", "Nearly there!"],
  correct_flawed_reasoning: ["confused", "Check the why…"],
  incorrect: ["confused", "Let's look again"],
  insufficient_evidence: ["shrug", "Tell me more?"],
};

// Colour is a second signal only; the word is always written next to it
const TONE: Record<string, string> = {
  correct: "good",
  incorrect: "bad",
  partially_correct: "warn",
  correct_flawed_reasoning: "warn",
  recurring: "bad",
  suspected: "warn",
  improving: "info",
  resolved: "good",
  "needs work": "bad",
  developing: "warn",
  "shown once": "info",
  "secure so far": "good",
};

const Pill = ({ value }: { value: string }) => (
  <span className={`pill ${TONE[value] ?? ""}`}>{words(value)}</span>
);

function Evidence({ items }: { items: Observation[] }) {
  return (
    <ul className="evidence">
      {items.map((o, i) => (
        <li key={o.id ?? i}>
          <div>
            <Pill value={o.verdict} />
            {o.session_id && <span className="muted"> session {o.session_id.split("_").pop()}</span>}
          </div>
          <p className="quote">“{o.quote}”</p>
          {o.explanation}
          {o.sources.length > 0 && <div className="mono muted">{o.sources.join(", ")}</div>}
        </li>
      ))}
    </ul>
  );
}

// App gives this a key per student, so state never carries over between students
export default function LearningPanel({ studentId, sessionId }: { studentId: string; sessionId: string }) {
  const [report, setReport] = useState<Report | null>(null);
  const [latest, setLatest] = useState<Observation | null>(null);
  const [answer, setAnswer] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function run(work: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await work();
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Request failed");
    } finally {
      setBusy(false);
    }
  }

  const load = () => run(async () => setReport(await getReport(studentId)));
  const analyze = () => run(async () => setReport(await analyzeHistory(studentId)));

  useEffect(() => {
    load();
  }, []);

  // The answer box sits below the result, so bring a new result into view
  const result = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    result.current?.scrollIntoView({ block: "nearest" });
  }, [latest]);

  function submit(event: React.FormEvent) {
    event.preventDefault();
    const question = report?.next_step?.question;
    if (!question || !answer.trim()) return;
    run(async () => {
      const result = await sendAnswer(studentId, sessionId, question, answer.trim());
      setLatest(result.evaluation);
      setReport(result.report);
      setAnswer("");
    });
  }

  const next = report?.next_step;

  return (
    <>
      {error && (
        <div className="notice error" role="alert">
          {error} <button onClick={report ? () => setError("") : load}>OK</button>
        </div>
      )}

      <div className="toolbar">
        <span className="muted">
          {report ? `${report.answers_judged} answers judged` : "Loading report…"}
        </span>
        <button onClick={analyze} disabled={busy}>
          Analyse past answers
        </button>
      </div>
      {busy && <p className="muted">Working… analysing can take a minute.</p>}

      {latest && (
        <>
          <h3 ref={result}>Your last answer</h3>
          <Mascot
            mood={REACTION[latest.verdict]?.[0] ?? "happy"}
            caption={REACTION[latest.verdict]?.[1]}
            size={90}
          />
          <Evidence items={[latest]} />
        </>
      )}

      {next && (
        <div className="next">
          <h3>Next step</h3>
          <p>{next.activity}</p>
          <p className="muted">Why: {next.reason}</p>
          {next.resource && (
            <p>
              <a href={next.resource.url} target="_blank" rel="noreferrer">
                {next.resource.title}
              </a>
              {next.resource.safety_note && (
                <span className="safety"> Safety: {next.resource.safety_note}</span>
              )}
            </p>
          )}
          <form onSubmit={submit}>
            <b>{next.question}</b>
            <input
              value={answer}
              maxLength={1000}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder="Your answer, with a reason…"
              aria-label="Your answer"
            />
            <button type="submit" className="primary" disabled={busy || !answer.trim() || !sessionId}>
              Check answer
            </button>
          </form>
        </div>
      )}

      {report && report.misconceptions.length > 0 && (
        <>
          <h3>Misconceptions</h3>
          {report.misconceptions.map((m) => (
            <details key={m.id} className="item">
              <summary>
                <Pill value={m.status} />
                <span className="grow">{m.idea}</span>
                <span className="muted">{m.times_seen}×</span>
              </summary>
              <Evidence items={m.evidence} />
            </details>
          ))}
        </>
      )}

      {report && report.concepts.length > 0 && (
        <>
          <h3>Concept history</h3>
          {report.concepts.map((c) => (
            <details key={c.id} className="item">
              <summary>
                <span className="grow">{c.name}</span>
                <Pill value={c.level} />
                {/* one square per judged answer, oldest first */}
                <span className="trail" aria-hidden="true">
                  {c.history.map((o) => (
                    <i key={o.id} className={TONE[o.verdict] ?? ""} />
                  ))}
                </span>
              </summary>
              <Evidence items={c.history} />
            </details>
          ))}
        </>
      )}
    </>
  );
}
