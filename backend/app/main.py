import hashlib
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import FastAPI, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app import config, embeddings, store
from app.chunking import build_chunks
from app.pdf import PdfError, extract_pdf

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Load the model at startup, so the first upload is not slow and failures show early.
    embeddings.get_model()
    yield


app = FastAPI(title="ProofDesk", lifespan=lifespan)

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


class DocumentList(BaseModel):
    documents: list[store.DocumentInfo]


@app.get("/health")
def health() -> Health:
    return Health(status="ok")


def process_file(file: UploadFile, session_id: str) -> UploadResult:
    """Validate, extract, chunk and store one file. A bad file only affects its own result."""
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
    existing = store.add_document(session_id, chunks, pdf.page_count)
    if existing is not None:
        return UploadResult(
            file_name=file_name,
            status="error",
            message=f"This file is already uploaded as '{existing}'.",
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
    if len(files) > config.MAX_FILES:
        raise HTTPException(400, f"Upload at most {config.MAX_FILES} files at a time.")
    return UploadResponse(documents=[process_file(file, session_id) for file in files])


@app.get("/documents")
def list_documents(session_id: SessionId) -> DocumentList:
    return DocumentList(documents=store.list_documents(session_id))


@app.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: str, session_id: SessionId) -> None:
    # Another session's document gets the same 404, so its existence is not revealed.
    if not store.delete_document(session_id, document_id):
        raise HTTPException(404, "Document not found.")
