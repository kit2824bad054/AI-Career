# CareerCompass AI

**CareerCompass AI** is an AI Career Intelligence Platform for students. It recommends best-fit careers with transparent explanations, analyzes skill gaps against target roles, and generates personalized learning roadmaps.

> **Fairness & Ethics Commitment:** Career ranking and recommendation pipelines strictly exclude **gender, religion, caste, and location** as features. Recommendations evaluate only skills, interests, coursework, projects, academic background, and career goals.

---

## Frameworks, Libraries & Tools Used

### Currently Implemented (Phase 1)

| Layer | Technology | Version Spec | Purpose |
| --- | --- | --- | --- |
| **Backend Framework** | [FastAPI](https://fastapi.tiangolo.com/) | `>=0.115.0,<1.0.0` | Async REST API framework with automatic OpenAPI/Swagger documentation |
| **ASGI Server** | [Uvicorn](https://www.uvicorn.org/) (`[standard]`) | `>=0.32.0,<1.0.0` | High-performance ASGI server with hot reload during development |
| **Data Validation** | [Pydantic v2](https://docs.pydantic.dev/) | `>=2.9.0,<3.0.0` | Request/response schemas, runtime type validation, and serialization |
| **Configuration** | [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) | `>=2.6.0,<3.0.0` | Typed environment configuration loaded from `.env` and environment variables |
| **Env Loading** | `python-dotenv` | `>=1.0.1,<2.0.0` | `.env` file support for local configuration |
| **Backend Testing** | [pytest](https://docs.pytest.org/) + [HTTPX](https://www.python-httpx.org/) | `pytest >=8.3.0,<9.0.0`, `httpx >=0.27.2,<1.0.0` | Automated API tests via FastAPI `TestClient` |
| **Frontend Library** | [React](https://react.dev/) | `^18.3.1` | Component-based UI library |
| **Build Tool / Dev Server** | [Vite](https://vite.dev/) | `^6.0.5` | Fast dev server (`localhost:5173`), HMR, and production bundling |
| **Language (Frontend)** | [TypeScript](https://www.typescriptlang.org/) | `^5.7.2` | Strict static typing across components, services, and state |
| **Styling** | [Tailwind CSS](https://tailwindcss.com/) (`@tailwindcss/vite`) | `^4.0.0` | Utility-first styling with class-based light/dark mode (`@custom-variant dark`) |
| **Routing** | [React Router](https://reactrouter.com/) | `^6.28.1` | Client-side navigation and nested layout routes |
| **Icons** | [Lucide React](https://lucide.dev/) | `^0.468.0` | Crisp, accessible SVG UI icons |
| **Language (Backend)** | Python | 3.11+ *(tested locally on 3.13.12)* | Backend runtime with full type annotations |
| **Version Control** | Git & GitHub | — | Monorepo history and collaboration |

### Planned for Upcoming Phases

| Layer | Planned Technology | Purpose |
| --- | --- | --- |
| **Database & ORM** | SQLAlchemy + Alembic | Relational persistence and schema migrations |
| **Database Engines** | SQLite (dev) / PostgreSQL (prod) | Portable database layer switched via `DATABASE_URL` |
| **ML & NLP** | `sentence-transformers` (`all-MiniLM-L6-v2`), `scikit-learn` | Semantic matching, similarity scoring, and skill-gap analysis |
| **Resume Parsing** | `pdfplumber` | Extract structured text and skills from student PDF resumes |
| **LLM Integration** | Anthropic Claude API (provider-agnostic service class) | Natural-language explanations and personalized roadmap generation (`.env` API key only) |
| **Data Visualization** | Recharts | Skill-gap radar/bar charts and career match visualizations |
| **DevOps & CI/CD** | Docker, `docker-compose`, GitHub Actions | Containerized deployment and automated test/lint workflows |

---

## Project Structure

```text
AI-Career/
├── .env.example                     # Safe template of all environment variables (no secrets)
├── .gitignore                       # Excludes venv, node_modules, .env, *.db, dist/, *.tsbuildinfo
├── pytest.ini                       # Pytest config (testpaths=tests, pythonpath=backend)
├── README.md                        # Project overview, stack, structure, and setup guide
│
├── backend/                         # Layered FastAPI backend
│   ├── requirements.txt             # Backend Python dependencies
│   └── app/
│       ├── __init__.py
│       ├── main.py                  # App factory (create_app), lifespan, middleware, CORS, routers
│       ├── core/                    # Cross-cutting infrastructure
│       │   ├── config.py            # pydantic-settings Settings class (SecretStr, CORS parsing)
│       │   ├── logging_config.py    # Structured stdout logging with request_id ContextVar
│       │   └── exceptions.py        # AppException + centralized JSON error handlers
│       ├── models/                  # SQLAlchemy ORM models layer (ready for Phase 2+)
│       │   └── __init__.py
│       ├── schemas/                 # Pydantic v2 request/response contracts
│       │   ├── error.py             # ErrorDetail & ErrorResponse envelope schemas
│       │   └── health.py            # HealthResponse schema
│       ├── services/                # Business logic, ML, and LLM service layer
│       │   └── health_service.py    # HealthService (status, version, env, uptime, UTC timestamp)
│       └── routers/                 # HTTP route controllers (thin layer delegating to services)
│           └── health.py            # GET /health endpoint
│
├── frontend/                        # React + Vite + TypeScript frontend
│   ├── index.html                   # Entry HTML + pre-paint theme script (prevents dark-mode flicker)
│   ├── package.json                 # Frontend scripts & npm dependencies
│   ├── package-lock.json            # Locked npm dependency tree
│   ├── tsconfig.json                # Strict TypeScript compiler configuration
│   ├── vite.config.ts               # Vite + React + Tailwind v4 plugin config (port 5173)
│   └── src/
│       ├── main.tsx                 # React root mount
│       ├── App.tsx                  # ThemeProvider, BrowserRouter, and route definitions
│       ├── index.css                # Tailwind v4 import & class-based dark variant
│       ├── vite-env.d.ts            # Typed Vite environment variables (VITE_API_BASE_URL)
│       ├── context/
│       │   └── ThemeContext.tsx     # Light/dark mode state synced with localStorage & system pref
│       ├── services/
│       │   └── api.ts               # Typed fetch wrapper, ApiError parser, fetchHealth()
│       ├── components/
│       │   ├── Layout.tsx           # Shared page shell (Navbar + main content + Footer)
│       │   ├── Navbar.tsx           # Responsive nav bar with active links & theme toggle
│       │   ├── Footer.tsx           # Footer with links & fairness statement
│       │   └── HealthStatusCard.tsx # Live GET /health status widget with latency & recheck
│       └── pages/
│           ├── HomePage.tsx         # Overview hero, live API connectivity card, platform pillars
│           ├── ExplorePage.tsx      # Sample career catalog preview (clearly labeled sample data)
│           ├── RoadmapPage.tsx      # Sample 10-week learning roadmap preview
│           └── NotFoundPage.tsx     # 404 fallback page
│
├── data/                            # Curated seed datasets (planned: careers, skills, resources)
│   └── README.md
│
├── docs/                            # Technical documentation
│   └── architecture.md              # Request lifecycle, error format, fairness policy
│
└── tests/                           # Automated test suite
    └── test_health.py               # Tests for /health, CORS, error envelope, settings parsing
```

---

## Architecture Details (What We Built in Phase 1)

### Backend Request Pipeline
1. **App Factory (`create_app`)** constructs an isolated `FastAPI` instance with injectable `Settings` (simplifies automated testing).
2. **Request Logging Middleware** assigns or propagates an `X-Request-ID` header, attaches it to `request.state` and a `contextvars` logger filter, and logs method, path, status code, and latency in ms.
3. **CORS Middleware** permits frontend origins parsed from `CORS_ORIGINS` (supports both comma-separated strings and JSON arrays).
4. **Layered Routing** keeps routers thin (`routers/health.py` → `services/health_service.py` → `schemas/health.py`).
5. **Centralized Exception Handling** formats `AppException`, HTTP exceptions, Pydantic validation errors (`422`), and unexpected exceptions (`500`) into a consistent JSON envelope:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable description",
    "details": null,
    "request_id": "correlation-id"
  }
}
```

### Frontend Architecture
- **Pre-paint Dark Mode:** An inline script in `frontend/index.html` checks `localStorage` (`careercompass-theme`) and `prefers-color-scheme` before React hydrates to prevent flashing.
- **Typed API Client:** `frontend/src/services/api.ts` centralizes `VITE_API_BASE_URL`, parses the backend's JSON error envelope into `ApiError`, and exposes `fetchHealth(signal)` with `AbortController` support.
- **Live Health Verification:** `HealthStatusCard` calls `GET /health` on mount and reports connection state, latency (ms), service name, version, environment, and uptime, with a manual **Recheck** button.
- **Routes:** `/` (Overview), `/explore` (Sample Career Preview), `/roadmap` (Sample Roadmap Preview), and `*` (404 Not Found).

---

## Current API Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Returns `{ status, service, version, environment, timestamp, uptime_seconds }` |
| `GET` | `/docs` | Interactive Swagger UI API documentation |
| `GET` | `/redoc` | ReDoc API documentation |
| `GET` | `/openapi.json` | OpenAPI 3 specification |

---

## Environment Variables (`.env.example`)

Copy `.env.example` to `.env` before running locally. **Never commit `.env` or hardcode secrets.**

| Variable | Default | Description |
| --- | --- | --- |
| `APP_NAME` | `CareerCompass AI` | Display name of the API |
| `APP_ENV` | `development` | Runtime environment (`development`, `staging`, `production`, `test`) |
| `APP_VERSION` | `0.1.0` | Semantic API version |
| `DEBUG` | `true` | Enables FastAPI debug mode |
| `LOG_LEVEL` | `INFO` | Logging verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`) |
| `BACKEND_HOST` | `0.0.0.0` | Bind host for Uvicorn |
| `BACKEND_PORT` | `8000` | Bind port for Uvicorn |
| `API_V1_PREFIX` | `/api/v1` | URL prefix reserved for versioned routes |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed frontend origins (CSV or JSON list) |
| `DATABASE_URL` | `sqlite:///./careercompass.db` | SQLAlchemy connection string (PostgreSQL-ready) |
| `LLM_PROVIDER` | `anthropic` | Provider selector (`anthropic` or `mock`) |
| `ANTHROPIC_API_KEY` | *(empty)* | Claude API key stored as `SecretStr`, read from `.env` only |
| `ANTHROPIC_MODEL` | `claude-3-5-sonnet-20241022` | Default Claude model identifier |
| `LLM_TIMEOUT_SECONDS` | `30` | Request timeout for LLM calls |
| `EMBEDDING_MODEL_NAME` | `all-MiniLM-L6-v2` | Planned `sentence-transformers` model |
| `VITE_API_BASE_URL` | `http://localhost:8000` | Backend base URL exposed to the Vite frontend |

---

## Local Setup & Running

### 1. Create `.env`

```powershell
# Windows (PowerShell)
Copy-Item .env.example .env
```

```bash
# macOS / Linux
cp .env.example .env
```

### 2. Start the Backend (`http://localhost:8000`)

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

### 3. Start the Frontend (`http://localhost:5173`)

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` — the **Backend API Connectivity** card automatically calls `GET /health` and confirms connectivity.

---

## Verification & Tests

Run backend unit/integration tests from the repo root:

```bash
pytest
```

Current test coverage (`tests/test_health.py`, 5 tests):
- `GET /health` response schema and `X-Request-ID` header propagation
- CORS header verification for configured frontend origins
- Unified `404` JSON error envelope
- Centralized `AppException` and unhandled `500` exception handlers
- `CORS_ORIGINS` parsing for both CSV and JSON array formats

Type-check and build the frontend:

```bash
cd frontend
npm run typecheck
npm run build
```

---

## Phase Progress

- [x] **Phase 1 — Project setup and architecture:** Monorepo layout, Git setup, layered FastAPI skeleton, React + Vite + TypeScript + Tailwind frontend with routing and light/dark theme, live `/health` integration, pytest suite, and documentation.
- [ ] **Phase 2+ — Upcoming:** Database models & Alembic migrations, career/skill datasets, resume parsing & ML matching, explainable skill-gap analysis, Claude roadmap service, Recharts dashboards, Docker, and GitHub Actions CI.
