"""Try retrieval on stored documents.  Usage: python search.py USERNAME "question" ..."""

import sys

from app import accounts, config, store

sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles cannot print every symbol

if len(sys.argv) < 3:
    sys.exit(__doc__)

username, *questions = sys.argv[1:]
user_id = accounts.user_id_for(username)
if user_id is None:
    sys.exit(f"There is no account named {username!r}.")
for question in questions:
    print(f"\nQ: {question}")
    results = store.search(user_id, question, config.SEARCH_K)
    if not results:
        print("  No documents are stored for this user.")
    for rank, result in enumerate(results, start=1):
        preview = " ".join(result.text.split())[:90]
        print(f"  {rank}. {result.distance:.3f}  {result.file_name} p{result.page}  {preview}")
