"use client";

import { useEffect, useState } from "react";
import { ExternalLink } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { getPdf } from "../lib/pdfStore";

/** Which file to show, and where. `request` changes on every click, to jump there again. */
export type ViewRequest = {
  documentId: string;
  page: number;
  request: number;
};

type State =
  | { status: "loading" }
  | { status: "ready"; url: string }
  | { status: "missing" }
  | { status: "unavailable" };

/** The browser's own PDF viewer, showing the local copy. Give it `key={documentId}`. */
export default function PdfViewer({ view, fileName }: { view: ViewRequest; fileName: string }) {
  const [state, setState] = useState<State>({ status: "loading" });

  useEffect(() => {
    let url = "";
    let closed = false;
    getPdf(view.documentId)
      .then((blob) => {
        if (closed) return;
        if (!blob) return setState({ status: "missing" });
        url = URL.createObjectURL(blob);
        setState({ status: "ready", url });
      })
      .catch(() => !closed && setState({ status: "unavailable" }));
    return () => {
      closed = true;
      if (url) URL.revokeObjectURL(url);
    };
  }, [view.documentId]);

  if (state.status === "loading") {
    return <Skeleton aria-label="Loading the PDF" className="m-4 flex-1" />;
  }
  if (state.status === "missing") {
    return <p className="p-4 text-sm text-muted-foreground">Delete and upload again to preview.</p>;
  }
  if (state.status === "unavailable") {
    return (
      <p className="p-4 text-sm text-muted-foreground">
        This browser is not letting ProofDesk store files, so there is no preview. Chat still works.
      </p>
    );
  }

  const address = `${state.url}#page=${view.page}`;
  // False in browsers that cannot show a PDF inside a page, such as Chrome on Android.
  const inline = navigator.pdfViewerEnabled;

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex items-center gap-2 border-b px-4 py-2">
        <p className="min-w-0 flex-1 text-xs">
          <span className="block truncate font-medium" title={fileName}>
            {fileName}
          </span>
          <span className="text-muted-foreground">Page {view.page}</span>
        </p>
        <a
          href={address}
          target="_blank"
          rel="noopener"
          className={buttonVariants({ variant: "outline", size: "sm" })}
        >
          <ExternalLink aria-hidden /> Open in new tab
        </a>
      </div>
      {inline ? (
        // A new key reloads the viewer, which is how it moves to another page.
        <iframe key={view.request} src={address} title={fileName} className="min-h-0 w-full flex-1" />
      ) : (
        <p className="p-4 text-sm text-muted-foreground">
          This browser cannot show PDFs inside the page. Use “Open in new tab”.
        </p>
      )}
    </div>
  );
}
