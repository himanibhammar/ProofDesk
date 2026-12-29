"use client";

import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { ReactNode } from "react";
import { TriangleAlert } from "lucide-react";
import { Button } from "@/components/ui/button";
import { collapse } from "../lib/motion";

/** Content that grows and shrinks when shown or hidden. */
export function Collapse({ open, children }: { open: boolean; children: ReactNode }) {
  const reduce = useReducedMotion();
  return (
    <AnimatePresence initial={false}>
      {open && (
        <motion.div
          variants={collapse}
          initial="hidden"
          animate="shown"
          exit="gone"
          transition={reduce ? { duration: 0 } : undefined}
          className="overflow-hidden"
        >
          {children}
        </motion.div>
      )}
    </AnimatePresence>
  );
}

export function ErrorNote({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="flex gap-2 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800">
      <TriangleAlert aria-hidden className="mt-0.5 size-4 shrink-0" />
      <p className="min-w-0 flex-1 break-words">{message}</p>
      {onRetry && (
        <Button variant="link" size="xs" className="text-red-800" onClick={onRetry}>
          Retry
        </Button>
      )}
    </div>
  );
}
