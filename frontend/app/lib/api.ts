// Calls to the FastAPI backend. The types mirror the Pydantic models in backend/app.
import { clearAuth, getAuth, saveAuth } from "./auth";
import { clearPdfs } from "./pdfStore";
import { PROVIDERS, ProviderId } from "./providers";

const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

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
  document_id: string | null; // set when the file was stored
};

export type Citation = {
  chunk_id: string;
  file_name: string;
  page: number;
  quote: string;
};

export type Passage = {
  chunk_id: string;
  document_id: string;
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

/** The document a citation points into: a source cites one of the retrieved passages. */
export function documentIdOf(response: AskResponse, source: Citation): string | undefined {
  return response.passages.find((passage) => passage.chunk_id === source.chunk_id)?.document_id;
}

/** Forget everything this browser holds for the user, then start afresh at the sign-in page. */
async function endSession(): Promise<void> {
  clearAuth();
  await clearPdfs();
  // A full page load, not a route change: it drops the AI key, the chat and any upload.
  // eslint-disable-next-line @next/next/no-location-assign-relative-destination
  window.location.assign("/signin");
}

/** Send a request as the signed-in user. Throws an Error whose message can be shown. */
async function request(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  const token = getAuth()?.token;
  if (token) headers.set("Authorization", `Bearer ${token}`);

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...init, headers });
  } catch {
    throw new Error(`Cannot reach the backend at ${API_URL}. Check that it is running.`);
  }
  if (response.ok) return response;

  // Only our own sign-in check sends this header; a rejected AI key is also a 401.
  // The token is compared so an old request cannot end a newer sign-in.
  if (response.status === 401 && response.headers.has("WWW-Authenticate")) {
    if (getAuth()?.token === token) await endSession();
    throw new Error("Please sign in again.");
  }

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

/** Create an account or sign in to one, and remember the token. */
export async function signIn(mode: "register" | "login", username: string, password: string) {
  const response = await request(`/auth/${mode}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  saveAuth(await response.json());
}

export async function signOut(): Promise<void> {
  const token = getAuth()?.token;
  clearAuth();
  if (token) {
    // If the backend cannot be reached, still sign out here; the token expires by itself.
    await fetch(`${API_URL}/auth/logout`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      signal: AbortSignal.timeout(3000),
    }).catch(() => {});
  }
  await endSession();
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
  provider: ProviderId,
  model: string,
  apiKey: string,
): Promise<AskResponse> {
  const key = apiKey.trim();
  if (!key) throw new Error(`Enter your ${PROVIDERS[provider].label} API key.`);
  // fetch cannot put other characters in a header, and would fail with a confusing error.
  if (!/^[\x21-\x7e]+$/.test(key)) throw new Error("That does not look like an API key.");

  const response = await request("/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-API-Key": key },
    body: JSON.stringify({ question, provider, model: model.trim() || null }),
  });
  return response.json();
}

export function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong.";
}
