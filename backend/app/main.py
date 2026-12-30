import hashlib
import re
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app import accounts, config, embeddings, store
from app.answering import ask_model, build_prompt
from app.chunking import build_chunks
from app.llm import Provider, ProviderError
from app.pdf import PdfError, extract_pdf
from app.providers import PROVIDERS
from app.verify import Citation, verify_sources

USERNAME = re.compile(r"[A-Za-z0-9_.-]{3,32}")
PASSWORD_LENGTH = (8, 128)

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
    # Lets the page tell "sign in again" apart from a rejected AI key: both are 401.
    expose_headers=["WWW-Authenticate"],
)


@app.exception_handler(RequestValidationError)
def hide_rejected_values(request: Request, error: RequestValidationError) -> JSONResponse:
    """FastAPI's default 422 repeats what was sent, which could be a password."""
    detail = [{"loc": item["loc"], "msg": item["msg"]} for item in error.errors()]
    return JSONResponse({"detail": detail}, status_code=422)


def bearer_token(authorization: Annotated[str | None, Header()] = None) -> str:
    """The token from "Authorization: Bearer <token>", or an empty string."""
    scheme, _, token = (authorization or "").partition(" ")
    return token.strip() if scheme.lower() == "bearer" else ""


def require_user(token: Annotated[str, Depends(bearer_token)]) -> str:
    """The signed-in user's ID. Ownership comes only from here, never from the client."""
    user_id = accounts.user_for_token(token) if token else None
    if user_id is None:
        raise HTTPException(401, "Please sign in.", headers={"WWW-Authenticate": "Bearer"})
    return user_id


UserId = Annotated[str, Depends(require_user)]


class Credentials(BaseModel):
    username: str
    password: str


class SignedIn(BaseModel):
    token: str
    username: str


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


# Plain `def`: password hashing is slow on purpose, so it runs in a thread.
@app.post("/auth/register", status_code=201)
def register(credentials: Credentials) -> SignedIn:
    shortest, longest = PASSWORD_LENGTH
    if not USERNAME.fullmatch(credentials.username):
        raise HTTPException(
            400, "Use 3 to 32 letters, digits, dots, dashes or underscores for the username."
        )
    if not shortest <= len(credentials.password) <= longest:
        raise HTTPException(400, f"Use a password of {shortest} to {longest} characters.")
    token = accounts.register(credentials.username, credentials.password)
    if token is None:
        raise HTTPException(409, "That username is taken.")
    return SignedIn(token=token, username=credentials.username)


@app.post("/auth/login")
def login(credentials: Credentials) -> SignedIn:
    result = None
    if len(credentials.password) <= PASSWORD_LENGTH[1]:
        result = accounts.login(credentials.username, credentials.password)
    if result is None:
        raise HTTPException(401, "Wrong username or password.")
    token, username = result
    return SignedIn(token=token, username=username)


@app.post("/auth/logout", status_code=204, dependencies=[Depends(require_user)])
def logout(token: Annotated[str, Depends(bearer_token)]) -> None:
    accounts.logout(token)


def process_file(file: UploadFile, user_id: str) -> UploadResult:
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
    existing = store.add_document(user_id, chunks, pdf.page_count)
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
def upload_documents(files: list[UploadFile], user_id: UserId) -> UploadResponse:
    if len(files) > config.MAX_FILES:
        raise HTTPException(400, f"Upload at most {config.MAX_FILES} files at a time.")
    return UploadResponse(documents=[process_file(file, user_id) for file in files])


@app.get("/documents")
def list_documents(user_id: UserId) -> DocumentList:
    return DocumentList(documents=store.list_documents(user_id))


@app.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: str, user_id: UserId) -> None:
    # Another user's document gets the same 404, so its existence is not revealed.
    if not store.delete_document(user_id, document_id):
        raise HTTPException(404, "Document not found.")


@app.post("/ask")
def ask(
    request: AskRequest,
    user_id: UserId,
    api_key: Annotated[str, Depends(require_api_key)],
    provider: Annotated[Provider, Depends(get_provider)],
) -> AskResponse:
    question = request.question.strip()
    documents = store.list_documents(user_id)
    if not documents:
        return AskResponse(
            found=False,
            answer="No documents are uploaded yet. Upload a PDF first.",
            sources=[],
            passages=[],
        )

    passages = store.search(user_id, question, config.SEARCH_K)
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
