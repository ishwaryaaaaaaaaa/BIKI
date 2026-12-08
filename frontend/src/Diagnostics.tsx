// Real values from the last reply: model, time, tokens and retrieved evidence

import type { ChatReply } from "./types";

export default function DiagnosticsPanel({ reply }: { reply: ChatReply | null }) {
  const d = reply?.diagnostics;
  return (
    <aside className="card">
      <h2>AI diagnostics</h2>
      {!reply || !d ? (
        <p className="muted">Send a message to see diagnostics.</p>
      ) : (
        <>
          <dl>
            <dt>Model</dt>
            <dd>{d.model}</dd>
            <dt>Embedding model</dt>
            <dd>{d.embedding_model}</dd>
            <dt>Latency</dt>
            <dd>{d.latency_ms} ms</dd>
            <dt>Input / output tokens</dt>
            <dd>
              {d.input_tokens} / {d.output_tokens}
            </dd>
            <dt>Model calls</dt>
            <dd>{d.model_calls}</dd>
            <dt>Status</dt>
            <dd>{reply.status}</dd>
          </dl>
          {d.error && <p className="notice error">{d.error}</p>}
          {reply.standalone_question && (
            <p>
              <b>Understood as:</b> {reply.standalone_question}
            </p>
          )}

          <h3>Retrieved evidence</h3>
          {reply.retrieved.length === 0 && <p className="muted">Nothing was retrieved.</p>}
          {reply.retrieved.map((p) => (
            <details key={p.id}>
              <summary>
                {p.id} · score {p.score.toFixed(3)} ·{" "}
                {reply.citations.some((c) => c.id === p.id) ? "cited" : "not cited"}
              </summary>
              <p>{p.excerpt}…</p>
            </details>
          ))}
        </>
      )}
    </aside>
  );
}
