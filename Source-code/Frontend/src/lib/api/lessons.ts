import { apiRequest } from "./client";

export interface Topic {
  key: string;
  sentence_count?: number;
  sentence_eligible?: number;
  sentence_examples?: string[];
  title: string;
  path: string[];
  total: number;
  remaining: number;
  starter: boolean;
  due: number;
  terms: [string, string][];
}
export interface Catalogue {
  ready: boolean;
  language: string;
  languages: string[];
  due: number;
  paused: number;
  next_due: string | null;
  introduced: number;
  continuing: string[];
  topics: Topic[];
}
export interface Step {
  phase: "study" | "recognise" | "recall" | "recap" | "done";
  token: string;
  feedback: string | null;
  size: number;
  remaining: number;
  prompt?: string;
  pos?: string;
  hint?: string;
  answer?: string;
  options?: string[];
}
export async function catalogue(language?: string): Promise<Catalogue> {
  return (await apiRequest("/api/immersion/learn" + (language ? "?language=" + encodeURIComponent(language) : ""))).json();
}
export async function move(key: string, token?: string, typed = "", restart = false, language?: string): Promise<Step> {
  return (await apiRequest("/api/immersion/learn/" + encodeURIComponent(key) + (language ? "?language=" + encodeURIComponent(language) : ""), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token, typed, restart }),
  })).json();
}
