// Messages, input box, and the loading, empty, error and retry states

import { useEffect, useRef, useState } from "react";
import type { Message, Status } from "./types";

const STATUS_LABEL: Partial<Record<Status, string>> = {
  clarify: "Needs clarification",
  not_covered: "Not in our sources",
  unsupported: "Outside what BIKI can help with",
};

interface Props {
  messages: Message[];
  loading: boolean;
  sending: boolean;
  failed: { message: string; reason: string } | null;
  ready: boolean;
  onSend: (message: string) => void;
}

export default function Chat({ messages, loading, sending, failed, ready, onSend }: Props) {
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

  return (
    <>
      <div className="history" ref={history} aria-live="polite">
        {loading && <p className="muted">Loading conversation…</p>}
        {!loading && messages.length === 0 && !sending && !failed && (
          <p className="muted">No messages yet. Ask about motion or forces.</p>
        )}

        {messages.map((m, i) => (
          <div key={i} className={`bubble ${m.role}`}>
            <small>{m.role === "student" ? "STUDENT" : "BIKI"}</small>
            {m.details.status && STATUS_LABEL[m.details.status] && (
              <span className="badge">{STATUS_LABEL[m.details.status]}</span>
            )}
            <div className="text">{m.text}</div>

            {m.details.citations?.map((c) => (
              <div key={c.id} className="reference">
                {c.type === "textbook" ? "Textbook" : "Beyond the textbook"}:{" "}
                <a href={c.url} target="_blank" rel="noreferrer">
                  {c.label}
                </a>
              </div>
            ))}

            {m.details.resources?.map((r) => (
              <div key={r.url} className="reference">
                Try this {r.type}:{" "}
                <a href={r.url} target="_blank" rel="noreferrer">
                  {r.title}
                </a>
                . {r.why} {r.safety_note && <em>Safety: {r.safety_note}</em>}
              </div>
            ))}
          </div>
        ))}

        {sending && <p className="muted">BIKI is thinking… this can take up to half a minute.</p>}

        {failed && (
          <div className="notice error" role="alert">
            <div>Your message: {failed.message}</div>
            <div>{failed.reason}</div>
            <button onClick={() => onSend(failed.message)} disabled={sending}>
              Retry
            </button>
          </div>
        )}
      </div>

      <form onSubmit={submit}>
        <input
          value={draft}
          maxLength={1000}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Enter a question, follow-up or answer…"
          aria-label="Your message"
        />
        <button type="submit" disabled={sending || !ready || !draft.trim()}>
          Send
        </button>
      </form>
    </>
  );
}
