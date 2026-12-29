"use client";

import { useState } from "react";
import { AskResponse, askQuestion, errorMessage } from "./api";
import { PROVIDERS, ProviderId } from "./providers";

/** One question and what came back. Kept in page memory only. */
export type Turn = {
  id: number;
  documentsVersion: number;
  question: string;
  askedAt: string;
  providerLabel: string;
  response?: AskResponse;
  error?: string;
};

/**
 * The messages on screen. Each question is sent on its own: earlier turns are never sent.
 * Turns about an earlier set of documents are hidden, as they could cite a deleted file.
 */
export function useChat(documentsVersion: number) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(false);

  /** Returns the answer, or null if the question failed. */
  async function ask(
    question: string,
    provider: ProviderId,
    model: string,
    apiKey: string,
  ): Promise<AskResponse | null> {
    const id = Date.now();
    const askedAt = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    const update = (change: Partial<Turn>) =>
      setTurns((all) => all.map((turn) => (turn.id === id ? { ...turn, ...change } : turn)));

    setBusy(true);
    const providerLabel = PROVIDERS[provider].label;
    setTurns((all) => [...all, { id, documentsVersion, question, askedAt, providerLabel }]);
    try {
      const response = await askQuestion(question, provider, model, apiKey);
      update({ response });
      return response;
    } catch (caught) {
      update({ error: errorMessage(caught) });
      return null;
    } finally {
      setBusy(false);
    }
  }

  return {
    turns: turns.filter((turn) => turn.documentsVersion === documentsVersion),
    busy,
    ask,
    clear: () => setTurns([]),
  };
}

export type Chatting = ReturnType<typeof useChat>;
