# Guidance for AI coding agents

Before implementation, read [`PRODUCT_VISION.md`](PRODUCT_VISION.md), [`README.md`](README.md), and relevant documents under `docs/`. Treat the product vision as the implementation source of truth and preserve its security invariants.

- Inspect the current code and repository status before making changes.
- Build one complete, testable vertical slice at a time; do not mark roadmap work complete based on mock UI or placeholder APIs.
- Keep architecture planning, code generation, validation, Git integration, and execution behind separate typed service boundaries.
- Do not put credentials or secrets in prompts, generated artifacts, logs, traces, or the project database. Never grant an AI agent unrestricted shell access.
- Never execute production apply or destroy without explicit approval tied to the reviewed plan and immutable code/plan digest.
- Use scoped integrations, tenant-aware authorization, audit events, bounded inputs, and safe relative artifact paths.
- Test important success and failure paths, update docs and roadmap only when acceptance criteria pass, and state limitations honestly.
- Do not overwrite unrelated user changes. Do not claim an integration works until it has been exercised against an implementation or reliable test fixture.
