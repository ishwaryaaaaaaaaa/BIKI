// Messages, input box, and the loading, empty, error and retry states

import { useEffect, useRef, useState } from "react";
import Mascot, { type Mood } from "./Mascot";
import type { Message, Mode, Status } from "./types";

const STATUS_MOOD: Partial<Record<Status, Mood>> = {
  clarify: "confused",
  not_covered: "shrug",
  unsupported: "stop",
};

const STATUS_LABEL: Partial<Record<Status, string>> = {
  clarify: "Needs clarification",
  not_covered: "Not in our sources",
  unsupported: "Outside what BIKI can help with",
};

// Shown on an empty conversation, to give the student somewhere to start
const STARTERS: Record<Mode, string[]> = {
  learn: [
    "What is Newton's third law?",
    "Why do passengers lean forward when a bus stops?",
    "What is the difference between speed and velocity?",
  ],
  challenge: [
    "Give me a question on acceleration.",
    "Test me on Newton's laws of motion.",
    "A ball moves at constant velocity, so a force must be pushing it. Right?",
  ],
  research: [
    "How does a rocket get thrust where there is no air?",
    "How do seat belts use the idea of inertia?",
    "How does regenerative braking slow an electric car?",
  ],
};

// Counts seconds, so a slow reply does not look like a frozen screen
function Thinking() {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, []);
  return (
    <div className="row thinking-row">
      <div className="bubble tutor thinking">
        <span className="dots" aria-hidden="true">
          <i />
          <i />
          <i />
        </span>
        Hmm, reading the sources… <span aria-hidden="true">{seconds}s</span>
      </div>
    </div>
  );
}

interface Props {
  mode: Mode;
  messages: Message[];
  loading: boolean;
  sending: boolean;
  failed: { message: string; reason: string } | null;
  ready: boolean;
  onSend: (message: string) => void;
}

export default function Chat({ mode, messages, loading, sending, failed, ready, onSend }: Props) {
  const [draft, setDraft] = useState("");
  const history = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const box = history.current;
    if (box) box.scrollTop = box.scrollHeight;
  }, [messages, sending, failed]);

  function submit(event: React.FormEvent) {
    event.preventDefault();
    const message = draft.trim();
    if (!message || sending || !ready) return;
    setDraft("");
    onSend(message);
  }

  const empty = !loading && messages.length === 0 && !sending && !failed;

  return (
    <>
      <div className="history" ref={history} aria-live="polite">
        {loading && (
          <div className="skeleton" aria-label="Loading conversation">
            <div />
            <div />
            <div />
          </div>
        )}

        {empty && (
          <div className="empty">
            <Mascot mood="hello" size={120} caption="Hi! You got this!" />
            <h2>What shall we figure out?</h2>
            <p className="muted">Ask about motion or forces, or start with one of these.</p>
            {STARTERS[mode].map((question) => (
              <button
                key={question}
                className="starter"
                disabled={!ready}
                onClick={() => onSend(question)}
              >
                {question}
              </button>
            ))}
          </div>
        )}

        {messages.map((m, i) => (
          <div key={i} className={`row ${m.role}`}>
            {m.role === "tutor" && (
              <Mascot mood={STATUS_MOOD[m.details.status!] ?? "happy"} size={52} />
            )}
            <div className={`bubble ${m.role}`}>
              {m.details.status && STATUS_LABEL[m.details.status] && (
                <span className="pill warn">{STATUS_LABEL[m.details.status]}</span>
              )}
              <div className="text">{m.text}</div>

              {!!m.details.citations?.length && (
                <div className="block">
                  <h4>Sources</h4>
                  {/* two pieces from one page would otherwise list it twice */}
                  {[...new Map(m.details.citations.map((c) => [c.label, c])).values()].map((c) => (
                    <a key={c.id} className="source" href={c.url} target="_blank" rel="noreferrer">
                      <span className={`pill ${c.type === "textbook" ? "info" : "alt"}`}>
                        {c.type === "textbook" ? "Textbook" : "Beyond the textbook"}
                      </span>
                      <span>{c.label}</span>
                    </a>
                  ))}
                </div>
              )}

              {!!m.details.resources?.length && (
                <div className="block">
                  <h4>Try next</h4>
                  {m.details.resources.map((r) => (
                    <div key={r.url} className="resource">
                      <a href={r.url} target="_blank" rel="noreferrer">
                        {r.title}
                      </a>{" "}
                      <span className="pill">{r.type}</span>
                      <div>{r.why}</div>
                      {r.safety_note && <div className="safety">Safety: {r.safety_note}</div>}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}

        {sending && <Thinking />}

        {failed && (
          <div className="notice error" role="alert">
            <Mascot mood="oops" size={72} caption="What happened?" />
            <div>
              <b>That did not go through.</b> {failed.reason}
            </div>
            <div className="muted">Your message: {failed.message}</div>
            <button onClick={() => onSend(failed.message)} disabled={sending}>
              Retry
            </button>
          </div>
        )}
      </div>

      <form className="composer" onSubmit={submit}>
        <input
          value={draft}
          maxLength={1000}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Ask a question or a follow-up…"
          aria-label="Your message"
        />
        <button type="submit" className="primary" disabled={sending || !ready || !draft.trim()}>
          Send
        </button>
      </form>
    </>
  );
}
