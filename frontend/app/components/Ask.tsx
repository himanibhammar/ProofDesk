"use client";

import { FormEvent, useState } from "react";
import { AskResponse, askQuestion, errorMessage } from "../lib/api";
import Answer from "./Answer";

type Props = {
  apiKey: string;
  model: string;
  documentsVersion: number;
};

type Result = {
  question: string;
  documentsVersion: number;
  response?: AskResponse;
  error?: string;
};

export default function Ask({ apiKey, model, documentsVersion }: Props) {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const asked = question.trim();
    if (!asked || busy) return;
    setBusy(true);
    setResult(null);
    try {
      const response = await askQuestion(asked, model, apiKey);
      setResult({ question: asked, documentsVersion, response });
    } catch (caught) {
      setResult({ question: asked, documentsVersion, error: errorMessage(caught) });
    } finally {
      setBusy(false);
    }
  }

  // An answer about an earlier set of documents could cite a deleted file, so hide it.
  const current = result?.documentsVersion === documentsVersion ? result : null;

  return (
    <section>
      <h2 className="text-lg font-semibold">Ask</h2>
      <form onSubmit={submit} className="mt-2 flex flex-col gap-2 sm:flex-row">
        <input
          type="text"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          maxLength={2000}
          placeholder="Ask about your documents"
          aria-label="Question"
          className="min-w-0 flex-1 rounded border border-gray-300 px-3 py-2"
        />
        <button
          type="submit"
          disabled={busy || !question.trim()}
          className="rounded bg-gray-900 px-4 py-2 text-white disabled:opacity-50"
        >
          {busy ? "Asking…" : "Ask"}
        </button>
      </form>

      {busy && (
        <p className="mt-2 text-sm text-gray-600">Searching your documents and asking Gemini…</p>
      )}
      {current?.error && (
        <p role="alert" className="mt-3 text-sm text-red-700">
          {current.error}
        </p>
      )}
      {current?.response && (
        <>
          <p className="mt-4 break-words text-sm text-gray-600">Question: {current.question}</p>
          <Answer response={current.response} />
        </>
      )}
    </section>
  );
}
