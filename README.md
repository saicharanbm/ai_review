# Splitly

Split shared expenses with friends: create a group, add what you paid and see who owes whom.

Requires Python 3.11+ and Node 22+.

## API

```bash
cd api
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
export SPLITLY_JWT_SECRET=change-me-to-a-long-random-string
export SPLITLY_DATABASE_URL=postgresql+psycopg://splitly:splitly@localhost:5432/splitly
alembic upgrade head
uvicorn app.main:app --reload
```

Run the tests with `pytest -q`. They use an in-memory SQLite database, so no Postgres is needed.

## Web

```bash
cd web
npm install
npm run dev
```

Set `VITE_API_URL` if the API isn't running on `http://localhost:8000`.

## How balances work

All money is stored as integer cents. Each membership keeps a cached `balance_cents`: positive means the group owes that person money, negative means they owe the group. Every expense adds the full amount to the payer and subtracts each participant's share, so balances in a group always sum to zero. `GET /groups/{id}` also returns a suggested list of transfers to settle everyone up.
