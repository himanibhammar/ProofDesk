"""Turn text into vectors on this machine with fastembed."""

from functools import lru_cache

from fastembed import TextEmbedding

from app import config


@lru_cache(maxsize=1)
def get_model() -> TextEmbedding:
    """Load the model once. It is downloaded on first use."""
    return TextEmbedding(model_name=config.EMBEDDING_MODEL, cache_dir=config.MODEL_CACHE_DIR)


def embed_passages(texts: list[str]) -> list[list[float]]:
    """Vectors for document chunks."""
    vectors = get_model().passage_embed(texts, batch_size=config.EMBED_BATCH_SIZE)
    return [vector.tolist() for vector in vectors]


def embed_query(question: str) -> list[float]:
    """Vector for a question. Some models treat questions differently from passages."""
    return next(iter(get_model().query_embed(question))).tolist()
