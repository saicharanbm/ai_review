# Splitly

Split shared expenses with friends: create a group, add what you paid, and see who owes whom.

## API

```bash
cd api
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
export SPLITLY_JWT_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
export SPLITLY_DATABASE_URL=postgresql+psycopg://splitly:splitly@localhost:5432/splitly
alembic upgrade head
uvicorn app.main:app --reload
```

Run the tests with `pytest -q` (they use in-memory SQLite).

### Configuration

All settings are read from `SPLITLY_*` environment variables (or an `api/.env` file). The app refuses to start if a value is invalid.

| Variable | Default | Notes |
|---|---|---|
| `SPLITLY_JWT_SECRET` | required | At least 32 characters. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `SPLITLY_DATABASE_URL` | local Postgres | SQLAlchemy URL |
| `SPLITLY_JWT_ALGORITHM` | `HS256` | `HS256`, `HS384` or `HS512` |
| `SPLITLY_ACCESS_TOKEN_MINUTES` | `30` | 1 to 1440 |
| `SPLITLY_BCRYPT_ROUNDS` | `12` | 4 to 16 |
| `SPLITLY_CORS_ORIGINS` | `http://localhost:5173` | Comma-separated list or JSON array. `*` isn't allowed |

## Web

```bash
cd web
npm install
npm run dev
```

Set `VITE_API_URL` if the API isn't on `http://localhost:8000`.

## How balances work

All money is stored as integer cents. Each membership keeps a cached `balance_cents`: positive means the group owes that person money, negative means they owe the group. Every expense adds the full amount to the payer and subtracts each participant's share, so balances in a group always sum to zero. `GET /groups/{id}` also returns a suggested list of transfers to settle everyone up.
