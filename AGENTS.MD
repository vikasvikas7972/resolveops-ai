# AGENTS.md — ResolveOps AI Engineering Contract
- Product: ResolveOps AI (L1 IT Support Co-Pilot)
- Day 04 Scope: Slice 0 + Slice 1 ONLY (`FR-001` JWT Auth + `FR-005` Approved IT SOP Upload & SHA-256 Deduplication).
- Stack Contract: Read `docs/14-stack-and-design-contract.md` before any edit.
- Forbidden: No paid API tiers, no Three.js/Motion+, no autonomous AD/M365/Jira writes, no `.env` secrets committed.
- Security: Derive `org_id` and `role` strictly from verified server JWT claims; enforce `ROLE_IT_LEAD` on SOP uploads.
