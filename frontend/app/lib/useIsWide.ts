"use client";

import { useSyncExternalStore } from "react";

// Matches Tailwind's `lg` breakpoint.
const QUERY = "(min-width: 1024px)";

function subscribe(onChange: () => void) {
  const media = window.matchMedia(QUERY);
  media.addEventListener("change", onChange);
  return () => media.removeEventListener("change", onChange);
}

/** True when the side panel fits beside the chat; otherwise it is a drawer. */
export function useIsWide() {
  return useSyncExternalStore(
    subscribe,
    () => window.matchMedia(QUERY).matches,
    () => true, // while pre-rendering
  );
}
