# ResolveOps AI

Enterprise L1 IT Support Knowledge & Governance Co-Pilot.

## Phase B scope

- Slice 0: repository setup, health endpoint, and Alembic migrations.
- Slice 1: `FR-001` JWT role and `org_id` authentication; `FR-005` approved IT SOP upload, SHA-256 deduplication, and status tracking.
- Deferred: embeddings/pgvector (Slice 2), Gemini/LangGraph (Slice 3), and Jira integration (Slice 4).

## Local development

Requirements: Python 3.11+ and Node.js 18+.

From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r services\api\requirements.txt
Copy-Item .env.example .env
alembic upgrade head
python -m uvicorn services.api.app.main:app --reload --env-file .env
```

In another terminal:

```powershell
npm install
npm --prefix apps\web install
Copy-Item apps\web\.env.example apps\web\.env.local
npm run dev
```

The API listens on `http://localhost:8000`; the web app listens on `http://localhost:3000`.
Demo accounts are seeded on API startup by default for local development:

| Role | Email | Password |
|---|---|---|
| IT lead (Acme) | `lead@acme.demo` | `DemoLead123!` |
| L1 user (Acme) | `l1@acme.demo` | `DemoL1User123!` |
| IT lead (Beta) | `lead@beta.demo` | `DemoBeta123!` |

These are public demo credentials, not production credentials. Set `SEED_DEMO_USERS=false`
and provide a strong `JWT_SECRET_KEY` outside local development. Never commit `.env` files.

## Validation

Run from the repository root:

```powershell
python -m pytest -q
python -m ruff check .
npx tsc --noEmit
npm run build
```

The API upload stores document metadata and a SHA-256 digest; binary storage is not part of this slice.
