# CareerCompass AI — Database Schema Documentation

This document describes the relational schema, constraints, fairness guarantees, migration workflow, and seeding pipeline for **CareerCompass AI**.

The schema uses **SQLAlchemy 2.0** (`Mapped` / `mapped_column`) and **Alembic**, targeting **SQLite** for local development and **PostgreSQL** in production with zero model changes (switched via `DATABASE_URL`).

---

## Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o| STUDENT_PROFILES : "has profile"
    USERS ||--o{ ROADMAPS : "owns"
    USERS ||--o{ RESUME_ANALYSES : "uploads"
    USERS ||--o{ CHAT_MESSAGES : "sends"
    CAREERS ||--o{ CAREER_SKILLS : "requires"
    SKILLS ||--o{ CAREER_SKILLS : "mapped to"
    CAREERS ||--o{ ROADMAPS : "targeted by"
    ROADMAPS ||--o{ ROADMAP_STEPS : "contains"
    SKILLS ||--o{ ROADMAP_STEPS : "builds (optional)"

    USERS {
        int id PK
        string email UK "indexed, unique"
        string full_name
        string hashed_password
        string role "student | admin"
        bool is_active
        datetime created_at
        datetime updated_at
    }

    STUDENT_PROFILES {
        int id PK
        int user_id FK "unique, ON DELETE CASCADE"
        string education_level "nullable"
        string degree_major "nullable"
        int graduation_year "nullable"
        float gpa "nullable, 0.0-10.0"
        text experience_summary "nullable"
        json skills "normalized skill slugs"
        json interests "non-demographic interests"
        json preferred_domains
        text career_goals "nullable"
        int hours_per_week "nullable, 1-80"
        datetime created_at
        datetime updated_at
    }

    SKILLS {
        int id PK
        string slug UK "indexed, unique"
        string name UK "indexed, unique"
        string category "indexed"
        json aliases "unambiguous match aliases"
        datetime created_at
        datetime updated_at
    }

    CAREERS {
        int id PK
        string slug UK "indexed, unique"
        string title UK "indexed, unique"
        string domain "indexed"
        text description
        json related_interests
        string typical_education
        int salary_min ">= 0"
        int salary_max ">= salary_min"
        string salary_currency "ISO-4217 (default USD)"
        string demand_trend "indexed"
        datetime created_at
        datetime updated_at
    }

    CAREER_SKILLS {
        int id PK
        int career_id FK "ON DELETE CASCADE"
        int skill_id FK "ON DELETE CASCADE"
        string importance "Critical | Important | Nice-to-have"
        float weight "3.0 | 2.0 | 1.0 (> 0)"
    }

    ROADMAPS {
        int id PK
        int user_id FK "ON DELETE CASCADE"
        int career_id FK "ON DELETE CASCADE"
        string title
        text summary "nullable"
        int total_weeks "> 0"
        string status "draft | active | completed | archived"
        datetime created_at
        datetime updated_at
    }

    ROADMAP_STEPS {
        int id PK
        int roadmap_id FK "ON DELETE CASCADE"
        int skill_id FK "nullable, ON DELETE SET NULL"
        int step_order ">= 1, unique per roadmap"
        string phase
        string title
        text description
        int week_number ">= 1"
        float estimated_hours "> 0"
        json resources "list of resource objects"
        bool is_completed
        datetime completed_at "nullable"
        datetime created_at
        datetime updated_at
    }

    RESUME_ANALYSES {
        int id PK
        int user_id FK "ON DELETE CASCADE"
        string filename
        text extracted_text
        json extracted_skills
        json suggested_career_slugs
        text summary "nullable"
        json analysis_metadata
        datetime created_at
    }

    CHAT_MESSAGES {
        int id PK
        int user_id FK "ON DELETE CASCADE"
        string session_id "indexed"
        string role "user | assistant | system"
        text content
        string provider "nullable"
        string model_name "nullable"
        datetime created_at
    }
```

---

## Table & Constraint Notes

| Table | Purpose | Key Constraints & Indexes |
| --- | --- | --- |
| `users` | Account credentials & role | Unique index on `email`; `CHECK role IN ('student', 'admin')` |
| `student_profiles` | Academic, skill, and goal signals | Unique FK `user_id`; `CHECK gpa BETWEEN 0 AND 10`; `CHECK hours_per_week BETWEEN 1 AND 80` |
| `skills` | Normalized 195-skill taxonomy | Unique indexes on `slug` and `name`; indexed `category`; unambiguous `aliases` JSON array |
| `careers` | Curated 36-career catalog | Unique indexes on `slug` and `title`; indexed `domain`, `demand_trend`; `salary_min >= 0`, `salary_max >= salary_min` |
| `career_skills` | Weighted career-to-skill graph | `UNIQUE(career_id, skill_id)`; `CHECK importance IN ('Critical', 'Important', 'Nice-to-have')`; `CHECK weight > 0` |
| `roadmaps` | Student-specific learning plan | FKs to `users` and `careers`; `CHECK total_weeks > 0`; `CHECK status IN ('draft', 'active', 'completed', 'archived')` |
| `roadmap_steps` | Ordered weekly milestones | `UNIQUE(roadmap_id, step_order)`; optional FK to `skills` (`SET NULL` on delete); positive order/week/hours |
| `resume_analyses` | Parsed PDF resume snapshots | FK to `users`; stores extracted text, normalized skill slugs, and metadata JSON |
| `chat_messages` | Advisor conversation turns | FK to `users`; indexed `session_id`; `CHECK role IN ('user', 'assistant', 'system')` |

---

## Fairness & Privacy Design

To guarantee demographic bias cannot enter career ranking:

- `student_profiles` and `careers` intentionally omit **gender**, **religion**, **caste**, and **location** columns.
- The seed script (`backend/app/scripts/seed.py`) explicitly rejects any career record containing those keys.
- Ranking inputs are restricted strictly to skills, interests, coursework/education, experience, and career goals.

---

## SQLite vs. PostgreSQL Compatibility

- **Naming convention:** `Base.metadata` defines deterministic `ix`, `uq`, `ck`, `fk`, and `pk` names for reliable migrations on both engines.
- **Foreign keys on SQLite:** `create_db_engine()` attaches a connection listener running `PRAGMA foreign_keys=ON` so `CASCADE` and `SET NULL` behave identically to PostgreSQL.
- **Batch mode:** Alembic enables `render_as_batch=True` automatically when `DATABASE_URL` uses SQLite.
- **Portable types:** Uses SQLAlchemy generic `JSON` and timezone-aware `DateTime(timezone=True)`.

---

## Reference Seed Datasets

- `data/skills.json` — **195 normalized skills** across 14 categories with unambiguous aliases (e.g., `"js"` → `JavaScript`, `"k8s"` → `Kubernetes`, `"sklearn"` → `scikit-learn`).
- `data/careers.json` — **36 curated careers** across Data, AI/ML, Software Engineering, Mobile, Cybersecurity, Cloud/DevOps, Design, Product, and Hardware/Emerging domains. Each skill requirement carries an importance tier mapped to numeric weights:
  - `Critical` → `3.0`
  - `Important` → `2.0`
  - `Nice-to-have` → `1.0`

---

## Running Migrations & Seeding

From the `backend/` directory (with the virtual environment activated):

```powershell
# Apply all Alembic migrations to DATABASE_URL
alembic upgrade head

# Populate/update skills, careers, and career_skills (idempotent)
python -m app.scripts.seed
```

To target a different database URL (such as PostgreSQL or a test SQLite file):

```powershell
alembic -x db_url=postgresql+psycopg://user:pass@localhost:5432/careercompass upgrade head
python -m app.scripts.seed --database-url postgresql+psycopg://user:pass@localhost:5432/careercompass
```
