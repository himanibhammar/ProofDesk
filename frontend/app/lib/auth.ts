// Who is signed in. The sign-in token is kept in localStorage, so a reload keeps you in.
// The AI key is never stored here or anywhere else.
import { useSyncExternalStore } from "react";

const STORAGE_KEY = "proofdesk-auth";

export type Auth = { token: string; username: string };

export function getAuth(): Auth | null {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) ?? "null");
  } catch {
    return null;
  }
}

export function saveAuth(auth: Auth) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(auth));
}

export function clearAuth() {
  localStorage.removeItem(STORAGE_KEY);
}

// Fires when another tab signs in or out.
function subscribe(onChange: () => void) {
  window.addEventListener("storage", onChange);
  return () => window.removeEventListener("storage", onChange);
}

/** The signed-in username, null if signed out, undefined while pre-rendering. */
export function useUsername(): string | null | undefined {
  return useSyncExternalStore(
    subscribe,
    () => getAuth()?.username ?? null,
    () => undefined,
  );
}
