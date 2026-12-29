"""Print the chunks the app would make from PDFs.  Usage: python show_chunks.py FILE..."""

import sys
from pathlib import Path

from app import config
from app.chunking import build_chunks
from app.pdf import PdfError, extract_pdf

sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles cannot print every symbol

for path in map(Path, sys.argv[1:]):
    try:
        pdf = extract_pdf(path.read_bytes())
    except PdfError as error:
        print(f"===== {path.name}: {error}")
        continue
    chunks = build_chunks(
        pdf.pages,
        document_id=path.stem,
        file_name=path.name,
        file_hash="",
        size=config.CHUNK_SIZE,
        overlap=config.CHUNK_OVERLAP,
    )
    print(f"===== {path.name}: {pdf.page_count} page(s), {len(chunks)} chunk(s)")
    for chunk in chunks:
        print(f"----- {chunk.chunk_id} (page {chunk.page}, {len(chunk.text)} characters)")
        print(chunk.text)
