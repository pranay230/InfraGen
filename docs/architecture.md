# InfraGen MVP architecture

## Scope

The first increment supports a single local workspace, AWS architecture planning, modular Terraform generation, editing through the API contract, structural validation, and ZIP download. It does not provision infrastructure. Generated code is an editable starting point and must be reviewed before use.

## Application boundaries

```text
Browser dashboard
  └── JSON/HTTP API (infragen/api.py)
        ├── Architect service (structured architecture proposal)
        ├── Generator service (files keyed by relative path)
        ├── Validation service (structural checks, optional Terraform CLI)
        └── Project store (SQLite)
```

Keep planning, generation, validation, and execution as separate services. The execution boundary is intentionally absent from this MVP. Never pass cloud credentials to planning or generation services.

## API contracts

All request and response bodies use JSON except project downloads.

### Project

`POST /api/projects` accepts `{ "name": "Production platform", "description": "..." }`. It returns a project with an opaque UUID, `status`, UTC timestamps, nullable `architecture`, `files`, and `validation` fields.

### Architecture proposal

`POST /api/projects/{id}/plan` accepts `{ "requirements": "..." }`. Its response includes `architecture.components[]` (`id`, `name`, `kind`, `description`, `reason`, `risk`), `dependencies[]` (`from`, `to`), security recommendations, risks, provider and region. Cost is explicitly unestimated until pricing and sizing are available.

### Generation and review

`POST /api/projects/{id}/generate` accepts `{ "environment": "production" }` and returns `files`, a map of safe relative paths to editable text. `PUT /api/projects/{id}/files` accepts `{ "files": { "path": "content" } }` and records a content digest revision when artifacts change. `GET /api/projects/{id}/revisions` lists revisions; `GET /api/projects/{id}/revisions/{number}` returns changed file contents. `POST /api/projects/{id}/validate` reports structural checks and provider validation separately. If Terraform is installed, it initializes with backend disabled, then validates; no apply or destroy is run.

### Download

`GET /api/projects/{id}/download` returns a ZIP containing the current saved files.

## Persistence model

- `projects`: project metadata, latest requirements, architecture JSON, generated files JSON, latest validation result, and lifecycle status.
- `project_events`: append-only record of project creation, planning, generation, file updates, and validation.

SQLite is suitable for this single-user local MVP. A hosted deployment should move to PostgreSQL, add tenant and membership tables, and enforce authorization in every project query.

## Agent orchestration evolution

Replace `plan_architecture` with a LangGraph workflow that uses typed schemas and explicit state transitions. A first graph can sequence Architect → IaC Generator → Security Validator, with Troubleshooting as a conditional repair path. Persist each agent's structured output and validation findings. Keep tools behind allowlisted service interfaces; agents must never receive shell access or execute apply/destroy operations.

## Security and deployment boundaries

- Request bodies have size limits; generated paths are relative and cannot escape the archive/project root.
- No credentials are accepted, persisted, or sent to a model.
- Terraform validation runs only in an isolated temporary directory and never runs `apply`.
- Production apply/destroy, worker isolation, RBAC, tenant isolation, encrypted secret storage, and audit identity are future deployment features and must precede hosted provisioning.
