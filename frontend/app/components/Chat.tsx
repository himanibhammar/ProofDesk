"use client";

import { motion, useReducedMotion } from "motion/react";
import { useEffect, useRef } from "react";
import { Layers } from "lucide-react";
import { Skeleton } from "@/components/ui/skeleton";
import { rise } from "../lib/motion";
import { Turn } from "../lib/useChat";
import Answer from "./Answer";
import { ErrorNote } from "./shared";

export type Selection = { turnId: number; index: number };

type Props = {
  turns: Turn[];
  selection: Selection | null;
  onSelect: (selection: Selection) => void;
  onView: (documentId: string, page: number) => void;
};

/** Shown where the answer will appear. */
function Loading({ provider }: { provider: string }) {
  return (
    <div role="status">
      <p className="text-sm text-muted-foreground">Searching your documents and asking {provider}…</p>
      {["w-11/12", "w-full", "w-2/3"].map((width) => (
        <Skeleton key={width} aria-hidden className={`mt-3 h-3 motion-reduce:animate-none ${width}`} />
      ))}
    </div>
  );
}

export default function Chat({ turns, selection, onSelect, onView }: Props) {
  const latest = useRef<HTMLDivElement>(null);
  const reduce = useReducedMotion();
  const last = turns.at(-1);
  const lastState = `${last?.id} ${Boolean(last?.response || last?.error)}`;

  // Keep the newest question at the top of view, so its answer can be read from the start.
  useEffect(() => {
    latest.current?.scrollIntoView({ block: "start", behavior: reduce ? "auto" : "smooth" });
  }, [lastState, reduce]);

  return (
    <div className="space-y-8">
      {turns.map((turn) => (
        <motion.div
          key={turn.id}
          ref={turn === last ? latest : undefined}
          variants={rise}
          initial="hidden"
          animate="shown"
          className="scroll-mt-4 space-y-4"
        >
          <div className="flex flex-col items-end">
            <p className="text-xs text-muted-foreground">You · {turn.askedAt}</p>
            <p className="glass glass-tint mt-1 max-w-[85%] rounded-lg px-4 py-2.5 break-words whitespace-pre-wrap">
              {turn.question}
            </p>
          </div>
          <div className="flex gap-3">
            <span className="hidden size-8 shrink-0 place-items-center rounded-md bg-primary text-white sm:grid">
              <Layers aria-hidden className="size-4" />
            </span>
            <div aria-live="polite" className="glass min-w-0 flex-1 rounded-lg p-4">
              <p className="mb-1 text-sm font-semibold">ProofDesk</p>
              {turn.error ? (
                <ErrorNote message={turn.error} />
              ) : turn.response ? (
                <Answer
                  response={turn.response}
                  selected={selection?.turnId === turn.id ? selection.index : null}
                  onSelect={(index) => onSelect({ turnId: turn.id, index })}
                  onView={onView}
                />
              ) : (
                <Loading provider={turn.providerLabel} />
              )}
            </div>
          </div>
        </motion.div>
      ))}
    </div>
  );
}
