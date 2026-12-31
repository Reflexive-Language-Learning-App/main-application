import { apiRequest } from "./client";

export interface SessionItem {
  word_id: string;
  language_code?: string;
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

/** With no language the server picks the first one that has vocabulary. */
export async function fetchSession(language?: string, mode?: "learn" | "review", topic?: string): Promise<SessionItem[]> {
  const params = new URLSearchParams();
  if (language) params.set("language", language);
  if (mode) params.set("mode", mode);
  if (topic) params.set("topic", topic);
  const query = params.size ? "?" + params : "";
  const response = await apiRequest(`/api/immersion/session${query}`);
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
