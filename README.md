# ProofDesk

**No proof, no answer.** A chatbot that answers questions from the PDFs you upload, using your own Gemini, OpenAI or Anthropic API key. Every answer shows the file name, page and an exact quote. If no quote can be verified, it refuses.

> **Privacy warning.** When you ask a question, the question, the retrieved excerpts and each document's title and opening lines are sent to the provider you choose. **Do not upload confidential or personal documents unless that provider's terms allow it for your account.** On Gemini's free tier in particular, Google may use them to improve its products and human reviewers may read them.

## Bring your own key

The app ships with no AI key. Pick a provider in **Settings**, paste your own key, and optionally type a model name. The key is kept only in the page's memory, sent in the `X-API-Key` header, and never stored or logged; reloading forgets it. Changing the provider clears the key and model, so a key is never sent to another company.

| Provider | Default model | Data use, as its own documents state it | Tried with a real key |
|---|---|---|---|
| Google Gemini | `gemini-3.1-flash-lite` | Free tier: may be used to improve products and read by human reviewers ([terms](https://ai.google.dev/gemini-api/terms)). Paid use and some regions differ. | **Yes** |
| OpenAI | `gpt-6-luna` | Not used for training unless you opt in; abuse logs kept up to 30 days ([your data](https://developers.openai.com/api/docs/guides/your-data)). Sent with `store=false`. | **No** |
| Anthropic | `claude-haiku-5-5` | Not used for training unless you opt in ([training](https://privacy.claude.com/en/articles/7996885-how-do-you-use-personal-data-in-model-training)); deleted within 30 days, with exceptions ([retention](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data)). | **No** |

OpenAI and Anthropic are covered by tests that run their official SDKs against a fake network, so their requests and error handling are checked but no real answer has been seen. All three get the same prompt, quote verification and refusal. Defaults can be changed with the `*_MODEL` variables in [backend/.env.example](backend/.env.example); the page still shows the built-in name.

## Note on accounts

Accounts were added beyond the assignment brief, so that each user's documents stay private. No test account is needed: sign up on your own machine at http://localhost:3000/signup.

## Setup from a fresh clone

You need Git, Python 3.13, Node.js 24, an API key for [Gemini](https://aistudio.google.com/apikey), [OpenAI](https://platform.openai.com/api-keys) or [Anthropic](https://platform.claude.com/settings/keys), and internet access for installing and for the first start.

Clone the repository, then use two terminals in its folder.

**Terminal 1, backend** (http://localhost:8000):

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app
```

The first start downloads the embedding model (about 70 MB). Wait for `Application startup complete`.

**Terminal 2, frontend** (http://localhost:3000):

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:3000, choose **Get started** and create an account (see [Accounts](#accounts)). In the app, click **Add key**, choose your provider, paste your key, upload PDFs and ask. Use `localhost`, not `127.0.0.1`: the backend only accepts that origin. Sample PDFs are in [documents/](documents).

No `.env` file is needed. To change a setting, see [backend/.env.example](backend/.env.example) (start with `uvicorn app.main:app --env-file .env`) and [frontend/.env.example](frontend/.env.example). Never put an AI key in either.

## Docker and deployment

No host has been chosen and the app has not been deployed. The backend image has been built and run locally with Docker:

```bash
docker build -t proofdesk-backend backend
docker run -p 8000:8000 -v proofdesk-data:/data proofdesk-backend
```

The image includes the embedding model and runs as a non-root user. It listens on `$PORT` (8000 if unset). The frontend has no Dockerfile.

| Variable | Where | Local default | What to set when deploying |
|---|---|---|---|
| `FRONTEND_ORIGIN` | backend | `http://localhost:3000` | The frontend's public address |
| `DATA_DIR` | backend | `backend/` (`/data` in the image) | A folder on a persistent disk; it must be writable by the container's user |
| `PORT` | Docker image | `8000` | Usually set by the host |
| `NEXT_PUBLIC_API_URL` | frontend, at build time | `http://localhost:8000` | The backend's public address |

Serve both over HTTPS: passwords, sign-in tokens and AI keys are sent in requests. Run one backend instance, since the data is in local files. Anyone who can reach the backend can create an account, and there is no rate limiting.

## Accounts

- **Sign up** at http://localhost:3000/signup: a username of 3 to 32 letters, digits, dots, dashes or underscores (not case-sensitive) and a password of 8 to 128 characters. Later, use **Sign in**.
- **There is no password reset.** A forgotten password means a new account, and the old account's documents cannot be reached.
- Each account sees only its own documents. A sign-in lasts a week.
- **Sign out** (bottom of the sidebar) forgets the AI key and the chat and deletes this browser's PDF copies. Your documents stay on the server.
- Accounts live in `users.db` in the data folder (`backend/` unless `DATA_DIR` is set), which is not committed. To remove every account and document, stop the backend and delete that file and `chroma_data` next to it.
- Documents uploaded before accounts existed belong to no one and no longer appear: upload them again.

## Tests and evaluation

In `backend`, with the virtual environment active:

```bash
pytest                              # no network and no key needed
python evaluate.py                  # 21 questions against real Gemini; asks for your key
python live_test.py ../documents    # ask your own questions in the terminal
```

The last two use Gemini only.

`evaluate.py` waits 12 seconds between questions (`--delay`) and reports quota and server errors separately from wrong answers. Google does not publish this model's free-tier limits; see yours in [AI Studio](https://aistudio.google.com/rate-limit). Its checks look for expected words and source files, so read the failures before trusting the score.

## PDF preview

Click a document in the sidebar, or **View in PDF** on a citation, to open it in your browser's built-in PDF viewer at that page. The quote is not highlighted.

**Copies of the PDFs you upload stay in this browser** (IndexedDB) until you delete the document, sign out, or clear the site's data. The backend does not keep the files. On a shared computer, sign out when you finish. Documents uploaded before this feature, or from another browser, have no copy: delete and upload them again to preview.

## How it works

1. **Upload:** the file is checked, text is extracted page by page with pdfplumber, and each page is split into chunks of about 1,000 characters with 150 overlap.
2. **Index:** fastembed (`BAAI/bge-small-en-v1.5`) embeds each chunk on your machine, and ChromaDB stores it. The server does not keep the PDF files.
3. **Ask:** the 6 closest chunks, plus every document's title and opening lines, go to the chosen provider.
4. **Check:** code looks for each quote in the cited chunk before anything is shown. A verified quote proves the text exists, not that it supports the answer.

## Main decisions

- **Local embeddings.** Uploading needs no key and sends nothing to an AI provider.
- **ChromaDB holds the documents, SQLite holds the accounts.** The only link between them is the user ID on each chunk.
- **Chunks never cross pages,** so every citation has exactly one page number.
- **Quotes are checked, never repaired.** A quote must be one continuous span of the cited chunk, ignoring only spaces and line breaks. File and page come from stored data, not the model. Fuzzy matching would accept a changed number.
- **Fixed refusals.** If no source survives, the model's text is not shown.
- **Key in memory only.** It is sent in the `X-API-Key` header and never stored or logged. Reloading the page forgets it.
- **The owner comes from the sign-in token,** never from anything else the browser sends. Passwords are hashed with salted scrypt; tokens are random, expire, and are stored as hashes.
- **No silent fallback.** If a model is overloaded you are told, and you choose another model. The app never switches provider or model by itself.
- **One small adapter per provider,** each using the official SDK behind the same function signature.

## AI tool use

- **Claude Code:** implementation, tests and documentation.
- **Claude chat:** planning and review.
- **ChatGPT:** an initial plan.

## Built from

- The landing page's ink reveal was inspired by the Abyssal ink-reveal design on [motionsites.ai](https://motionsites.ai).
- [shadcn/ui](https://ui.shadcn.com) (MIT): the components in `frontend/components/ui/` and `frontend/hooks/`, added with its CLI. The sidebar follows the structure of its [sidebar block](https://ui.shadcn.com/blocks/sidebar). `use-mobile.ts` was rewritten to pass lint.
- [Base UI](https://base-ui.com), [Lucide](https://lucide.dev) icons, [Motion](https://motion.dev) and the Geist font.
- The official `google-genai`, `openai` and `anthropic` Python SDKs.
