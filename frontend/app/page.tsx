import Link from "next/link";
import { ArrowRight, Layers } from "lucide-react";
import ProofCard from "./landing/ProofCard";

const STEPS = [
  {
    title: "Upload PDFs",
    text: "Up to 10 files at a time, 10 MB each. They are indexed by the ProofDesk server, without any AI key.",
  },
  {
    title: "Add your AI key",
    text: "Gemini, OpenAI or Anthropic. The key stays in the page’s memory and is forgotten when you reload.",
  },
  {
    title: "Ask and check the quote",
    text: "Each answer names the file and page and shows the exact words. Open the PDF and read them there.",
  },
];

const REFUSALS = [
  "To show an answer when none of its quotes can be found in your documents.",
  "To accept a quote that was reworded or stitched together.",
  "To switch to another provider or model without telling you.",
];

// From "What doesn't work yet" in the README.
const LIMITS = [
  "A verified quote proves the words exist, not that they support the answer. Read it.",
  "Scanned pages are not read (no OCR), and rotated text comes out backwards.",
  "Columns and complex tables can be read in the wrong order.",
  "Search can miss facts in long documents, and large files are slow to index.",
  "Each question stands alone. It is built for English and for running locally.",
  "There is no password reset: a forgotten password means a new account.",
  "Gemini has been tried with a real key; OpenAI and Anthropic have not.",
];

const primary =
  "inline-flex items-center gap-2 rounded-md bg-accent-ink font-medium text-white hover:bg-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-ink";

export default function Landing() {
  return (
    <div className="min-h-svh bg-paper text-ink">
      <header className="mx-auto flex max-w-5xl items-center justify-between px-5 py-4">
        <p className="flex items-center gap-2 font-semibold">
          <span className="grid size-8 place-items-center rounded-md bg-ink text-paper">
            <Layers aria-hidden className="size-4" />
          </span>
          ProofDesk
        </p>
        <nav className="flex items-center gap-1">
          <Link href="/signin" className="rounded-md px-3 py-2 text-sm font-medium hover:bg-ink/5">
            Sign in
          </Link>
          <Link href="/signup" className={`${primary} px-3 py-2 text-sm`}>
            Get started
          </Link>
        </nav>
      </header>

      <main className="mx-auto max-w-5xl px-5">
        <section className="grid items-center gap-10 py-12 lg:grid-cols-2 lg:py-20">
          <div>
            <h1 className="font-serif text-5xl leading-[1.05] tracking-tight sm:text-6xl">
              No proof,
              <br />
              no answer.
            </h1>
            <p className="mt-5 max-w-md text-lg leading-8">
              Ask your PDFs a question and get an answer with the file, the page and the exact quote behind it.
            </p>
            <Link href="/signup" className={`${primary} mt-8 px-5 py-3`}>
              Get started <ArrowRight aria-hidden className="size-4" />
            </Link>
          </div>
          <ProofCard />
        </section>

        <section className="border-t border-ink/15 py-12">
          <h2 className="font-serif text-2xl">Three steps</h2>
          <ol className="mt-6 grid gap-8 sm:grid-cols-3">
            {STEPS.map((step, index) => (
              <li key={step.title}>
                <span className="font-serif text-3xl text-accent-ink">{index + 1}</span>
                <h3 className="mt-2 font-semibold">{step.title}</h3>
                <p className="mt-1 text-sm leading-6 text-muted-foreground">{step.text}</p>
              </li>
            ))}
          </ol>
        </section>

        <section className="grid gap-10 border-t border-ink/15 py-12 sm:grid-cols-2">
          <div>
            <h2 className="font-serif text-2xl">What it refuses to do</h2>
            <ul className="mt-4 list-disc space-y-2 pl-5 text-sm leading-6 marker:text-accent-ink">
              {REFUSALS.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          </div>
          <div>
            <h2 className="font-serif text-2xl">Current limits</h2>
            <ul className="mt-4 list-disc space-y-2 pl-5 text-sm leading-6 marker:text-accent-ink">
              {LIMITS.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          </div>
        </section>
      </main>

      <footer className="mx-auto max-w-5xl border-t border-ink/15 px-5 py-6 text-xs leading-5 text-muted-foreground">
        Your question and excerpts from your documents are sent to the AI provider you choose. Do not upload
        confidential documents unless that provider’s terms allow it.
      </footer>
    </div>
  );
}
