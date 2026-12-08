// Holds which student, session and mode are chosen

import { useEffect, useState } from "react";
import { getMessages, getStudents, newSession, sendChat } from "./api";
import Chat from "./Chat";
import DiagnosticsPanel from "./Diagnostics";
import LearningPanel from "./LearningPanel";
import Mascot from "./Mascot";
import type { ChatReply, Message, Mode, Student } from "./types";

const MODES: Mode[] = ["learn", "challenge", "research"];

const MODE_HINT: Record<Mode, string> = {
  learn: "Clear explanations from your textbook.",
  challenge: "BIKI asks you to think before it explains.",
  research: "Explore real-world uses, with sources beyond the textbook.",
};

export default function App() {
  const [tab, setTab] = useState<"diagnostics" | "learning">("diagnostics");
  const [students, setStudents] = useState<Student[]>([]);
  const [studentId, setStudentId] = useState("");
  const [sessionId, setSessionId] = useState("");
  const [mode, setMode] = useState<Mode>("learn");
  const [messages, setMessages] = useState<Message[]>([]);
  const [lastReply, setLastReply] = useState<ChatReply | null>(null);
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState<{ message: string; reason: string } | null>(null);
  const [loadError, setLoadError] = useState("");
  const [reloads, setReloads] = useState(0); // bumped by Retry to fetch history again

  async function loadStudents() {
    setLoadError("");
    try {
      const found = await getStudents();
      setStudents(found);
      // Keep the current choice on retry; pick the first student only at start
      if (found.length && !studentId) chooseStudent(found[0]);
    } catch {
      setLoadError("Cannot reach the backend. Is it running on port 8000?");
    }
  }

  function chooseStudent(student: Student) {
    setStudentId(student.student_id);
    setSessionId(student.sessions[student.sessions.length - 1]);
  }

  useEffect(() => {
    loadStudents();
  }, []);

  // Load the history whenever the session changes
  useEffect(() => {
    if (!studentId || !sessionId) return;
    let stale = false; // ignore a slow reply for a session we already left
    setMessages([]);
    setLastReply(null);
    setFailed(null);
    setLoading(true);
    getMessages(studentId, sessionId)
      .then((found) => !stale && setMessages(found))
      .catch(() => !stale && setLoadError("Could not load this session."))
      .finally(() => !stale && setLoading(false));
    return () => {
      stale = true;
    };
  }, [studentId, sessionId, reloads]);

  function retryLoad() {
    loadStudents();
    setReloads((n) => n + 1);
  }

  async function startSession() {
    try {
      const { session_id } = await newSession(studentId);
      setStudents((all) =>
        all.map((s) =>
          s.student_id === studentId ? { ...s, sessions: [...s.sessions, session_id] } : s,
        ),
      );
      setSessionId(session_id);
    } catch {
      setLoadError("Could not start a new session.");
    }
  }

  // Selectors are disabled while sending, so a reply cannot land in another session
  async function send(message: string) {
    setSending(true);
    setFailed(null);
    setLastReply(null); // never show an earlier reply's diagnostics as this one's
    try {
      const reply = await sendChat(studentId, sessionId, message, mode);
      setLastReply(reply);
      if (reply.status === "error") {
        setFailed({ message, reason: reply.answer });
      } else {
        setMessages((all) => [
          ...all,
          { role: "student", text: message, details: {} },
          { role: "tutor", text: reply.answer, details: reply },
        ]);
      }
    } catch (error) {
      setFailed({ message, reason: error instanceof Error ? error.message : "Request failed" });
    } finally {
      setSending(false);
    }
  }

  const student = students.find((s) => s.student_id === studentId);

  return (
    <div className="page">
      <header>
        <div className="brand">
          <Mascot mood="hello" size={58} />
          <div>
            <h1>BIKI</h1>
            <span className="muted">Class 9 Physics · Motion and Forces</span>
          </div>
        </div>
        <div className="selectors">
          <label>
            Student
            <select
              value={studentId}
              disabled={sending}
              onChange={(e) =>
                chooseStudent(students.find((s) => s.student_id === e.target.value)!)
              }
            >
              {students.map((s) => (
                <option key={s.student_id}>{s.student_id}</option>
              ))}
            </select>
          </label>
          <label>
            Session
            <select
              value={sessionId}
              disabled={sending}
              onChange={(e) => setSessionId(e.target.value)}
            >
              {student?.sessions.map((id) => (
                <option key={id} value={id}>
                  {id.replace(`${studentId}_`, "")}
                </option>
              ))}
            </select>
          </label>
          <button onClick={startSession} disabled={sending || !studentId}>
            + New session
          </button>
        </div>
      </header>

      {loadError && (
        <div className="notice error" role="alert">
          {loadError} <button onClick={retryLoad}>Retry</button>
        </div>
      )}

      <div className="columns">
        <main className="card">
          <div className="segmented">
            {MODES.map((m) => (
              <button key={m} aria-pressed={mode === m} onClick={() => setMode(m)}>
                {m[0].toUpperCase() + m.slice(1)}
              </button>
            ))}
          </div>
          <p className="hint">{MODE_HINT[mode]}</p>

          <Chat
            key={sessionId}
            mode={mode}
            messages={messages}
            loading={loading}
            sending={sending}
            failed={failed}
            ready={Boolean(sessionId)}
            onSend={send}
          />
        </main>

        <aside className="card side">
          <div className="segmented">
            <button aria-pressed={tab === "learning"} onClick={() => setTab("learning")}>
              Learning
            </button>
            <button aria-pressed={tab === "diagnostics"} onClick={() => setTab("diagnostics")}>
              AI diagnostics
            </button>
          </div>
          <div className="panel" hidden={tab !== "diagnostics"}>
            <DiagnosticsPanel reply={lastReply} />
          </div>
          {/* hidden, not removed, so a half-typed answer survives a tab switch */}
          <div className="panel" hidden={tab !== "learning"}>
            {studentId && (
              <LearningPanel key={studentId} studentId={studentId} sessionId={sessionId} />
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}
