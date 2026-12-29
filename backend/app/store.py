"""All ChromaDB access. Every read, search and delete is filtered by session ID."""

import threading
from functools import lru_cache

import chromadb
from chromadb.api import ClientAPI
from chromadb.api.models.Collection import Collection
from pydantic import BaseModel

from app import config, embeddings
from app.chunking import Chunk

# Makes "is this file already stored?" and "store it" happen as one step.
_write_lock = threading.Lock()


class DocumentInfo(BaseModel):
    document_id: str
    file_name: str
    page_count: int
    chunk_count: int
    opening: str


class SearchResult(BaseModel):
    chunk_id: str
    document_id: str
    file_name: str
    page: int
    text: str
    distance: float  # cosine distance: 0 is identical, larger is less similar


@lru_cache(maxsize=1)
def _open(path: str) -> tuple[ClientAPI, Collection]:
    """Open the database once per path."""
    client = chromadb.PersistentClient(path=path)
    # embedding_function=None: we always pass our own vectors.
    collection = client.get_or_create_collection(
        "chunks",
        configuration={"hnsw": {"space": "cosine"}},
        embedding_function=None,
    )
    return client, collection


def _collection() -> Collection:
    return _open(config.CHROMA_DIR)[1]


def _both(session_id: str, key: str, value: str) -> dict:
    """A Chroma filter: this session AND key == value."""
    return {"$and": [{"session_id": session_id}, {key: value}]}


def add_document(session_id: str, chunks: list[Chunk], page_count: int) -> str | None:
    """Embed and save one document's chunks.

    If this session already has the same file, save nothing and return its file name.
    """
    collection = _collection()
    with _write_lock:
        duplicate = collection.get(
            where=_both(session_id, "file_hash", chunks[0].file_hash),
            limit=1,
            include=["metadatas"],
        )
        if duplicate["metadatas"]:
            return str(duplicate["metadatas"][0]["file_name"])

        # Embed with the document's title so later pages keep their context.
        # Only the original text is stored and quoted.
        vectors = embeddings.embed_passages(
            [f"{chunk.opening.split(chr(10))[0]}\n{chunk.text}" for chunk in chunks]
        )
        metadatas = [
            {
                "session_id": session_id,
                "document_id": chunk.document_id,
                "file_name": chunk.file_name,
                "file_hash": chunk.file_hash,
                "page": chunk.page,
                "page_count": page_count,
                "opening": chunk.opening,
            }
            for chunk in chunks
        ]
        # Chroma limits how many records one call may add.
        step = _open(config.CHROMA_DIR)[0].get_max_batch_size()
        for start in range(0, len(chunks), step):
            batch = slice(start, start + step)
            collection.add(
                ids=[chunk.chunk_id for chunk in chunks[batch]],
                embeddings=vectors[batch],
                documents=[chunk.text for chunk in chunks[batch]],
                metadatas=metadatas[batch],
            )
    return None


def list_documents(session_id: str) -> list[DocumentInfo]:
    """Rebuild the document list from chunk metadata, sorted by file name."""
    records = _collection().get(where={"session_id": session_id}, include=["metadatas"])
    documents: dict[str, DocumentInfo] = {}
    for metadata in records["metadatas"]:
        document_id = str(metadata["document_id"])
        if document_id not in documents:
            documents[document_id] = DocumentInfo(
                document_id=document_id,
                file_name=str(metadata["file_name"]),
                page_count=int(metadata["page_count"]),
                chunk_count=0,
                opening=str(metadata["opening"]),
            )
        documents[document_id].chunk_count += 1
    return sorted(documents.values(), key=lambda document: document.file_name)


def delete_document(session_id: str, document_id: str) -> bool:
    """Delete a document's chunks. False if this session has no such document."""
    where = _both(session_id, "document_id", document_id)
    collection = _collection()
    if not collection.get(where=where, limit=1, include=[])["ids"]:
        return False
    collection.delete(where=where)
    return True


def search(session_id: str, question: str, k: int) -> list[SearchResult]:
    """The k chunks of this session closest to the question, closest first."""
    found = _collection().query(
        query_embeddings=[embeddings.embed_query(question)],
        n_results=k,
        where={"session_id": session_id},
        include=["documents", "metadatas", "distances"],
    )
    return [
        SearchResult(
            chunk_id=chunk_id,
            document_id=str(metadata["document_id"]),
            file_name=str(metadata["file_name"]),
            page=int(metadata["page"]),
            text=text,
            distance=distance,
        )
        for chunk_id, text, metadata, distance in zip(
            found["ids"][0],
            found["documents"][0],
            found["metadatas"][0],
            found["distances"][0],
        )
    ]
