"""Split page text into overlapping chunks without cutting words or crossing pages."""

from dataclasses import dataclass

# How much of the first page we keep as the document's title and opening lines.
OPENING_LINES = 6
OPENING_CHARS = 500


@dataclass
class Chunk:
    chunk_id: str
    document_id: str
    file_name: str
    file_hash: str
    page: int
    opening: str  # title and first lines of the document
    text: str


def split_text(text: str, size: int, overlap: int) -> list[str]:
    """Cut text into pieces of at most `size` characters.

    Prefers to cut at a line end (so table rows stay whole), then at a space.
    Only a single word longer than half a chunk can ever be cut.
    """
    if not 0 <= overlap < size // 2:
        raise ValueError("Chunk overlap must be less than half the chunk size.")

    chunks: list[str] = []
    start = 0
    while len(text) - start > size:
        end = start + size
        # Never cut in the first half of a chunk, so chunks do not get tiny.
        cut = text.rfind("\n", start + size // 2, end + 1)
        if cut == -1:
            cut = text.rfind(" ", start + size // 2, end + 1)
        if cut == -1:
            cut = end
        chunks.append(text[start:cut].strip())

        # Start the next chunk about `overlap` characters back, on a line or word.
        back = cut - overlap - 1
        boundary = text.find("\n", back, cut)
        if boundary == -1:
            boundary = text.find(" ", back, cut)
        start = boundary + 1 if boundary != -1 else cut

    last = text[start:].strip()
    if last:
        chunks.append(last)
    return chunks


def opening_of(text: str) -> str:
    return "\n".join(text.split("\n")[:OPENING_LINES])[:OPENING_CHARS]


def build_chunks(
    pages: list[tuple[int, str]],
    *,
    document_id: str,
    file_name: str,
    file_hash: str,
    size: int,
    overlap: int,
) -> list[Chunk]:
    """Chunk each page on its own, so every chunk has exactly one page number."""
    opening = opening_of(pages[0][1]) if pages else ""
    return [
        Chunk(
            chunk_id=f"{document_id}-p{number}-c{index}",
            document_id=document_id,
            file_name=file_name,
            file_hash=file_hash,
            page=number,
            opening=opening,
            text=piece,
        )
        for number, text in pages
        for index, piece in enumerate(split_text(text, size, overlap))
    ]
