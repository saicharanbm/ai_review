# Splitly

Split shared expenses with friends: create a group, add what you paid, and see who owes whom.

## API

```bash
cd api
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
export SPLITLY_JWT_SECRET=change-me-to-a-long-random-string
export SPLITLY_DATABASE_URL=postgresql+psycopg://splitly:splitly@localhost:5432/splitly
alembic upgrade head
uvicorn app.main:app --reload
```

Run the tests with `pytest -q` (they use in-memory SQLite).

## Web

```bash
cd web
npm install
npm run dev
```

Set `VITE_API_URL` if the API isn't on `http://localhost:8000`.

## How balances work

All money is stored as integer cents. Each membership keeps a cached `balance_cents`: positive means the group owes that person money, negative means they owe the group. Every expense adds the full amount to the payer and subtracts each participant's share, so balances in a group always sum to zero. `GET /groups/{id}` also returns a suggested list of transfers to settle everyone up.

## Preview deploys

Every pull request gets a preview of the web app on Netlify at `pr-<number>--<site>.netlify.app`, and the link is posted as a PR comment. The workflow lives in `.github/workflows/preview.yml` and needs:

- `NETLIFY_AUTH_TOKEN` and `NETLIFY_SITE_ID` repository secrets
- a `PREVIEW_API_URL` repository variable pointing at the staging API
