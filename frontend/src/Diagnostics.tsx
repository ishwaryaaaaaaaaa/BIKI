// Real values from the last reply: model, time, tokens and retrieved evidence

import type { ChatReply } from "./types";

export default function DiagnosticsPanel({ reply }: { reply: ChatReply | null }) {
  const d = reply?.diagnostics;
  if (!reply || !d) {
    return <p className="muted">Send a message to see how the answer was made.</p>;
  }

  return (
    <>
      <div className="tiles">
        <div>
          <b>{(d.latency_ms / 1000).toFixed(1)} s</b>
          <span>latency</span>
        </div>
        <div>
          <b>{d.model_calls}</b>
          <span>model calls</span>
        </div>
        <div>
          <b>{d.input_tokens.toLocaleString()}</b>
          <span>input tokens</span>
        </div>
        <div>
          <b>{d.output_tokens.toLocaleString()}</b>
          <span>output tokens</span>
        </div>
      </div>

      <dl>
        <dt>Status</dt>
        <dd>
          <span className={`pill ${reply.status === "answered" ? "good" : "warn"}`}>
            {reply.status.replaceAll("_", " ")}
          </span>
        </dd>
        <dt>Model</dt>
        <dd>{d.model}</dd>
        <dt>Embeddings</dt>
        <dd>{d.embedding_model}</dd>
      </dl>
      {d.error && <p className="notice error">{d.error}</p>}

      {reply.standalone_question && (
        <>
          <h3>Understood as</h3>
          <p className="quote">{reply.standalone_question}</p>
        </>
      )}

      <h3>Retrieved evidence</h3>
      {reply.retrieved.length === 0 && <p className="muted">Nothing was retrieved.</p>}
      {reply.retrieved.map((p) => {
        const cited = reply.citations.some((c) => c.id === p.id);
        return (
          <details key={p.id} className={cited ? "item cited" : "item"}>
            <summary>
              <span className="mono">{p.id}</span>
              {cited && <span className="pill good">cited</span>}
              <span className="score">{p.score.toFixed(3)}</span>
              <span className="bar" aria-hidden="true">
                <span style={{ width: `${Math.max(0, Math.min(1, p.score)) * 100}%` }} />
              </span>
            </summary>
            <p>{p.excerpt}…</p>
          </details>
        );
      })}
    </>
  );
}
