import { apiRequest } from "./client";

export interface SessionItem {
  word_id: string;
  kind: "review" | "new";
  prompt: string;
  pos: string;
  hint: string | null;
  answer: string | null;
  reading: string | null;
  example_sentence: string | null;
  audio_url: string | null;
  image_url: string | null;
}

export interface AnswerInput {
  answer_id: string;
  word_id: string;
  typed: string;
  response_ms: number | null;
  backspaced: boolean;
  skipped: boolean;
  studied: boolean;
}

export interface AnswerResult {
  correct: boolean;
  rating: 1 | 2 | 3 | 4;
  answer: string;
  due: string;
}

export async function fetchSession(): Promise<SessionItem[]> {
  const response = await apiRequest("/api/immersion/session?language=es");
  return ((await response.json()) as { items: SessionItem[] }).items;
}

export async function submitAnswer(input: AnswerInput): Promise<AnswerResult> {
  const response = await apiRequest("/api/immersion/answers", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  return (await response.json()) as AnswerResult;
}
