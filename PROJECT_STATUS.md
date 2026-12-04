# Project Status

Last updated: 2026-12-04

## Milestones

| # | Milestone | Status |
|---|-----------|--------|
| 1 | Requirements, architecture, database design, repo setup | Complete |
| 2 | FastAPI and React/TypeScript foundation | Complete |
| 3 | PostgreSQL integration, auth, CSV upload | Complete |
| 4 | Data profiling and deterministic analytics | Complete |
| 5 | Natural-language query planning and guarded LLM | Not started |
| 6 | Interactive charts and saved reports | Not started |
| 7 | Anomaly detection and evaluation | Not started |
| 8 | Tests, security hardening, performance | Not started |
| 9 | Docker, CI, deployment | Not started |
| 10 | Documentation, demo, portfolio, interview prep | Not started |

## Done so far

- FastAPI app with `/health`, React frontend calling it
- PostgreSQL 16 in Docker Compose, SQLAlchemy, Alembic migrations (users, datasets)
- Register and login (Argon2 hashes, JWT)
- Authenticated CSV upload with validation, stored under UUID filenames
- Per-user dataset isolation with tests
- Dataset profiling (types, missing values, duplicates, statistics)
- QueryPlan schema (rejects unknown fields) and schema-aware validator
- DuckDB executor with parameterized SQL (injection-tested)
- `POST /api/v1/datasets/{id}/query` runs a validated plan and returns computed rows
- 33 automated tests, Ruff clean

## Known follow-ups

- Move JWT secret and database password into a git-ignored `.env` (Milestone 8)
- Use a separate test database so tests don't depend on dev data
- Remove unused Vite template assets
- Replace the deprecated `httpx` TestClient warning
- Add Excel upload after CSV is fully stable

## Decisions log

- Data storage: files on disk under per-user folders, analysed with pandas and DuckDB
- Auth: email/password with JWT
- Query safety: the model never writes SQL; it fills a strict QueryPlan that is validated and compiled by our code
- Styling: Tailwind CSS (planned)
- Processing: synchronous for MVP
- LLM provider: decided in Milestone 5 behind a provider interface