import { DocumentInfo } from "./api";

/** "leave_policy-2026.pdf" becomes "leave policy 2026". */
function title(fileName: string): string {
  return fileName.replace(/\.pdf$/i, "").replace(/[_-]+/g, " ").trim();
}

/** Starter questions made from the names of the uploaded files. */
export function exampleQuestions(documents: DocumentInfo[]): string[] {
  const names = documents.map((document) => title(document.file_name));
  const questions = names.slice(0, 3).map((name) => `What are the key rules in ${name}?`);

  // Two files whose names differ only in numbers are probably versions of each other.
  const stem = (name: string) => name.toLowerCase().replace(/\d+/g, "").trim();
  const first = names.find((name) => names.some((other) => other !== name && stem(other) === stem(name)));
  if (first) {
    const [older, newer] = names.filter((name) => stem(name) === stem(first)).sort();
    questions.unshift(`What changed between ${older} and ${newer}?`);
  }
  return questions.slice(0, 3);
}
