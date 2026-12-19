# CareerCompass AI — Architecture Overview

## Monorepo Layout

```text
careercompass-ai/
├── backend/                  # FastAPI backend (Python 3.11+)
│   ├── app/
│   │   ├── core/             # Settings, logging, exceptions, security
│   │   ├── models/           # SQLAlchemy ORM models (Phase 2+)
│   │   ├── schemas/          # Pydantic v2 request/response schemas
│   │   ├── services/         # Business logic, ML & LLM services
│   │   ├── routers/          # FastAPI route handlers
│   │   └── main.py           # Application factory & entrypoint
│   └── requirements.txt
├── frontend/                 # React + Vite + TypeScript + Tailwind CSS
│   ├── src/
│   │   ├── components/       # Shared UI components (Navbar, Footer, Layout)
│   │   ├── context/          # Theme context (light/dark mode)
│   │   ├── pages/            # Route-level views
│   │   ├── services/         # Typed API client helpers
│   │   └── main.tsx          # React entrypoint
│   └── package.json
├── data/                     # Curated career, skill & learning datasets
├── docs/                     # Architecture & design documentation
├── tests/                    # Automated backend & integration tests
├── .env.example              # Environment variable template
└── .gitignore
```

## Backend Request Flow

1. **Request arrives** at FastAPI with request ID and structured access logging middleware.
2. **CORS middleware** validates origins configured in `CORS_ORIGINS`.
3. **Router** validates input via Pydantic v2 schemas and delegates to a service.
4. **Service** executes business, database, ML, or LLM logic with strict typing.
5. **Global exception handlers** convert application, HTTP, validation, and unexpected errors into a consistent JSON error envelope:
   ```json
   {
     "error": {
       "code": "ERROR_CODE",
       "message": "Human-readable description",
       "details": null,
       "request_id": "uuid"
     }
   }
   ```

## Fairness & Privacy Principle

Career recommendation ranking strictly evaluates student skills, interests, coursework, projects, academic background, and career preferences. Gender, religion, caste, and location are explicitly excluded from all ranking pipelines.
