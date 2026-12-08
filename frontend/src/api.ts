// The only file that talks to the backend

import type { ChatReply, Message, Mode, Observation, Report, Student } from "./types";

const TIMEOUT_MS = 120_000;

async function request<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method: body ? "POST" : "GET",
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
    signal: AbortSignal.timeout(TIMEOUT_MS),
  });
  if (!response.ok) throw new Error(`The server replied with error ${response.status}`);
  return response.json() as Promise<T>;
}

export const getStudents = () => request<Student[]>("/students");

export const getMessages = (studentId: string, sessionId: string) =>
  request<Message[]>(
    `/sessions/${encodeURIComponent(sessionId)}/messages?student_id=${encodeURIComponent(studentId)}`,
  );

export const newSession = (studentId: string) =>
  request<{ session_id: string }>("/sessions", { student_id: studentId });

export const getReport = (studentId: string) =>
  request<Report>(`/students/${encodeURIComponent(studentId)}/report`);

export const analyzeHistory = (studentId: string) =>
  request<Report>(`/students/${encodeURIComponent(studentId)}/analyze`, {});

export const sendAnswer = (studentId: string, sessionId: string, question: string, answer: string) =>
  request<{ evaluation: Observation; report: Report }>("/answers", {
    student_id: studentId,
    session_id: sessionId,
    question,
    answer,
  });

export const sendChat =(studentId: string, sessionId: string, message: string, mode: Mode) =>
  request<ChatReply>("/chat", { student_id: studentId, session_id: sessionId, message, mode });
