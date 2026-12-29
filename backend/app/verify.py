"""Check the model's quotes against the chunks we retrieved."""

import re

from pydantic import BaseModel

from app.answering import Source
from app.store import SearchResult


class Citation(BaseModel):
    """A source whose quote was found. File and page come from our stored data."""

    chunk_id: str
    file_name: str
    page: int
    quote: str


def _collapse(text: str) -> str:
    """Turn every run of spaces and line breaks into one space."""
    return " ".join(text.split())


def contains_quote(text: str, quote: str) -> bool:
    """True if the quote is one continuous span of the text, ignoring whitespace differences."""
    words = _collapse(quote)
    if not words:
        return False
    pattern = re.escape(words)
    # A match must not start or end inside a word or number:
    # "2 days" is not proof when the document says "22 days".
    if words[0].isalnum():
        pattern = r"(?<!\w)(?<!\d[.,])" + pattern
    if words[-1].isalnum():
        pattern += r"(?!\w)(?![.,]\d)"
    return re.search(pattern, _collapse(text)) is not None


def verify_sources(sources: list[Source], passages: list[SearchResult]) -> list[Citation]:
    """Keep the sources that cite a retrieved chunk and quote it exactly. Change nothing."""
    by_id = {passage.chunk_id: passage for passage in passages}
    citations = []
    for source in sources:
        passage = by_id.get(source.chunk_id)
        if passage and contains_quote(passage.text, source.quote):
            citations.append(
                Citation(
                    chunk_id=passage.chunk_id,
                    file_name=passage.file_name,
                    page=passage.page,
                    quote=source.quote,
                )
            )
    return citations
