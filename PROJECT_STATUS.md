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

# Project Status

## Milestones

| # | Milestone | Status |
|---|-----------|--------|
| 1 | Requirements, architecture, database design, repo setup | Complete |
| 2 | FastAPI and React/TypeScript foundation | Complete |
| 3 | PostgreSQL integration, auth, CSV upload | Complete |
| 4 | Data profiling and deterministic analytics | Complete |
| 5 | Natural-language query planning and guarded LLM | Complete |
| 6 | Interactive charts and saved reports | Mostly complete (charts, history); saved queries and reports not started |
| 7 | Anomaly detection and evaluation | Mostly complete (IQR, Isolation Forest, 54 + 12 question benchmark); failure analysis in progress |
| 8 | Tests, security hardening, performance | Not started |
| 9 | Docker, CI, deployment | Not started |
| 10 | Documentation, demo, portfolio, interview prep | Not started |

## Done so far

- Auth (Argon2, JWT), CSV upload with validation, per-user isolation, all tested
- Profiling, QueryPlan schema and validator, parameterized DuckDB executor, injection tests
- AI planner behind a provider interface; Gemini provider; the model never writes SQL
- Frontend: register/login, upload, ask box with table, chart and plan view, query history
- Anomaly detection: IQR baseline and Isolation Forest, compared in docs/evaluation.md
- Question benchmark with gold plans, held-out set, repeat runs, results in docs/evaluation.md

## Known follow-ups

- Move JWT secret, database password and API key into a git-ignored `.env`; JWT secret is shorter than recommended
- Separate test database; tests currently use the dev database
- Replace the deprecated `HTTP_422_UNPROCESSABLE_ENTITY` constant and the deprecated TestClient warning
- Switch for sending cell values to the AI provider (hints), off for private data
- Rate limiting on /ask; request timeouts and retries are free-tier driven
- Remove unused Vite template files; fresh untouched question set before any further prompt tuning

## Decisions log

- Data stored as files on disk per user; analysed with pandas and DuckDB
- The model fills a strict QueryPlan; our code validates it and compiles parameterized SQL
- Anomaly methods report "unusual", never "error" or "fraud"
- Evaluation figures are measured on this synthetic file, this model and these days, and are not general accuracy