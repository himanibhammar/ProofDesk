"""Check that an upload is a readable PDF and extract its text page by page."""

import io
import logging
from dataclasses import dataclass

import pdfplumber
from pdfminer.pdfdocument import PDFPasswordIncorrect
from pdfplumber.page import Page
from pdfplumber.utils import cluster_objects

# pdfminer warns about harmless font quirks on many normal PDFs.
logging.getLogger("pdfminer").setLevel(logging.ERROR)
logger = logging.getLogger(__name__)

# A gap wider than this many text heights is treated as a table column break.
COLUMN_GAP_RATIO = 1.5
# Letters further apart than this fraction of the font size belong to different words.
# A fixed distance would glue words together in PDFs that have no space characters (LaTeX).
WORD_GAP_RATIO = 0.15
# Words whose tops differ by at most this many points are on the same line.
LINE_TOLERANCE = 3


class PdfError(Exception):
    """A file we cannot use. The message is shown to the user."""


@dataclass
class ExtractedPdf:
    page_count: int
    pages: list[tuple[int, str]]  # (page number from 1, text); only pages with text


def page_text(page: Page) -> str:
    """Return the page's lines top to bottom, marking wide gaps with ' | '."""
    words = page.extract_words(x_tolerance_ratio=WORD_GAP_RATIO)
    lines: list[str] = []
    for line in cluster_objects(words, "top", LINE_TOLERANCE):
        line.sort(key=lambda word: word["x0"])
        text = line[0]["text"]
        for previous, word in zip(line, line[1:]):
            height = word["bottom"] - word["top"]
            is_column = word["x0"] - previous["x1"] > COLUMN_GAP_RATIO * height
            text += (" | " if is_column else " ") + word["text"]
        lines.append(text)
    return "\n".join(lines)


def extract_pdf(data: bytes) -> ExtractedPdf:
    """Validate the bytes of an uploaded file and extract its text."""
    if not data:
        raise PdfError("The file is empty.")
    # The PDF format allows a little junk before the header.
    if b"%PDF-" not in data[:1024]:
        raise PdfError("This is not a PDF file.")

    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            page_count = len(pdf.pages)
            pages: list[tuple[int, str]] = []
            has_images = False
            for number, page in enumerate(pdf.pages, start=1):
                text = page_text(page)
                if text:
                    pages.append((number, text))
                elif page.images:
                    has_images = True
                page.close()  # frees the page's cached layout, or memory grows per page
    except Exception as error:
        # pdfplumber wraps pdfminer's exception, so look inside it.
        cause = error.args[0] if error.args else None
        if isinstance(error, PDFPasswordIncorrect) or isinstance(cause, PDFPasswordIncorrect):
            raise PdfError(
                "This PDF is password-protected. Remove the password and upload it again."
            ) from error
        logger.warning("PDF parsing failed: %s", type(error).__name__)
        raise PdfError("This PDF is corrupted and could not be read.") from error

    if page_count == 0:
        raise PdfError("No pages could be read. The PDF may be empty or corrupted.")
    if not pages:
        if has_images:
            raise PdfError(
                "No text found. This looks like a scanned PDF, and OCR is not supported."
            )
        raise PdfError("No text found in this PDF. It may be blank.")
    return ExtractedPdf(page_count=page_count, pages=pages)
