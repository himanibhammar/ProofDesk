"use client";

import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { ReactNode } from "react";
import { ArrowLeft, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "@/components/ui/sheet";

type Props = {
  wide: boolean;
  open: boolean;
  onClose: () => void;
  title: string;
  onBack?: () => void; // shown when there is evidence to go back to
  large: boolean; // a PDF needs more room than quotes
  children: ReactNode;
};

/** The one right-hand area: beside the chat on wide screens, a drawer on narrow ones. */
export default function RightPanel({ wide, open, onClose, title, onBack, large, children }: Props) {
  const reduce = useReducedMotion();
  const back = onBack && (
    <Button variant="ghost" size="sm" onClick={onBack}>
      <ArrowLeft aria-hidden /> Evidence
    </Button>
  );
  const body = large ? "flex min-h-0 flex-1 flex-col" : "min-h-0 flex-1 overflow-y-auto p-4";

  if (!wide) {
    return (
      <Sheet open={open} onOpenChange={(next) => !next && onClose()}>
        <SheetContent className={`gap-0 ${large ? "data-[side=right]:w-full" : ""}`}>
          <SheetHeader className="flex-row items-center gap-3 border-b pr-12">
            <SheetTitle>{title}</SheetTitle>
            {back}
            <SheetDescription className="sr-only">
              Quotes, passages and the PDF behind an answer.
            </SheetDescription>
          </SheetHeader>
          <div className={body}>{children}</div>
        </SheetContent>
      </Sheet>
    );
  }

  return (
    <AnimatePresence initial={false}>
      {open && (
        <motion.aside
          aria-label={title}
          initial={{ width: 0 }}
          animate={{ width: "auto" }}
          exit={{ width: 0 }}
          transition={{ duration: reduce ? 0 : 0.2 }}
          className="shrink-0 overflow-hidden border-l bg-white"
        >
          {/* Fixed widths, so the text does not re-wrap while the panel opens. */}
          <div className={`flex h-full flex-col ${large ? "w-[380px] xl:w-[540px]" : "w-[340px]"}`}>
            <div className="flex h-12 shrink-0 items-center gap-2 border-b px-4">
              <h2 className="text-sm font-semibold">{title}</h2>
              {back}
              <Button
                variant="ghost"
                size="icon-sm"
                aria-label="Close panel"
                onClick={onClose}
                className="ml-auto"
              >
                <X aria-hidden />
              </Button>
            </div>
            <div className={body}>{children}</div>
          </div>
        </motion.aside>
      )}
    </AnimatePresence>
  );
}
