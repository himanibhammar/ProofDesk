"use client";

import { ChangeEvent, useEffect, useState } from "react";
import {
  DocumentInfo,
  UploadResult,
  deleteDocument,
  errorMessage,
  listDocuments,
  uploadDocuments,
} from "../lib/api";

export default function Documents({ onChange }: { onChange: () => void }) {
  const [documents, setDocuments] = useState<DocumentInfo[] | null>(null);
  const [results, setResults] = useState<UploadResult[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");

  useEffect(() => {
    listDocuments()
      .then(setDocuments)
      .catch((caught) => setError(errorMessage(caught)));
  }, []);

  /** Run one action, then reload the list so it shows what the backend really has. */
  async function run(label: string, action: () => Promise<void>) {
    setBusy(label);
    setError("");
    try {
      await action();
      setDocuments(await listDocuments());
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusy("");
      onChange();
    }
  }

  function upload(event: ChangeEvent<HTMLInputElement>) {
    const input = event.target;
    const files = Array.from(input.files ?? []);
    input.value = ""; // so the same file can be picked again
    if (files.length === 0) return;
    setResults([]);
    run("Uploading and indexing…", async () => setResults(await uploadDocuments(files)));
  }

  return (
    <section>
      <h2 className="text-lg font-semibold">Documents</h2>
      <label className="mt-2 block text-sm">
        Upload one or more PDFs
        <input
          type="file"
          accept="application/pdf,.pdf"
          multiple
          disabled={busy !== ""}
          onChange={upload}
          className="mt-1 block w-full text-sm file:mr-3 file:rounded file:border file:border-gray-300 file:px-3 file:py-1"
        />
      </label>

      {busy && <p className="mt-2 text-sm text-gray-600">{busy}</p>}
      {error && (
        <p role="alert" className="mt-2 text-sm text-red-700">
          {error}{" "}
          <button type="button" className="underline" onClick={() => run("Loading…", async () => {})}>
            Retry
          </button>
        </p>
      )}

      {results.length > 0 && (
        <ul className="mt-2 text-sm">
          {results.map((result, index) => (
            <li key={index} className={result.status === "ok" ? "text-green-700" : "text-red-700"}>
              <span className="break-all font-medium">{result.file_name}</span>:{" "}
              {result.status === "ok" ? `uploaded. ${result.message}` : result.message}
            </li>
          ))}
        </ul>
      )}

      {documents?.length === 0 && <p className="mt-2 text-sm text-gray-600">No documents yet.</p>}
      {documents && documents.length > 0 && (
        <ul className="mt-3 divide-y divide-gray-200 border-y border-gray-200">
          {documents.map((document) => (
            <li key={document.document_id} className="flex items-center justify-between gap-3 py-2">
              <span className="min-w-0 text-sm">
                <span className="break-all">{document.file_name}</span>
                <span className="text-gray-500">
                  {" "}
                  · {document.page_count} {document.page_count === 1 ? "page" : "pages"}
                </span>
              </span>
              <button
                type="button"
                disabled={busy !== ""}
                onClick={() => {
                  setResults([]);
                  run("Deleting…", () => deleteDocument(document.document_id));
                }}
                className="text-sm text-red-700 underline disabled:opacity-50"
              >
                Delete
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
