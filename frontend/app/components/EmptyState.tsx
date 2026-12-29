"use client";

import { Upload } from "lucide-react";
import { DocumentInfo } from "../lib/api";
import { exampleQuestions } from "../lib/examples";

const STEPS = [
  ["Add your key", "Gemini, OpenAI or Anthropic. Kept only in this page."],
  ["Upload PDFs", "Text is read and indexed on the server."],
  ["Ask and check", "Each answer shows the file, page and quote."],
];

type Props = {
  documents: DocumentInfo[];
  busy: boolean;
  onUpload: () => void;
  onExample: (question: string) => void;
};

export default function EmptyState({ documents, busy, onUpload, onExample }: Props) {
  if (documents.length > 0) {
    return (
      <div className="py-10">
        <h2 className="text-2xl font-semibold tracking-tight">Ask about your documents</h2>
        <p className="mt-2 text-sm text-muted-foreground">
          Each question is answered on its own. Pick one to put it in the box, or write your own.
        </p>
        <ul className="mt-5 space-y-2">
          {exampleQuestions(documents).map((question) => (
            <li key={question}>
              <button
                type="button"
                onClick={() => onExample(question)}
                className="w-full cursor-pointer rounded-md border bg-white px-4 py-3 text-left text-sm break-words transition-colors hover:border-teal hover:bg-teal-soft focus-visible:outline-2 focus-visible:outline-teal"
              >
                {question}
              </button>
            </li>
          ))}
        </ul>
      </div>
    );
  }

  return (
    <div className="py-10">
      <h2 className="text-2xl font-semibold tracking-tight">Answers you can check</h2>
      <p className="mt-2 text-sm text-muted-foreground">No proof, no answer.</p>
      <button
        type="button"
        onClick={onUpload}
        disabled={busy}
        className="mt-5 flex w-full cursor-pointer flex-col items-center gap-2 rounded-lg border-2 border-dashed border-input bg-white px-4 py-10 transition-colors hover:border-teal hover:bg-teal-soft focus-visible:outline-2 focus-visible:outline-teal disabled:opacity-50"
      >
        <Upload aria-hidden className="size-7 text-teal" />
        <span className="font-medium">Drop PDFs here, or click to choose</span>
        <span className="text-sm text-muted-foreground">Text PDFs only. Scans are not supported.</span>
      </button>
      <ol className="mt-5 grid gap-3 sm:grid-cols-3">
        {STEPS.map(([name, detail], index) => (
          <li key={name} className="rounded-md border bg-white p-3">
            <span className="grid size-6 place-items-center rounded bg-muted text-xs font-semibold">
              {index + 1}
            </span>
            <p className="mt-2 text-sm font-medium">{name}</p>
            <p className="mt-0.5 text-xs leading-5 text-muted-foreground">{detail}</p>
          </li>
        ))}
      </ol>
    </div>
  );
}
