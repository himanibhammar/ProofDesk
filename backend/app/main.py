import hashlib
import uuid
from typing import Annotated, Literal

from fastapi import FastAPI, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app import config
from app.chunking import build_chunks
from app.pdf import PdfError, extract_pdf

app = FastAPI(title="ProofDesk")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[config.FRONTEND_ORIGIN],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)

# The browser generates this ID; it separates one user's documents from another's.
SessionId = Annotated[str, Header(alias="X-Session-ID", pattern=r"^[A-Za-z0-9_-]{16,64}$")]


class Health(BaseModel):
    status: str


class UploadResult(BaseModel):
    file_name: str
    status: Literal["ok", "error"]
    message: str = ""
    document_id: str | None = None
    page_count: int = 0
    chunk_count: int = 0


class UploadResponse(BaseModel):
    documents: list[UploadResult]


@app.get("/health")
def health() -> Health:
    return Health(status="ok")


def process_file(file: UploadFile) -> UploadResult:
    """Validate, extract and chunk one file. A bad file only affects its own result."""
    file_name = file.filename or "unnamed.pdf"
    # Read one byte past the limit: enough to know the file is too large.
    limit = config.MAX_FILE_MB * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        return UploadResult(
            file_name=file_name,
            status="error",
            message=f"The file is larger than the {config.MAX_FILE_MB} MB limit.",
        )

    try:
        pdf = extract_pdf(data)
    except PdfError as error:
        return UploadResult(file_name=file_name, status="error", message=str(error))

    document_id = uuid.uuid4().hex
    chunks = build_chunks(
        pdf.pages,
        document_id=document_id,
        file_name=file_name,
        file_hash=hashlib.sha256(data).hexdigest(),
        size=config.CHUNK_SIZE,
        overlap=config.CHUNK_OVERLAP,
    )
    skipped = pdf.page_count - len(pdf.pages)
    return UploadResult(
        file_name=file_name,
        status="ok",
        message=f"{skipped} page(s) had no text and were skipped." if skipped else "",
        document_id=document_id,
        page_count=pdf.page_count,
        chunk_count=len(chunks),
    )


# A plain `def` makes FastAPI run this in a thread, so parsing does not block the server.
@app.post("/documents")
def upload_documents(files: list[UploadFile], session_id: SessionId) -> UploadResponse:
    # Chunks are not stored yet; ChromaDB (keyed by session_id) comes next.
    if len(files) > config.MAX_FILES:
        raise HTTPException(400, f"Upload at most {config.MAX_FILES} files at a time.")
    return UploadResponse(documents=[process_file(file) for file in files])
