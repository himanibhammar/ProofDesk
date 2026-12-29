"""Try retrieval on stored documents.  Usage: python search.py SESSION_ID "question" ..."""

import sys

from app import config, store

sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles cannot print every symbol

if len(sys.argv) < 3:
    sys.exit(__doc__)

session_id, *questions = sys.argv[1:]
for question in questions:
    print(f"\nQ: {question}")
    results = store.search(session_id, question, config.SEARCH_K)
    if not results:
        print("  No documents are stored for this session.")
    for rank, result in enumerate(results, start=1):
        preview = " ".join(result.text.split())[:90]
        print(f"  {rank}. {result.distance:.3f}  {result.file_name} p{result.page}  {preview}")
