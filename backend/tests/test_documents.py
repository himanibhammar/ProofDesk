import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from app import config
from app.chunking import build_chunks, split_text
from app.main import app
from app.pdf import PdfError, extract_pdf

client = TestClient(app)
HEADERS = {"X-Session-ID": "test-session-0000000001"}


def make_pdf(*pages: list[str], password: str | None = None) -> bytes:
    """Build a PDF with one text line per list item."""
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, encrypt=password)
    for lines in pages:
        for index, line in enumerate(lines):
            pdf.drawString(50, 800 - 20 * index, line)
        pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def make_scanned_pdf() -> bytes:
    """A page holding only a picture, like a scan."""
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.drawImage(ImageReader(Image.new("RGB", (100, 100), "gray")), 50, 600)
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def upload(*files: tuple[str, bytes], headers: dict[str, str] = HEADERS):
    parts = [("files", (name, data, "application/pdf")) for name, data in files]
    return client.post("/documents", files=parts, headers=headers)


def test_upload_reports_pages_and_chunks() -> None:
    result = upload(("two.pdf", make_pdf(["First page"], ["Second page"]))).json()
    document = result["documents"][0]
    assert document["status"] == "ok"
    assert document["page_count"] == 2
    assert document["chunk_count"] == 2
    assert document["document_id"]


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (b"", "empty"),
        (b"just text renamed to .pdf", "not a PDF"),
        (b"%PDF-1.7\nnot really", "corrupted"),
        (make_pdf(["secret"], password="pw"), "password-protected"),
        (make_scanned_pdf(), "scanned"),
        (make_pdf([]), "blank"),
    ],
    ids=["empty", "not-pdf", "corrupted", "encrypted", "scanned", "blank"],
)
def test_unusable_files_get_a_clear_message(data: bytes, expected: str) -> None:
    with pytest.raises(PdfError, match=expected):
        extract_pdf(data)


def test_one_bad_file_does_not_fail_the_others() -> None:
    response = upload(("bad.pdf", b"nope"), ("good.pdf", make_pdf(["Hello"])))
    assert response.status_code == 200
    assert [d["status"] for d in response.json()["documents"]] == ["error", "ok"]


def test_partly_scanned_pdf_says_what_was_skipped() -> None:
    result = upload(("mixed.pdf", make_pdf(["Text"], []))).json()["documents"][0]
    assert result["status"] == "ok"
    assert "1 page(s)" in result["message"]


def test_size_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "MAX_FILE_MB", 0)
    result = upload(("big.pdf", make_pdf(["Hello"]))).json()["documents"][0]
    assert result["status"] == "error"
    assert "limit" in result["message"]


def test_file_count_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "MAX_FILES", 1)
    pdf = make_pdf(["Hello"])
    assert upload(("a.pdf", pdf), ("b.pdf", pdf)).status_code == 400


def test_session_id_is_required() -> None:
    pdf = make_pdf(["Hello"])
    assert upload(("a.pdf", pdf), headers={}).status_code == 422
    assert upload(("a.pdf", pdf), headers={"X-Session-ID": "short"}).status_code == 422


def test_wide_gaps_become_column_marks() -> None:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    for y, row in [(800, ("Item", "Cost", "Limit")), (780, ("Hotel room", "100", "200"))]:
        for x, cell in zip((50, 250, 400), row):
            pdf.drawString(x, y, cell)
    pdf.save()
    text = extract_pdf(buffer.getvalue()).pages[0][1]
    assert text == "Item | Cost | Limit\nHotel room | 100 | 200"


def test_split_keeps_words_whole_and_overlaps() -> None:
    words = [f"word{number:04d}" for number in range(500)]
    chunks = split_text(" ".join(words), size=200, overlap=50)
    assert all(len(chunk) <= 200 for chunk in chunks)
    assert all(set(chunk.split()) <= set(words) for chunk in chunks)
    assert {word for chunk in chunks for word in chunk.split()} == set(words)
    for first, second in zip(chunks, chunks[1:]):
        assert second.split()[0] in first.split()


def test_split_keeps_lines_whole() -> None:
    lines = [f"Row {number} | value {number}" for number in range(100)]
    chunks = split_text("\n".join(lines), size=200, overlap=50)
    assert all(set(chunk.split("\n")) <= set(lines) for chunk in chunks)


def test_split_handles_text_without_spaces() -> None:
    chunks = split_text("x" * 450, size=200, overlap=50)
    assert [len(chunk) for chunk in chunks] == [200, 200, 50]


def test_chunks_stay_on_their_page_and_carry_metadata() -> None:
    chunks = build_chunks(
        [(1, "Title\nReplaces the old one."), (3, "Later page")],
        document_id="doc",
        file_name="f.pdf",
        file_hash="hash",
        size=1000,
        overlap=150,
    )
    assert [(c.page, c.text) for c in chunks] == [
        (1, "Title\nReplaces the old one."),
        (3, "Later page"),
    ]
    assert all(c.opening == "Title\nReplaces the old one." for c in chunks)
    assert len({c.chunk_id for c in chunks}) == 2


def test_small_fonts_keep_word_spaces() -> None:
    # At 9 pt a space is narrower than pdfplumber's default 3 pt word tolerance.
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.setFont("Helvetica", 9)
    pdf.drawString(50, 800, "Leave builds up every month")
    pdf.save()
    assert extract_pdf(buffer.getvalue()).pages[0][1] == "Leave builds up every month"


def test_words_without_space_characters_are_separated() -> None:
    # LaTeX PDFs have no space characters: each word is just placed a little further right.
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.setFont("Helvetica", 10)
    x = 50.0
    for word in ("attention", "is", "all"):
        pdf.drawString(x, 800, word)
        x += pdf.stringWidth(word, "Helvetica", 10) + 2.2
    pdf.save()
    assert extract_pdf(buffer.getvalue()).pages[0][1] == "attention is all"
