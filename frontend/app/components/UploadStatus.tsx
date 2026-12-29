"use client";

import { AnimatePresence, motion } from "motion/react";
import { CircleCheck, CircleX, LoaderCircle, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { rise } from "../lib/motion";
import { Library } from "../lib/useDocuments";

/** Progress and per-file results, shown where they can be seen on any screen size. */
export default function UploadStatus({ library }: { library: Library }) {
  const { busy, results } = library;
  return (
    <AnimatePresence>
      {(busy || results.length > 0) && (
        <motion.div
          variants={rise}
          initial="hidden"
          animate="shown"
          exit="gone"
          role="status"
          className="rounded-md border bg-white p-3 text-sm"
        >
          {busy ? (
            <p className="flex items-center gap-2 text-muted-foreground">
              <LoaderCircle aria-hidden className="size-4 animate-spin" />
              {busy}
            </p>
          ) : (
            <div className="flex items-start gap-2">
              <ul className="max-h-32 min-w-0 flex-1 space-y-1 overflow-y-auto">
                {results.map((result, index) => {
                  const ok = result.status === "ok";
                  const Icon = ok ? CircleCheck : CircleX;
                  return (
                    <li key={index} className={`flex gap-2 ${ok ? "text-teal" : "text-destructive"}`}>
                      <Icon aria-hidden className="mt-0.5 size-4 shrink-0" />
                      <span className="min-w-0 break-words">
                        <span className="font-medium break-all">{result.file_name}</span>:{" "}
                        {ok ? `uploaded. ${result.message}` : result.message}
                      </span>
                    </li>
                  );
                })}
              </ul>
              <Button variant="ghost" size="icon-xs" aria-label="Dismiss" onClick={library.dismissResults}>
                <X aria-hidden />
              </Button>
            </div>
          )}
        </motion.div>
      )}
    </AnimatePresence>
  );
}
