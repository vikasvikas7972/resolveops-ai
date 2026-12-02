# Stack and Design Contract (`docs/14-stack-and-design-contract.md`)
- PRODUCT_SLUG: resolveops-ai
- FR_IDS_IN_SCOPE: FR-001, FR-002, FR-003, FR-004, FR-005
- FRONTEND: Next.js 14 (App Router) + React 18 + TypeScript 5 + Tailwind CSS 3.4 (#6B21A8 / #F3E8FF)
- BACKEND: Python 3.11+ + FastAPI + Pydantic v2 + PyJWT + SQLAlchemy 2.0 + Alembic
- DATABASE: PostgreSQL 16 (with local SQLite fallback via ADR-002)
- DEFERRED: FR-007 LangGraph interrupt(), FR-008 Jira writes, and autonomous AD/M365 writes
- OPTIONAL_PROVIDER: Gemini 2.5 Flash via google-genai only when GEMINI_API_KEY is configured; deterministic local fallback is mandatory
- RETRIEVAL: local sentence-transformers/all-MiniLM-L6-v2 embeddings with deterministic TF-IDF/cosine fallback when unavailable or offline
- FORBIDDEN_CHANGES: No paid tiers, no Three.js/Motion+, no autonomous external writes, no secrets in Git
