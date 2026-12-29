const STORAGE_KEY = "proofdesk-session-id";

/**
 * A random ID that separates this browser's documents from other users'. It is not a login.
 * Only the ID is stored, never the API key. Browser only: call it from effects and handlers.
 */
export function getSessionId(): string {
  let id = localStorage.getItem(STORAGE_KEY);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(STORAGE_KEY, id);
  }
  return id;
}
