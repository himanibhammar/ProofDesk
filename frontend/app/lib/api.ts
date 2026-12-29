// Calls to the FastAPI backend. The types mirror the Pydantic models in backend/app.
import { getSessionId } from "./session";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type DocumentInfo = {
  document_id: string;
  file_name: string;
  page_count: number;
  chunk_count: number;
};

export type UploadResult = {
  file_name: string;
  status: "ok" | "error";
  message: string;
};

export type Citation = {
  chunk_id: string;
  file_name: string;
  page: number;
  quote: string;
};

export type Passage = {
  chunk_id: string;
  file_name: string;
  page: number;
  text: string;
  distance: number;
};

export type AskResponse = {
  found: boolean;
  answer: string;
  sources: Citation[];
  passages: Passage[];
  dropped_sources: number;
};

/** Send a request with the session ID. Throws an Error whose message can be shown to the user. */
async function request(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  headers.set("X-Session-ID", getSessionId());

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...init, headers });
  } catch {
    throw new Error(`Cannot reach the backend at ${API_URL}. Check that it is running.`);
  }
  if (response.ok) return response;

  const body = await response.json().catch(() => null);
  // Our own errors send a string. FastAPI's validation errors (422) send a list.
  if (typeof body?.detail === "string") throw new Error(body.detail);
  if (response.status === 422) {
    throw new Error(
      "The request was not accepted. Check the question (up to 2000 characters) and the model name (letters, digits, . _ / - only).",
    );
  }
  throw new Error(`The backend failed with error ${response.status}. Check its terminal.`);
}

export async function listDocuments(): Promise<DocumentInfo[]> {
  const response = await request("/documents");
  return (await response.json()).documents;
}

export async function uploadDocuments(files: File[]): Promise<UploadResult[]> {
  const form = new FormData();
  for (const file of files) form.append("files", file);
  const response = await request("/documents", { method: "POST", body: form });
  return (await response.json()).documents;
}

export async function deleteDocument(documentId: string): Promise<void> {
  await request(`/documents/${encodeURIComponent(documentId)}`, { method: "DELETE" });
}

/** The key goes only into the X-API-Key header of this one request. */
export async function askQuestion(
  question: string,
  model: string,
  apiKey: string,
): Promise<AskResponse> {
  const key = apiKey.trim();
  if (!key) throw new Error("Enter your Gemini API key.");
  // fetch cannot put other characters in a header, and would fail with a confusing error.
  if (!/^[\x21-\x7e]+$/.test(key)) throw new Error("That does not look like an API key.");

  const response = await request("/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-API-Key": key },
    body: JSON.stringify({ question, model: model.trim() || null }),
  });
  return response.json();
}

export function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong.";
}
