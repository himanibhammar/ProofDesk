"use client";

import { useState } from "react";
import Ask from "./components/Ask";
import Documents from "./components/Documents";

export default function Home() {
  // The API key lives only in this state: reloading or closing the page forgets it.
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("");
  const [documentsVersion, setDocumentsVersion] = useState(0);
  const field = "mt-1 block w-full rounded border border-gray-300 px-3 py-2";

  return (
    <main className="mx-auto max-w-3xl space-y-8 px-4 py-8">
      <header>
        <h1 className="text-3xl font-semibold">ProofDesk</h1>
        <p className="mt-1 text-gray-600">No proof, no answer.</p>
      </header>

      <section>
        <h2 className="text-lg font-semibold">Gemini settings</h2>
        {/* Deliberately not in a <form>, so the browser does not offer to save the key. */}
        <div className="mt-2 grid gap-3 sm:grid-cols-2">
          <label className="text-sm">
            API key
            <input
              type="password"
              value={apiKey}
              onChange={(event) => setApiKey(event.target.value)}
              autoComplete="new-password"
              spellCheck={false}
              className={field}
            />
          </label>
          <label className="text-sm">
            Model name (optional)
            <input
              type="text"
              value={model}
              onChange={(event) => setModel(event.target.value)}
              placeholder="Leave empty for the default"
              spellCheck={false}
              className={field}
            />
          </label>
        </div>
        <p className="mt-2 text-sm text-gray-600">
          Your key is kept only in this page and is forgotten when you reload. When you ask a
          question, it is sent to Google together with excerpts and opening lines from your
          documents. On the free tier, Google may use that data to improve its products.
        </p>
      </section>

      <Documents onChange={() => setDocumentsVersion((version) => version + 1)} />
      <Ask apiKey={apiKey} model={model} documentsVersion={documentsVersion} />
    </main>
  );
}
