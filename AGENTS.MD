# AGENTS.md — ResolveOps AI Engineering Contract
- Product: ResolveOps AI (L1 IT Support Co-Pilot)
- Active scope: Day 04 Slice 0 + Slice 1 (`FR-001` JWT Auth + `FR-005` Approved IT SOP Upload & SHA-256 Deduplication) and Day 05 Branch A (`FR-002` SOP-grounded reply drafting, `FR-003` insufficient-evidence fallback, and `FR-004` inline SOP citations).
- Stack Contract: Read `docs/14-stack-and-design-contract.md` before any edit.
- Deferred: `FR-007` LangGraph `interrupt()` and `FR-008` Jira writes. Forbidden: no paid API tiers, no Three.js/Motion+, no autonomous AD/M365/Jira writes, and no `.env` secrets committed.
- Security: Derive `org_id` and `role` strictly from verified server JWT claims; enforce `ROLE_IT_LEAD` on SOP uploads.
