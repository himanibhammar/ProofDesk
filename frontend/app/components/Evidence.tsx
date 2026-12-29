"use client";

import { motion } from "motion/react";
import { useState } from "react";
import { ChevronDown, FileText } from "lucide-react";
import { Button } from "@/components/ui/button";
import { AskResponse } from "../lib/api";
import { highlight } from "../lib/motion";
import { Collapse } from "./shared";
import ViewInPdf from "./ViewInPdf";

type Props = {
  question: string;
  response: AskResponse;
  selected: number;
  onSelect: (index: number) => void;
  onView: (documentId: string, page: number) => void;
};

/** The quote behind an answer, the other quotes, and what search retrieved. */
export default function Evidence({ question, response, selected, onSelect, onView }: Props) {
  const [showPassages, setShowPassages] = useState(false);
  const { sources, passages } = response;
  const source = sources[selected];

  return (
    <div className="space-y-5">
      <p className="line-clamp-2 text-xs break-words text-muted-foreground">For: {question}</p>

      {source ? (
        <section>
          <h3 className="text-sm font-semibold">Selected quote</h3>
          {/* A new key restarts the flash each time another citation is chosen. */}
          <motion.figure
            key={`${source.chunk_id} ${selected}`}
            variants={highlight}
            initial="hidden"
            animate="shown"
            className="mt-2 rounded-md border border-teal p-3"
          >
            <blockquote className="text-sm leading-6 break-words whitespace-pre-wrap">“{source.quote}”</blockquote>
            <figcaption className="mt-3 flex gap-2 text-sm">
              <FileText aria-hidden className="mt-0.5 size-4 shrink-0 text-teal" />
              <span className="min-w-0 break-all">
                <strong className="font-medium">{source.file_name}</strong> · Page {source.page}
              </span>
            </figcaption>
          </motion.figure>
          <ViewInPdf response={response} source={source} onView={onView} />
        </section>
      ) : (
        <p className="text-sm text-muted-foreground">This answer has no verified source.</p>
      )}

      {sources.length > 1 && (
        <section>
          <h3 className="text-sm font-semibold">Other sources</h3>
          <ul className="mt-2 space-y-2">
            {sources.map(
              (other, index) =>
                index !== selected && (
                  <li key={index}>
                    <Button
                      variant="outline"
                      onClick={() => onSelect(index)}
                      className="h-auto w-full justify-start gap-2 py-2 text-left whitespace-normal"
                    >
                      <FileText aria-hidden className="text-teal" />
                      <span className="min-w-0 break-all">
                        {other.file_name} · Page {other.page}
                      </span>
                    </Button>
                    <ViewInPdf response={response} source={other} onView={onView} />
                  </li>
                ),
            )}
          </ul>
        </section>
      )}

      {passages.length > 0 && (
        <section className="border-t pt-3">
          <Button
            variant="ghost"
            size="sm"
            className="-ml-2"
            aria-expanded={showPassages}
            onClick={() => setShowPassages(!showPassages)}
          >
            Retrieved passages ({passages.length})
            <ChevronDown aria-hidden className={`transition-transform ${showPassages ? "rotate-180" : ""}`} />
          </Button>
          <Collapse open={showPassages}>
            <p className="pt-1 text-xs text-muted-foreground">Lower distance means closer to the question.</p>
            <ul className="mt-2 space-y-3">
              {passages.map((passage) => (
                <li key={passage.chunk_id} className="rounded-md bg-muted p-3 text-xs leading-5">
                  <p className="font-medium break-all">
                    {passage.file_name}, page {passage.page} · distance {passage.distance.toFixed(3)}
                  </p>
                  <p className="mt-1 break-words whitespace-pre-wrap text-muted-foreground">{passage.text}</p>
                </li>
              ))}
            </ul>
          </Collapse>
        </section>
      )}
    </div>
  );
}
