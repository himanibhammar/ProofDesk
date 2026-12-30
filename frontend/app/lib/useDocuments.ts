"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  DocumentInfo,
  UploadResult,
  deleteDocument,
  errorMessage,
  listDocuments,
  uploadDocuments,
} from "./api";
import { getAuth } from "./auth";
import { deletePdf, savePdf } from "./pdfStore";

/** The document list and everything that changes it. */
export function useDocuments() {
  const [documents, setDocuments] = useState<DocumentInfo[] | null>(null);
  const [results, setResults] = useState<UploadResult[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  // Goes up whenever the set of documents changes, so old chat messages can be cleared.
  const [version, setVersion] = useState(0);
  const knownIds = useRef("");

  const show = useCallback((list: DocumentInfo[]) => {
    const ids = list.map((document) => document.document_id).join();
    if (ids !== knownIds.current) {
      knownIds.current = ids;
      setVersion((current) => current + 1);
    }
    setDocuments(list);
  }, []);

  useEffect(() => {
    listDocuments()
      .then(show)
      .catch((caught) => setError(errorMessage(caught)));
  }, [show]);

  /** Run one action, then reload the list so it shows what the backend really has. */
  async function run(label: string, action: () => Promise<void>) {
    setBusy(label);
    setError("");
    try {
      await action();
      show(await listDocuments());
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusy("");
    }
  }

  return {
    documents,
    results,
    error,
    busy,
    version,
    upload(files: File[]) {
      if (busy || files.length === 0) return;
      setResults([]);
      run("Uploading and indexing…", async () => {
        const token = getAuth()?.token;
        const uploaded = await uploadDocuments(files);
        setResults(uploaded);
        // The backend answers in the order the files were sent. Saving is not waited for,
        // so a slow or broken browser store cannot hold up the app.
        uploaded.forEach((result, index) => {
          // Not if the user signed out while the upload was running.
          if (result.document_id && getAuth()?.token === token) {
            void savePdf(result.document_id, files[index]);
          }
        });
      });
    },
    remove(documentId: string) {
      setResults([]);
      run("Deleting…", async () => {
        await deleteDocument(documentId);
        void deletePdf(documentId);
      });
    },
    /** Hide the last upload's per-file results. */
    dismissResults() {
      setResults([]);
    },
    retry() {
      run("Loading…", async () => {});
    },
  };
}

export type Library = ReturnType<typeof useDocuments>;
