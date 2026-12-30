"""Ask real questions with your own Gemini key.

Usage: python live_test.py [--model NAME] FILE_OR_FOLDER ...

The key is typed with hidden input. It is not saved or printed. Documents go into a
temporary database, so your normal data is not touched.
"""

import argparse
import getpass
import shutil
import sys
import tempfile
import warnings
from pathlib import Path

from fastapi.testclient import TestClient

from app import config
from app.main import app, require_user

sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles cannot print every symbol

parser = argparse.ArgumentParser(description="Ask real questions with your own Gemini key.")
parser.add_argument("paths", nargs="+", type=Path, help="PDF files or folders of PDFs")
parser.add_argument("--model", help=f"default: {config.GEMINI_MODEL}")
args = parser.parse_args()

pdfs = [f for p in args.paths for f in (sorted(p.glob("*.pdf")) if p.is_dir() else [p])]

# Fail instead of echoing the key if the terminal cannot hide input.
warnings.simplefilter("error", getpass.GetPassWarning)
api_key = getpass.getpass("Gemini API key (hidden): ").strip()

config.CHROMA_DIR = tempfile.mkdtemp(prefix="proofdesk-live-")
# No account is needed in-process: every request counts as one local test user.
app.dependency_overrides[require_user] = lambda: "live-test"
try:
    client = TestClient(app)
    files = [("files", (f.name, f.read_bytes(), "application/pdf")) for f in pdfs]
    for result in client.post("/documents", files=files).json()["documents"]:
        print(f"{result['file_name']}: {result['status']} {result['message']}")

    while question := input("\nQuestion (empty to quit): ").strip():
        response = client.post(
            "/ask",
            json={"question": question, "model": args.model},
            headers={"X-API-Key": api_key},
        )
        body = response.json()
        if response.status_code != 200:
            print(f"Error {response.status_code}: {body['detail']}")
            continue
        print(f"found: {body['found']}\nanswer: {body['answer']}")
        for source in body["sources"]:
            print(f"  source: {source['file_name']} p{source['page']}\n    quote: {source['quote']!r}")
        if body["dropped_sources"]:
            print(f"  ({body['dropped_sources']} source(s) failed verification and were dropped)")
        print("retrieved:")
        for passage in body["passages"]:
            print(f"  {passage['distance']:.3f}  {passage['file_name']} p{passage['page']}  {passage['chunk_id']}")
finally:
    shutil.rmtree(config.CHROMA_DIR, ignore_errors=True)
