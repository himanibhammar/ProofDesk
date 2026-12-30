# ProofDesk

**No proof, no answer.** ProofDesk is a chatbot that answers questions from the PDFs you upload. Every answer shows the file name, page number and an exact quote. If no quote can be verified, it refuses.

**Live app:** https://proof-desk-weld.vercel.app
**Backend health check:** https://proofdesk-production-9bff3989.up.railway.app/health

The live app runs on free and trial hosting, so it may stop when the trial credit ends. You can always run it locally.



## What you can do

1. Sign up and sign in.
2. Add your own AI key (Gemini, OpenAI or Anthropic).
3. Upload PDFs.
4. Ask questions and get answers with a quote, file name and page.
5. Open the cited page in the built-in PDF viewer.
6. Delete documents.

## Frameworks and libraries

| Part | Used | What it does here |
|---|---|---|
| Frontend | Next.js, TypeScript, Tailwind CSS | Landing page, sign-up and chat screens |
| UI components | shadcn/ui, Base UI, Lucide, Motion | Sidebar, dialogs, icons, animation |
| Backend | FastAPI (Python), Pydantic | API for accounts, uploads and questions |
| PDF reading | pdfplumber | Extracts text page by page |
| Embeddings | fastembed, `BAAI/bge-small-en-v1.5` | Turns text into vectors, on the server |
| Vector store | ChromaDB (cosine similarity) | Stores and searches the chunks |
| Accounts | SQLite, `hashlib.scrypt` | Users and sign-in tokens |
| AI providers | `google-genai`, `openai`, `anthropic` SDKs | Writes the answer from the retrieved text |

I did not use a RAG framework such as LangChain. The pipeline is a few small Python files, so each step can be read and changed directly.

## How RAG is used

RAG (retrieval-augmented generation) means: first **find** the relevant parts of the documents, then let the AI model **answer using only those parts**. The model is not trained on your files.

```mermaid
flowchart TD
    A[Upload PDF] --> B[Extract text page by page]
    B --> C[Split each page into chunks]
    C --> D[Embed each chunk]
    D --> E[(ChromaDB)]
    Q[Your question] --> F[Embed the question]
    F --> G[Find the 6 closest chunks]
    E --> G
    G --> H[Send question and chunks to your AI provider]
    H --> I{Is each quote really in the cited chunk?}
    I -->|Yes| J[Answer with file, page and quote]
    I -->|No verified quote| K[Refuse]
```

### When you upload

1. The file is checked. Empty, scanned, damaged, password-protected, non-PDF, oversized and duplicate files are rejected.
2. pdfplumber extracts the text of each page.
3. Each page is split into chunks of about 1,000 characters, overlapping by 150, so a sentence on a boundary is not lost. A chunk never crosses a page, so each citation has one page number.
4. Each chunk is turned into a vector (a list of numbers representing its meaning). This runs on the server and needs no AI key.
5. ChromaDB stores the vector, text, file name, page and owner. The server does not keep the PDF file.

### When you ask

1. The question is turned into a vector the same way.
2. ChromaDB returns the 6 closest chunks from **your documents only**.
3. Those chunks, plus each document's title and opening lines, go to the provider you chose. The titles and opening lines help the model tell document versions apart.
4. The model must answer from that text and give quotes.
5. The code checks that each quote appears, as one continuous span, in the cited chunk. Only spacing and line breaks are ignored.
6. File name and page come from the stored data, not from the model. If no quote passes, you get a fixed refusal.

A verified quote proves that the text exists. It does not prove that the text supports the answer, so read the quote.

## Run it locally

