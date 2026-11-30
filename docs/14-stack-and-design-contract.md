# Stack and Design Contract (`docs/14-stack-and-design-contract.md`)
- PRODUCT_SLUG: resolveops-ai
- FR_IDS_IN_SCOPE: FR-001, FR-005
- FRONTEND: Next.js 14 (App Router) + React 18 + TypeScript 5 + Tailwind CSS 3.4 (#6B21A8 / #F3E8FF)
- BACKEND: Python 3.11+ + FastAPI + Pydantic v2 + PyJWT + SQLAlchemy 2.0 + Alembic
- DATABASE: PostgreSQL 16 (with local SQLite fallback via ADR-002)
- DEFERRED: pgvector/embeddings (Slice 2), Gemini 2.5 Flash & LangGraph (Slice 3), Jira Sandbox (Slice 4)
- FORBIDDEN_CHANGES: No paid tiers, no Three.js/Motion+, no autonomous external writes, no secrets in Git
