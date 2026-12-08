# ChatUap

A small chatbot website for UAP students. **React** frontend + **Django** backend.
It answers from the **Expected Answer (Ground Truth)** column of `RAG_Defence.xlsx`.
If the question is not covered, it replies **"Sorry, data not found…"**.
Works with English, Bangla and Banglish questions.

```
chatuap/
├── backend/    Django API  (answer engine in chat/engine.py)
│   └── data/   RAG_Defence.xlsx  ->  knowledge.json
└── frontend/   React (Vite) chat UI
```

## Run it (two terminals)

**1. Backend**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
DEBUG=1 python manage.py runserver   # http://127.0.0.1:8000  (Windows PowerShell: $env:DEBUG=1; python manage.py runserver)
```

**2. Frontend**
```bash
cd frontend
npm install
npm run dev                        # http://localhost:5173
```
Open http://localhost:5173 and ask, e.g. `BIE301 e pass mark koto`.

## How it answers

Same idea as the notebook (retrieve the closest question, answer from ground truth), simplified so it runs without downloading any model:

1. Every English / Bengali / Banglish question in the sheet is indexed (character n-gram TF-IDF, so spelling variation in Banglish still matches).
2. The user's question is matched to the closest stored question.
3. Guards: a different course code (CSE301 vs CSE302) or department (CSE vs Pharmacy) is never accepted as a match.
4. Similarity below the threshold (default `0.50`) -> **data not found**, plus one official link chosen from the question pattern:
   - questions about teachers / professors / faculty / head of department / "sir" / "madam" (English, Bangla, Banglish) -> https://cse.uap-bd.edu/people/faculty/
   - everything else -> https://www.uap-bd.edu/
   (edit `suggest_links()` in `backend/chat/engine.py` to change the keywords or links)
5. Otherwise the stored ground-truth answer is returned as-is. No LLM is involved, so the answer cannot be invented.

## Look and feel

The UI follows the CSE UAP website: the same five themes (Daylight Blue is the default; switch from the drop-down in the header; the choice is remembered), with the colour values taken from https://cse.uap-bd.edu/themes/. Theme colours live at the top of `frontend/src/App.css`.

**Logo:** by default the logo is loaded from the UAP CSE site, with a "UAP" badge as fallback. For a deployment that does not depend on that site, download the logo and save it as `frontend/public/logo.png` (and the dark version as `frontend/public/logo-dark.png`). The app uses these local files first.

**Copyright:** the footer shows "© 2026 H. M. Tahsin Sheikh" and a note that ChatUap is an independent student project, not an official UAP service. Edit it in `frontend/src/App.jsx` (search for `footer`).

## Settings (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `CHATUAP_MIN_SCORE` | `0.50` | Raise it for stricter "data not found", lower it to accept looser wording |
| `CHATUAP_RETRIEVER` | `tfidf` | Set to `bge` to use `BAAI/bge-m3` (as in the notebook). Needs `pip install sentence-transformers`, ~2 GB download, better with heavily reworded questions |

Example: `CHATUAP_MIN_SCORE=0.45 python manage.py runserver`

## Update the data

Replace `backend/data/RAG_Defence.xlsx` (same columns), then:
```bash
pip install -r requirements-dev.txt    # pandas + openpyxl, only needed for this step
python manage.py build_kb      # rebuilds data/knowledge.json, then restart the server
```

## Deploy on Vercel

Deploy as **two Vercel projects from the same GitHub repo** (backend first).

**1. Push to GitHub** (repo root contains `backend/` and `frontend/`).

**2. Backend project**
- Vercel dashboard -> Add New -> Project -> import the repo.
- **Root Directory:** `backend` (Vercel detects Django from `manage.py`).
- **Environment Variables:**
  - `SECRET_KEY` = a long random string (`python -c "import secrets; print(secrets.token_urlsafe(50))"`)
  - optional `CORS_ALLOWED_ORIGINS` = your frontend URL (default `*`, fine because the API is public and read-only)
  - optional `ALLOWED_HOSTS` = needed only for a custom domain (default allows `*.vercel.app`)
- Deploy, then open `https://<your-backend>.vercel.app/api/health/` and check you get `{"status": "ok", ...}`.

**3. Frontend project**
- Add New -> Project -> import the same repo.
- **Root Directory:** `frontend` (Vite is auto-detected).
- **Environment Variable:** `VITE_API_URL` = the backend URL from step 2, no trailing slash.
- Deploy. If you change `VITE_API_URL` later you must **redeploy** (it is baked in at build time).

CLI alternative: `npm i -g vercel`, then run `vercel --prod` inside `backend/` and again inside `frontend/`.

Notes: the first request after idle takes a couple of seconds (the search index is rebuilt on cold start). Keep `CHATUAP_RETRIEVER` on the default `tfidf` on Vercel; BGE-M3 is far too large for a serverless function.

## API

- `POST /api/chat/`  body `{"message": "..."}` -> `{"found": true, "answer": "...", "matched_question": "...", "score": 0.87}`
- `GET /api/suggestions/` -> example questions
- `GET /api/health/` -> status

## Check accuracy

```bash
cd backend && python evaluate.py
```
Tests exact, typo'd and word-dropped versions of real questions, plus 30 unrelated questions that must return "data not found".