You need Git, Python 3.13, Node.js 24 and an API key from [Gemini](https://aistudio.google.com/apikey), [OpenAI](https://platform.openai.com/api-keys) or [Anthropic](https://platform.claude.com/settings/keys). The first start downloads the embedding model (about 70 MB).

Clone the repository and open two terminals in its folder.

**Terminal 1: backend**

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app
```

Wait for `Application startup complete`.

**Terminal 2: frontend**

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:3000 (not `127.0.0.1`), choose **Get started**, create an account, click **Add key**, upload PDFs and ask. Sample PDFs are in [documents/](documents). No `.env` file is needed. Never put an AI key in one.

## Bring your own key

The app has no AI key of its own. The key stays in the page's memory, is sent in the `X-API-Key` header, and is not stored or logged. Reloading the page forgets it. Changing the provider clears it.

| Provider | Default model | Tried with a real key |
|---|---|---|
| Google Gemini | `gemini-3.1-flash-lite` | Yes |
| OpenAI | `gpt-6-luna` | No |
| Anthropic | `claude-haiku-5-5` | No |

You can type a different model name in Settings. Gemini's free-tier limits for your key are shown in [AI Studio](https://aistudio.google.com/rate-limit).

## Accounts

The assignment did not ask for accounts. I added them so that each user's documents stay private.

- Anyone can sign up. No test account is needed.
- Username: 3 to 32 letters, digits, dots, dashes or underscores. Password: 8 to 128 characters.
- Passwords are stored as salted scrypt hashes. Sign-in tokens are random, stored hashed, and last a week.
- There is **no password reset**.

## PDF preview

Click a document, or **View in PDF** on a citation. A copy of each uploaded PDF is kept in your browser (IndexedDB) until you delete the document, sign out or clear site data.

## Main decisions

- **Local embeddings:** uploading needs no key and sends nothing to an AI provider.
- **Quotes checked, never repaired:** fuzzy matching could accept a changed number.
- **Refuse rather than guess:** unverified model text is not shown.
- **Key in memory only:** nothing to leak from a database.
- **Owner taken from the sign-in token:** the browser cannot choose whose documents it sees.
- **No silent fallback:** the app never switches your provider or model by itself.
- **One small adapter per provider:** all three share the prompt, verification and refusal.
- **ChromaDB for documents, SQLite for accounts:** both are local files, so no database server is needed.

## What doesn't work yet

**Reading PDFs**
- Scanned pages are not read (no OCR).
- Two-column layouts and empty or wrapped table cells can mix up columns.
- Rotated text is read backwards.

**Answers**
- On long research papers, search missed 3 of 6 test questions.
- Version comparisons can miss a rule. In testing, a removed rule about managers replying within 2 working days was left out.
- Answers can vary between runs.
- Handling of old and new document versions relies on the prompt only.
- Each question is separate: the chat has no memory, and reloading loses it.

**Accounts and hosting**
- No password reset, password change, account deletion or sign-in attempt limit.
- No rate limit on sign-up or uploads.
- The sign-in token is in localStorage, where a script on the page could read it.
- One backend instance only, because the data is in local files.
- Large PDFs are slow to index: 194 pages took about 4 minutes on my laptop.

**Testing**
- OpenAI and Anthropic are tested only against a fake network.
- The PDF quote is not highlighted in the viewer.
- Automated browser checks ran only in Microsoft Edge. The frontend has no unit tests.

**Evaluation with `gemini-3.1-flash-lite`** (before accounts were added): the first run passed 19 of 20 answered questions, with 1 timeout. On reruns, a leave-conflict question passed and a version-comparison question failed.

## Tests

In `backend`, with the virtual environment active:

```bash
pytest                              # no network or key needed
python evaluate.py                  # 21 questions against real Gemini; asks for your key
python live_test.py ../documents    # ask questions in the terminal
```

## Deployment

The live app uses **Vercel** for the frontend and **Railway** for the backend.

**Railway (backend)**
- Root directory `backend`, so it builds [backend/Dockerfile](backend/Dockerfile).
- A volume mounted at `/data`.
- Variables: `DATA_DIR=/data`, `RAILWAY_RUN_UID=0` (so the app can write to the volume), and `FRONTEND_URL` set to the Vercel address.

**Vercel (frontend)**
- Root directory `frontend`.
- Variable `NEXT_PUBLIC_API_URL` set to the Railway address. It is read at build time.

The repository also has [compose.yaml](compose.yaml) and [compose.backend.yaml](compose.backend.yaml) for running on a single server with Caddy. They were tested locally, not on a real server.

## AI tool use

- **Claude chat:** planning, review, implementation, testing and deployment help.
- **ChatGPT:** an initial plan.

## Built from

- The landing page's ink reveal was inspired by the Abyssal ink-reveal design on [motionsites.ai](https://motionsites.ai).
- [shadcn/ui](https://ui.shadcn.com) (MIT): components in `frontend/components/ui/` and `frontend/hooks/`, and the structure of its [sidebar block](https://ui.shadcn.com/blocks/sidebar).
- [Base UI](https://base-ui.com), [Lucide](https://lucide.dev), [Motion](https://motion.dev) and the Geist font.