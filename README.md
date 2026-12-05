# AI Resume Analyzer

A local-first résumé review dashboard for applicants. Upload a text-based PDF or DOCX, optionally paste a job description, and download a PDF report with an explainable score and prioritized suggestions.

## Features

- Responsive React and Tailwind dashboard with saved light and dark appearance preferences.
- PDF text extraction with pypdf and DOCX paragraph and table extraction with python-docx.
- Weighted ATS compatibility checks, skill normalization, and job description matching.
- Core and preferred skill gaps, evidence-based improvement suggestions, and downloadable PDF reports.
- FastAPI serving one same-origin web application and API in production.
- Docker packaging, health checks, and GitHub Actions for unit, API, browser, and container checks.

No API key is required. The analysis runs on the server using deterministic NLP and a curated skill catalog. Treat the scores as guidance for editing and preparation.

## Run with Docker

Prerequisites: Docker with the Compose plugin.

```sh
docker compose up --build
```

Open [the dashboard](http://localhost:8000) or [the API documentation](http://localhost:8000/api/docs). Compose binds the port to localhost.

## Run from source

Use Python 3.12 and Node.js 22. From the repository root:

```sh
python -m venv .venv
```

Activate the environment using `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in Bash, then run:

```sh
python -m pip install -r backend/requirements-dev.txt
python -m uvicorn app.main:app --app-dir backend --reload
```

In another terminal:

```sh
cd frontend
npm ci
npm run dev
```

Open the Vite URL shown in the terminal. Vite proxies `/api` to the backend on port 8000. For a production-style local run, execute `npm run build` in `frontend`, then restart FastAPI and open port 8000 directly.

## Tests

```sh
cd backend
python -m pytest -q
cd ../frontend
npm test
npm run build
npx playwright install chromium
npm run test:e2e
```

Playwright starts FastAPI on port 8010. Keep the Python environment active. Set `PYTHON_EXECUTABLE` to use a specific interpreter or `BROWSER_EXECUTABLE` to use an installed Chromium-based browser. On Linux CI, use `npx playwright install --with-deps chromium` to install browser system dependencies.

## API

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/health` | Health status |
| POST | `/api/analyze` | JSON score breakdown, matched skills, gaps, and suggestions |
| POST | `/api/report` | Downloadable analysis PDF |
| GET | `/api/docs` | OpenAPI documentation |

Both POST endpoints accept multipart fields `resume` and optional `job_description`.

```sh
curl --fail-with-body http://localhost:8000/api/analyze \
  -F "resume=@resume.pdf" \
  --form-string "job_description=Required: Python and SQL. Preferred: Docker."
```

```sh
curl --fail-with-body http://localhost:8000/api/report \
  -F "resume=@resume.pdf" \
  --form-string "job_description=Required: Python and SQL." \
  -o resume-analysis.pdf
```

## How scoring works

| ATS check | Maximum | Signals |
| --- | ---: | --- |
| Standard sections | 25 | Education, skills, summary, and experience or projects |
| Contact information | 15 | Email, eligible phone pattern, and a professional link near the top |
| Skills evidence | 20 | Count of distinct recognized skills |
| Achievement detail | 20 | Action-led lines and measurable achievements |
| Text and layout | 20 | Extracted text density, length, line shape, and DOCX table detection |

The job match uses **80% weighted skill coverage** and **20% language overlap**. The engine recognizes aliases such as NLP and natural language processing, gives core skills twice the weight of preferred skills, and measures language overlap using cosine similarity on log-scaled token counts. When the job description contains no catalogued skills, the match uses language overlap alone. The gap list shows catalogued job skills missing from the résumé text.

Short or unusual headings, skill aliases, layout, and language can affect estimates. The catalog and tokenization are optimized for English. Scans require OCR before upload. PDF reading order is assessed through extracted text, and the app does not infer a candidate’s competence from possession of a keyword.

## Data handling and upload limits

- PDF and DOCX uploads are limited to 5 MB. PDFs may contain up to 20 pages.
- Job descriptions may contain up to 12,000 characters. Extracted résumé text may contain up to 60,000 characters.
- The server processes uploaded documents for each request. There is no database, user account, persistent upload store, or external model API. The multipart parser can use temporary disk space during a request.
- The browser retains the active file and results for the open page. The appearance preference is the only setting persisted by the frontend.
- Reports contain scoring signals and recommendations, without including the full extracted résumé.

See [Deployment](docs/deployment.md) for hosting and operational checks.

