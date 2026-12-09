# Splitly

Expense-splitting app. `api/` is FastAPI + SQLAlchemy 2 + Alembic (Postgres in production, SQLite in tests). `web/` is React + TypeScript (Vite).

## Commands

- API tests: `cd api && pytest -q`
- Web typecheck and tests: `cd web && npm run typecheck && npm test`

## Code Review Rules

- Prioritize correctness, security, data integrity, concurrency and performance issues over style.
- Consider how the change interacts with code outside the diff (callers, shared helpers, existing conventions).
- For each issue, explain the impact and suggest the correct approach.
- Don't comment on formatting or naming unless it causes a bug.
