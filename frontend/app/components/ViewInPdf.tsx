import { BookOpen } from "lucide-react";
import { Button } from "@/components/ui/button";
import { AskResponse, Citation, documentIdOf } from "../lib/api";

type Props = {
  response: AskResponse;
  source: Citation;
  onView: (documentId: string, page: number) => void;
};

/** Opens a citation's file at the cited page. */
export default function ViewInPdf({ response, source, onView }: Props) {
  const documentId = documentIdOf(response, source);
  if (!documentId) return null;

  return (
    <Button variant="link" size="xs" className="px-1" onClick={() => onView(documentId, source.page)}>
      <BookOpen aria-hidden /> View in PDF
    </Button>
  );
}
