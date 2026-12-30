FROM python:3.13-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    MODEL_CACHE_DIR=/app/model_cache \
    DATA_DIR=/data

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Only the application code is copied: no .env files and no local data.
COPY app ./app

# Download the embedding model now, so the container does not need to at startup.
# Some files are saved readable by root only; the app runs as another user.
RUN python -c "from app.embeddings import get_model; get_model()" \
    && chmod -R a+rX /app/model_cache

# Run without root. Only the data folder needs to be writable.
RUN useradd --create-home proofdesk && mkdir /data && chown proofdesk /data
USER proofdesk

EXPOSE 8000
# A shell is needed to read $PORT; exec lets uvicorn receive the stop signal.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
