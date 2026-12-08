"""Chat memory in a local SQLite file. Every read is tied to one student."""

import json
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

DATA = Path(__file__).parent.parent / "data"

TABLES = """
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY, student_id TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL,
    role TEXT NOT NULL, text TEXT NOT NULL, details TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT, student_id TEXT NOT NULL,
    session_id TEXT NOT NULL, source_turn TEXT UNIQUE, data TEXT NOT NULL
);
"""


class NotFound(Exception):
    """No such student or session for this student."""


class Store:
    def __init__(self, path=DATA / "biki.db", seed=DATA / "student_interactions.json"):
        self.path = path
        with closing(self._connect()) as db, db:
            db.executescript(TABLES)
            empty = db.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 0
            if empty and seed:
                self._load_history(db, seed)

    def _connect(self):
        return sqlite3.connect(self.path)

    def _load_history(self, db, seed):
        """Load the 50 synthetic interactions, oldest first."""
        rows = json.loads(Path(seed).read_text(encoding="utf-8"))["interactions"]
        rows.sort(key=lambda r: (r["student_id"], r["timestamp"], r["session_id"]))
        for row in rows:
            db.execute(
                "INSERT OR IGNORE INTO sessions VALUES (?, ?, ?)",
                (row["session_id"], row["student_id"], row["timestamp"]),
            )
            for role, text in [("tutor", row["question"]),
                               ("student", row["student_response"]),
                               ("tutor", row["tutor_response"])]:
                self._insert(db, row["session_id"], role, text, {})

    def _insert(self, db, session_id, role, text, details):
        db.execute(
            "INSERT INTO messages (session_id, role, text, details) VALUES (?, ?, ?, ?)",
            (session_id, role, text, json.dumps(details)),
        )

    def students(self):
        with closing(self._connect()) as db:
            rows = db.execute(
                "SELECT student_id, id FROM sessions ORDER BY student_id, created_at"
            ).fetchall()
        found = {}
        for student_id, session_id in rows:
            found.setdefault(student_id, []).append(session_id)
        return [{"student_id": s, "sessions": ids} for s, ids in found.items()]

    def new_session(self, student_id):
        if student_id not in {s["student_id"] for s in self.students()}:
            raise NotFound("Unknown student")
        session_id = f"{student_id}_{uuid.uuid4().hex[:6]}"
        with closing(self._connect()) as db, db:
            db.execute(
                "INSERT INTO sessions VALUES (?, ?, ?)",
                (session_id, student_id, datetime.now(timezone.utc).isoformat()),
            )
        return session_id

    def messages(self, student_id, session_id):
        """Only returns messages if the session belongs to this student."""
        with closing(self._connect()) as db:
            owner = db.execute(
                "SELECT 1 FROM sessions WHERE id = ? AND student_id = ?",
                (session_id, student_id),
            ).fetchone()
            if not owner:
                raise NotFound("No such session for this student")
            rows = db.execute(
                "SELECT role, text, details FROM messages WHERE session_id = ? ORDER BY id",
                (session_id,),
            ).fetchall()
        return [{"role": r, "text": t, "details": json.loads(d)} for r, t, d in rows]

    def observations(self, student_id):
        """Every judged answer for one student, oldest first. Append only."""
        with closing(self._connect()) as db:
            rows = db.execute(
                "SELECT id, session_id, source_turn, data FROM observations "
                "WHERE student_id = ? ORDER BY id", (student_id,),
            ).fetchall()
        return [{"id": i, "session_id": s, "source_turn": t, **json.loads(d)}
                for i, s, t, d in rows]

    def add_observation(self, student_id, session_id, data, source_turn=None):
        """source_turn marks a dataset turn, so it is never counted twice."""
        self.messages(student_id, session_id)  # ownership check
        with closing(self._connect()) as db, db:
            db.execute(
                "INSERT OR IGNORE INTO observations "
                "(student_id, session_id, source_turn, data) VALUES (?, ?, ?, ?)",
                (student_id, session_id, source_turn, json.dumps(data)),
            )

    def add_exchange(self, student_id, session_id, question, reply, details):
        """Save the question and reply together, so history is never half written."""
        self.messages(student_id, session_id)  # ownership check
        with closing(self._connect()) as db, db:
            self._insert(db, session_id, "student", question, {})
            self._insert(db, session_id, "tutor", reply, details)
