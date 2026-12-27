
# Security review

Status of the security checklist from the project plan. "Tested" means an automated test fails if the behaviour breaks.
This is a developer review of a portfolio project, not an independent audit or a penetration test.

## Done and tested

| Area | What is in place | Tests |
|---|---|---|
| Upload validation | `.csv` extension only, 25 MB cap, UTF-8 text, header row and at least one data row | non-CSV, header-only and oversize uploads rejected |
| Path traversal | Stored files get server-generated UUID names in a per-user folder; the original name is kept only as metadata | upload with `../../evil.csv` stores one UUID-named file and nothing outside the folder |
| SQL injection | Column names must exist in the dataset and are quoted; values are bound parameters; the model never writes SQL | hostile column name and hostile filter value |
| Unsafe plans | Strict plan schema (unknown fields rejected) plus a validator that checks columns, types and limits before anything runs | unknown field, unknown column, wrong types, hijacked plan |
| Passwords | Argon2 hashes; plain passwords are never stored or returned | stored value is a hash |
| Tokens | JWT with a 60 minute expiry; same error for unknown email and wrong password | wrong password rejected |
| Dataset isolation | Every dataset route filters by owner and answers 404 for other users' data | get, list, profile, query, ask, history and anomalies each tested with a second user |
| Abuse and cost | 20 questions per minute per user on `/ask`; 10 sign-in attempts per minute per email | both return 429 with `Retry-After` |
| Prompt injection | The question, column names and example values are delimiter-stripped and passed as data; the reply is validated before use | hostile cell value and column name |
| Secrets | Keys and the JWT secret come from environment variables or a git-ignored `.env`; tests blank the AI key | settings tests; `git check-ignore` |
| Data sent to the AI provider | Column names, column types, the question, and (switchable) up to 20 example values for short text columns; never rows | hints default on, off with `SEND_VALUE_HINTS=false` |
| Error logging | Provider failures log only a status code or error type, never keys, questions or data | log contains the status, not the key |
| Test isolation | Tests run against a separate `*_test` database with a name guard and temporary upload storage | name check |

## Done, not independently tested

- Unknown-email and wrong-password sign-ins return the same message (implemented, only the wrong-password path is tested).
- Access logs show request paths and dataset ids but not tokens or request bodies (read from the code, not asserted).

## Open

| Gap | Why it matters | Plan |
|---|---|---|
| No wall-clock timeout on analytic queries | Queries are limited in shape (one table, up to 3 group-bys, 1000 rows, 25 MB input) but not in time | add a DuckDB interrupt timer |
| Upload size is checked after the upload has been received | Stops big files being stored, not being sent | limit request size at the web server or proxy |
| Only the file extension is checked, not the MIME type | Content is validated by parsing, so the risk is low | optional |
| Rate limits are in memory, per process, and sign-in is limited per email only | Resets on restart; several processes each have their own count; spreading guesses over many accounts or addresses is not stopped | shared store (for example Redis) or gateway limit |
| Registering an existing email returns 409 | Reveals which emails have accounts | accept, or return a neutral message |
| No token revocation or refresh | A stolen token works until it expires | shorter expiry plus refresh tokens |
| The default JWT secret is for development | Production must set `JWT_SECRET`; there is no startup check | add a guard for production mode |
| CORS allows only `http://localhost:5173`; no HTTPS | Development settings | configure for deployment |
| No dataset deletion | Users cannot remove their data | add `DELETE /datasets/{id}` that removes the file and its history |
| Uploaded files are stored unencrypted on local disk | Fine for development, not for sensitive data | encryption at rest or object storage with policies |
| Dependencies are not scanned | Known-vulnerable packages could go unnoticed | `npm audit` and a Python audit in CI |
| A valid plan can be misleading | The model once summed a list-price column and called it revenue; validation cannot detect a wrong concept | the plan is shown with every answer; prompt rule added (see evaluation.md) |
| Free-tier AI usage terms | Google may use free-tier content to improve its products | switch off example values or use a paid tier for private data |
| Stored file paths | Paths are stored relative to the storage folder, and any path that resolves outside it is treated as missing and never read or deleted | outside-path read and delete tests |