import hashlib
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app import config, embeddings, store
from app.answering import ask_model, build_prompt
from app.chunking import build_chunks
from app.llm import Provider, ProviderError
from app.pdf import PdfError, extract_pdf
from app.providers import PROVIDERS
from app.verify import Citation, verify_sources

# Fixed refusals: the model's own unproven text is never shown.
NOT_FOUND = "I couldn't find an answer to that in your documents."
UNVERIFIED = (
    "I couldn't back an answer with an exact quote from your documents, so I'm not showing one."
)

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


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    provider: Literal["gemini", "openai", "anthropic"] = "gemini"
    model: str | None = Field(default=None, pattern=r"^[A-Za-z0-9._/-]{1,100}$")


class AskResponse(BaseModel):
    found: bool
    answer: str
    sources: list[Citation]  # every quote was found in its chunk
    passages: list[store.SearchResult]
    dropped_sources: int = 0  # sources whose quote or chunk ID did not check out


def get_provider(request: AskRequest) -> Provider:
    """The one place a provider is chosen; tests replace it with a fake."""
    return PROVIDERS[request.provider].generate


def require_api_key(
    request: AskRequest,
    # No validation rules here: FastAPI would repeat a rejected value in its error.
    x_api_key: Annotated[str | None, Header()] = None,
) -> str:
    key = (x_api_key or "").strip()
    if not key:
        raise HTTPException(401, f"Enter your {PROVIDERS[request.provider].label} API key.")
    if not (key.isascii() and key.isprintable() and " " not in key and len(key) <= 500):
        raise HTTPException(401, "That does not look like an API key.")
    return key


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


@app.post("/ask")
def ask(
    request: AskRequest,
    session_id: SessionId,
    api_key: Annotated[str, Depends(require_api_key)],
    provider: Annotated[Provider, Depends(get_provider)],
) -> AskResponse:
    question = request.question.strip()
    documents = store.list_documents(session_id)
    if not documents:
        return AskResponse(
            found=False,
            answer="No documents are uploaded yet. Upload a PDF first.",
            sources=[],
            passages=[],
        )

    passages = store.search(session_id, question, config.SEARCH_K)
    prompt = build_prompt(question, documents, passages)
    try:
        model = request.model or PROVIDERS[request.provider].default_model
        answer = ask_model(provider, api_key, model, prompt)
    except ProviderError as error:
        raise HTTPException(error.status_code, str(error)) from None

    if not answer.found:
        return AskResponse(found=False, answer=NOT_FOUND, sources=[], passages=passages)
    citations = verify_sources(answer.sources, passages)
    dropped = len(answer.sources) - len(citations)
    if not citations:
        return AskResponse(
            found=False, answer=UNVERIFIED, sources=[], passages=passages, dropped_sources=dropped
        )
    return AskResponse(
        found=True,
        answer=answer.answer,
        sources=citations,
        passages=passages,
        dropped_sources=dropped,
    )
