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

## Accounts

- **Sign up** at http://localhost:3000/signup: a username of 3 to 32 letters, digits, dots, dashes or underscores (not case-sensitive) and a password of 8 to 128 characters. Later, use **Sign in**.
- **There is no password reset.** A forgotten password means a new account, and the old account's documents cannot be reached.
- Each account sees only its own documents. A sign-in lasts a week.
- **Sign out** (bottom of the sidebar) forgets the AI key and the chat and deletes this browser's PDF copies. Your documents stay on the server.
- Accounts live in `backend/users.db`, which is not committed. To remove every account and document, stop the backend and delete that file and `backend/chroma_data`.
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
4. **Check:** code looks for each quote in the cited chunk before anything is shown.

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

## What doesn't work yet

- **A verified quote proves the text exists, not that it supports the answer.** The model can quote a real sentence and draw the wrong conclusion. If only some sources fail, the whole answer is still shown. A very short quote passes the check.
- **Version handling is an instruction to the model,** not something code checks.
- **Comparisons can be incomplete.** Only 6 chunks are retrieved, so "what changed" on long documents sees only parts of them.
- **Search can miss facts in long documents.** On three public research papers (15 to 75 pages), 3 of 6 test questions did not retrieve the passage with the expected figure in the top 6. There is no keyword search or reranking.
- **Large files are slow.** On the development laptop, a 75-page paper took about 80 seconds to index and a 194-page specification about 4 minutes, with no progress bar. Files over 10 MB are rejected, at most 10 per upload.
- **Rotated (sideways) text** is extracted backwards.
- **No OCR.** Scanned PDFs are rejected. In a partly scanned PDF, image pages are skipped.
- **Layout.** Two columns are mixed line by line, empty table cells shift columns, wrapped cells can interleave, and a table split across chunks loses its header.
- **Strict quoting** can refuse a correct answer if the model changes a capital or a symbol.
- **English only** in practice: the embedding model is English.
- **OpenAI and Anthropic are untested with real keys.** The default model names were taken from their documentation.
- **No chat memory or history.** Each question is sent on its own, and the chat on screen is lost on reload.
- **PDF preview** does not highlight the quote. A document with no copy in this browser cannot be previewed, and copies are left behind if the server's data is deleted, until the site's data is cleared. An expired sign-in deletes the copies too.
- **Browser coverage is narrow.** Automated checks ran only in Edge, with phone screens simulated. Firefox, Safari and real phones are untested.
- **Basic accounts.** No password reset, password change or account deletion, and no limit on sign-in attempts. The sign-in token is kept in localStorage, where any script running on the page could read it. If the backend is unreachable when you sign out, the token stays valid on the server until it expires.
- **Local use only.** No HTTPS, so passwords and keys travel unencrypted beyond your own machine. No rate limiting, and one server process.

## AI tool use

- **Claude Code:** implementation, tests and documentation.
- **Claude chat:** planning and review.
- **ChatGPT:** an initial plan.

## Built from

- The landing page's ink reveal was inspired by the Abyssal ink-reveal design on [motionsites.ai](https://motionsites.ai).
- [shadcn/ui](https://ui.shadcn.com) (MIT): the components in `frontend/components/ui/` and `frontend/hooks/`, added with its CLI. The sidebar follows the structure of its [sidebar block](https://ui.shadcn.com/blocks/sidebar). `use-mobile.ts` was rewritten to pass lint.
- [Base UI](https://base-ui.com), [Lucide](https://lucide.dev) icons, [Motion](https://motion.dev) and the Geist font.
- The official `google-genai`, `openai` and `anthropic` Python SDKs.
