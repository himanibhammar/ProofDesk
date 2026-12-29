# ProofDesk

No proof, no answer. A chatbot that answers questions from PDFs you upload, using your own AI key.

**Status:** PDF upload, text extraction and chunking work. Chunks are embedded locally and stored in ChromaDB; answering is not built yet.

## Run

Needs Python 3.13 and Node.js 24.

Backend (http://localhost:8000). The first start downloads the embedding model (about 70 MB):

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend (http://localhost:3000), in a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Backend tests: `cd backend` then `pytest`.

## AI tool use

This project is being built with Claude Code as an AI coding assistant.
