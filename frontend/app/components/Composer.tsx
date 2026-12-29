"use client";

import { FormEvent, KeyboardEvent, Ref } from "react";
import { Paperclip, Send } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

type Props = {
  ref: Ref<HTMLTextAreaElement>;
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  onUpload: () => void;
  canSend: boolean;
  uploading: boolean;
};

export default function Composer({ ref, value, onChange, onSubmit, onUpload, canSend, uploading }: Props) {
  function submit(event: FormEvent) {
    event.preventDefault();
    onSubmit();
  }

  /** Enter sends; Shift+Enter starts a new line. */
  function onKeyDown(event: KeyboardEvent) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      onSubmit();
    }
  }

  return (
    <form onSubmit={submit} className="rounded-lg border border-input bg-white p-2 shadow-sm focus-within:border-teal">
      <Textarea
        ref={ref}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={onKeyDown}
        maxLength={2000}
        rows={2}
        placeholder="Ask a question about your documents…"
        aria-label="Question"
        className="max-h-40 min-h-14 resize-none border-0 bg-transparent px-2 text-base shadow-none focus-visible:ring-0"
      />
      <div className="flex items-center justify-between">
        <Button variant="ghost" size="icon" aria-label="Upload PDFs" disabled={uploading} onClick={onUpload}>
          <Paperclip aria-hidden />
        </Button>
        <Button type="submit" size="lg" disabled={!canSend || !value.trim()}>
          <Send aria-hidden /> Ask
        </Button>
      </div>
    </form>
  );
}
