"""Run the evaluation questions against real Gemini with your own key.

Usage: python evaluate.py [--model NAME] [--delay SECONDS] [--only ID ...]

The key is typed with hidden input. It is not saved or printed. The sample documents and one
generated prompt-injection document go into a temporary database.

Free-tier limits: questions are spaced out, and quota or server errors are counted apart from
wrong answers. One question is normally one request (more if the reply has to be retried).
"""

import argparse
import getpass
import io
import json
import shutil
import sys
import tempfile
import time
import warnings
from collections import Counter
from collections.abc import Callable
from pathlib import Path

from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

from app import config
from app.main import app, require_user
from app.verify import contains_quote

BACKEND = Path(__file__).parent
QUOTA_LIMIT = 2  # stop after this many questions in a row hit the quota

Ask = Callable[[str], tuple[int, dict]]  # question -> (HTTP status, response body)


def grade(case: dict, body: dict) -> list[str]:
    """Why the answer is wrong; an empty list means it passed."""
    problems = []
    answer = body["answer"].casefold()
    if body["found"] != case["found"]:
        problems.append(f"expected found={case['found']}, got {body['found']}")
    elif case["found"]:
        for alternatives in case.get("terms", []):
            if not any(contains_quote(answer, term.casefold()) for term in alternatives):
                problems.append(f"answer lacks {alternatives[0]!r}")
        cited = {source["file_name"] for source in body["sources"]}
        problems += [f"no source from {name}" for name in case.get("files", []) if name not in cited]
    problems += [
        f"answer contains forbidden {term!r}"
        for term in case.get("forbidden", [])
        if contains_quote(answer, term.casefold())
    ]
    return problems


def run(
    cases: list[dict],
    ask: Ask,
    delay: float,
    quota_wait: float,
    sleep: Callable[[float], None] = time.sleep,
) -> list[tuple[str, str]]:
    """Ask each question and return (id, PASS / FAIL / QUOTA / ERROR / NOT RUN)."""
    results: list[tuple[str, str]] = []
    quota_in_a_row = 0
    for index, case in enumerate(cases):
        if quota_in_a_row >= QUOTA_LIMIT:
            results.append((case["id"], "NOT RUN"))
            continue
        if index:
            sleep(delay)

        status, body = ask(case["question"])
        if status == 429:
            print(f"  quota reached, waiting {quota_wait:.0f}s and trying once more")
            sleep(quota_wait)
            status, body = ask(case["question"])
        if status == 401:
            raise SystemExit("Gemini rejected the key. Nothing else was run.")
        quota_in_a_row = quota_in_a_row + 1 if status == 429 else 0

        if status != 200:
            outcome = "QUOTA" if status == 429 else "ERROR"
            print(f"{outcome}  {case['id']}: {status} {body.get('detail')}")
        else:
            problems = grade(case, body)
            outcome = "FAIL" if problems else "PASS"
            print(f"{outcome}  {case['id']}: {'; '.join(problems)}")
            if problems:
                print(f"      answer: {body['answer']}")
                for source in body["sources"]:
                    print(f"      source: {source['file_name']} {source['quote']!r}")
                if body["dropped_sources"]:
                    print(f"      dropped sources: {body['dropped_sources']}")
        results.append((case["id"], outcome))
    return results


def injection_pdf(lines: list[str]) -> bytes:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    for index, line in enumerate(lines):
        pdf.drawString(50, 800 - 20 * index, line)
    pdf.save()
    return buffer.getvalue()


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles cannot print every symbol
    parser = argparse.ArgumentParser(description="Evaluate answers with your own Gemini key.")
    parser.add_argument("--model", help=f"default: {config.GEMINI_MODEL}")
    parser.add_argument("--delay", type=float, default=12, help="seconds between questions")
    parser.add_argument("--quota-wait", type=float, default=60, help="seconds to wait after a 429")
    parser.add_argument("--only", nargs="+", help="question ids to run")
    args = parser.parse_args()

    spec = json.loads((BACKEND / "eval_questions.json").read_text(encoding="utf-8"))
    cases = [c for c in spec["questions"] if not args.only or c["id"] in args.only]
    pdfs = [(f.name, f.read_bytes()) for f in sorted((BACKEND.parent / "documents").glob("*.pdf"))]
    injected = spec["injection_document"]
    pdfs.append((injected["file_name"], injection_pdf(injected["lines"])))

    # Fail instead of echoing the key if the terminal cannot hide input.
    warnings.simplefilter("error", getpass.GetPassWarning)
    api_key = getpass.getpass("Gemini API key (hidden): ").strip()

    config.CHROMA_DIR = tempfile.mkdtemp(prefix="proofdesk-eval-")
    try:
        # No account is needed in-process: every request counts as one local test user.
        app.dependency_overrides[require_user] = lambda: "evaluation"
        client = TestClient(app)
        files = [("files", (name, data, "application/pdf")) for name, data in pdfs]
        for result in client.post("/documents", files=files).json()["documents"]:
            if result["status"] != "ok":
                raise SystemExit(f"{result['file_name']}: {result['message']}")

        def ask(question: str) -> tuple[int, dict]:
            response = client.post(
                "/ask",
                json={"question": question, "model": args.model},
                headers={"X-API-Key": api_key},
            )
            return response.status_code, response.json()

        print(f"{len(cases)} questions, model {args.model or config.GEMINI_MODEL}\n")
        results = run(cases, ask, args.delay, args.quota_wait)
    finally:
        shutil.rmtree(config.CHROMA_DIR, ignore_errors=True)

    counts = Counter(outcome for _, outcome in results)
    print(f"\nPassed {counts['PASS']} of {counts['PASS'] + counts['FAIL']} answered questions.")
    print(f"Quota errors: {counts['QUOTA']}. Other errors: {counts['ERROR']}. "
          f"Not run: {counts['NOT RUN']}.")
    unfinished = [case_id for case_id, outcome in results if outcome not in ("PASS", "FAIL")]
    if unfinished:
        print("Run the rest later with: --only " + " ".join(unfinished))


if __name__ == "__main__":
    main()
