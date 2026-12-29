"use client";

import { motion } from "motion/react";
import { useState } from "react";
import { ChevronDown, FileText } from "lucide-react";
import { Button } from "@/components/ui/button";
import { AskResponse, documentIdOf } from "../lib/api";
import { fade } from "../lib/motion";
import { Collapse } from "./shared";
import ViewInPdf from "./ViewInPdf";

type Props = {
  response: AskResponse;
  selected: number | null; // index of the source shown in the evidence panel
  onSelect: (index: number) => void;
  onView: (documentId: string, page: number) => void;
};

export default function Answer({ response, selected, onSelect, onView }: Props) {
  const { found, answer, sources, passages, dropped_sources } = response;
  const [open, setOpen] = useState(true);

  return (
    <motion.div variants={fade} initial="hidden" animate="shown" className="space-y-3">
      {found ? (
        <p className="leading-7 break-words whitespace-pre-wrap">{answer}</p>
      ) : (
        <div className="rounded-md border border-amber-300 bg-amber-50 p-3">
          <p className="text-sm font-semibold text-amber-900">No proof, no answer</p>
          <p className="mt-1 break-words whitespace-pre-wrap">{answer}</p>
        </div>
      )}

      {sources.length > 0 && (
        <div>
          <Button variant="ghost" size="sm" className="-ml-2" aria-expanded={open} onClick={() => setOpen(!open)}>
            Sources ({sources.length})
            <ChevronDown aria-hidden className={`transition-transform ${open ? "rotate-180" : ""}`} />
          </Button>
          <Collapse open={open}>
            <ul className="space-y-2 pt-2">
              {sources.map((source, index) => (
                <li key={index}>
                  <button
                    type="button"
                    onClick={() => onSelect(index)}
                    aria-pressed={selected === index}
                    className={`flex w-full cursor-pointer gap-3 rounded-md border p-3 text-left text-sm transition-colors focus-visible:outline-2 focus-visible:outline-teal ${
                      selected === index ? "border-teal bg-teal-soft" : "bg-white hover:border-teal"
                    }`}
                  >
                    <FileText aria-hidden className="mt-0.5 size-4 shrink-0 text-teal" />
                    <span className="min-w-0">
                      <span className="block font-medium break-all">
                        {source.file_name}{" "}
                        <span className="font-normal text-muted-foreground">· Page {source.page}</span>
                      </span>
                      <span className="mt-1 block break-words whitespace-pre-wrap text-muted-foreground">
                        “{source.quote}”
                      </span>
                    </span>
                  </button>
                  <ViewInPdf response={response} source={source} onView={onView} />
                </li>
              ))}
            </ul>
          </Collapse>
        </div>
      )}

      {dropped_sources > 0 && (
        <p className="text-sm text-amber-900">
          {dropped_sources} source(s) were left out because the quote could not be found.
        </p>
      )}

      {sources.length === 0 && passages.length > 0 && (
        <Button variant="link" size="sm" className="px-0" onClick={() => onSelect(0)}>
          See what was retrieved
        </Button>
      )}
    </motion.div>
  );
}
