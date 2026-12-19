# CareerCompass AI

**CareerCompass AI** is an AI Career Intelligence Platform for students. It recommends best-fit careers with transparent explanations, analyzes skill gaps against target roles, and generates personalized learning roadmaps.

> **Fairness commitment:** Ranking and recommendation pipelines strictly exclude gender, religion, caste, and location. Only merit, skills, interests, coursework, projects, and career goals are used.

## Monorepo Structure

```text
.
├── backend/         # FastAPI backend (Python 3.11+) — core, models, schemas, services, routers
├── frontend/        # React + Vite + TypeScript + Tailwind CSS + React Router
├── data/            # Curated career, skill taxonomy, and learning resource datasets
├── docs/            # Architecture and design documentation
├── tests/           # Automated pytest test suite
├── .env.example     # Environment variable template (never commit .env)
├── pytest.ini       # Pytest configuration
└── README.md
```

## Tech Stack

- **Frontend:** React 18, Vite 6, TypeScript, Tailwind CSS v4, React Router v6, Recharts *(planned)*
- **Backend:** Python 3.11+, FastAPI, Pydantic v2, pydantic-settings, SQLAlchemy & Alembic *(planned)*
- **Database:** SQLite for development, PostgreSQL-ready via `DATABASE_URL`
- **ML & LLM *(planned)*:** `sentence-transformers` (`all-MiniLM-L6-v2`), `scikit-learn`, `pdfplumber`, Claude API behind a provider-agnostic service
- **DevOps *(planned)*:** Docker, `docker-compose`, GitHub Actions

## Local Setup

### 1. Configure environment variables

Copy `.env.example` to `.env` at the repository root:

```powershell
# Windows (PowerShell)
Copy-Item .env.example .env
```

```bash
# macOS / Linux
cp .env.example .env
```

Never commit `.env` or hardcode API keys. `ANTHROPIC_API_KEY` is only read from environment variables.

### 2. Run the backend (`http://localhost:8000`)

```powershell
# Windows (PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
Set-Location backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

```bash
# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- Health check: `http://localhost:8000/health`
- Swagger UI docs: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### 3. Run the frontend (`http://localhost:5173`)

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The **Backend API Connectivity** card on the Overview page automatically calls `GET /health` and reports service status, version, environment, uptime, and latency.

## Running Tests & Checks

From the repository root:

```bash
pytest
```

Frontend typecheck and production build:

```bash
cd frontend
npm run typecheck
npm run build
```

## Phase Status

- **Phase 1 — Project setup and architecture:** Monorepo structure, Git initialization, layered FastAPI skeleton (`/health`, Pydantic settings, CORS, structured logging, global exception handlers), React + Vite + TypeScript + Tailwind frontend with navbar, footer, routing, light/dark theme toggle, and live `/health` integration.
