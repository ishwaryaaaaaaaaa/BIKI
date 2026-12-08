// The shapes of the data the backend sends

export type Mode = "learn" | "challenge" | "research";

export type Status = "answered" | "clarify" | "not_covered" | "unsupported" | "error";

export interface Student {
  student_id: string;
  sessions: string[];
}

export interface Citation {
  id: string;
  type: "textbook" | "supplementary";
  label: string;
  url: string;
}

export interface Resource {
  type: string;
  title: string;
  url: string;
  why: string;
  safety_note: string;
}

export interface Retrieved {
  id: string;
  type: string;
  score: number;
  excerpt: string;
}

export interface Diagnostics {
  model: string;
  embedding_model: string;
  latency_ms: number;
  input_tokens: number;
  output_tokens: number;
  model_calls: number;
  error: string | null;
}

export interface ChatReply {
  status: Status;
  answer: string;
  citations: Citation[];
  resources: Resource[];
  retrieved: Retrieved[];
  standalone_question: string | null;
  diagnostics: Diagnostics;
}

export interface Observation {
  id?: number;
  session_id?: string;
  question?: string;
  verdict: string;
  concept: string;
  misconception: string;
  quote: string;
  explanation: string;
  sources: string[];
}

export interface Report {
  student_id: string;
  answers_judged: number;
  concepts: { id: string; name: string; level: string; history: Observation[] }[];
  misconceptions: {
    id: string;
    idea: string;
    status: string;
    times_seen: number;
    evidence: Observation[];
  }[];
  next_step: {
    activity: string;
    question: string;
    reason: string;
    resource: Resource | null;
  } | null;
}

export interface Message {
  role: "student" | "tutor";
  text: string;
  details: { status?: Status; citations?: Citation[]; resources?: Resource[] };
}
