# ProofDesk

No proof, no answer. A chatbot that answers questions from PDFs you upload, using your own AI key.

**Status:** PDF upload, text extraction and chunking work. Chunks are embedded locally and stored in ChromaDB; `POST /ask` answers with Gemini using your own key and only returns quotes it has found in the cited passage. A one-page web UI covers upload, delete, questions and sources.

Asking a question sends the question, the retrieved excerpts and each document's title and opening lines to Google (the Gemini API). On the free tier, Google may use that data to improve its products.

The API key is typed into the page, kept only in memory and sent in the `X-API-Key` header. Reloading the page forgets it.

To use it, start both servers below, open http://localhost:3000 and enter your Gemini key. Open it as `localhost`, not `127.0.0.1`: the backend only accepts that origin. There is also a terminal check: in `backend`, run `python live_test.py ../documents`.

## How answers are checked

- Each quote must be one continuous span of the cited passage, ignoring only differences in spaces and line breaks. Quotes are never repaired. File name and page come from stored data, not from the model.
- Sources that fail are dropped. If none remain, you get a refusal and the model's answer is not shown.
- **A verified quote proves the text exists, not that it supports the answer.** The model can quote a real sentence and draw the wrong conclusion from it, or state more than its quotes show, especially when one of several sources was dropped.
- Preferring the newer document is an instruction to the model, not something the code checks. It can only quote passages that search retrieved.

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
