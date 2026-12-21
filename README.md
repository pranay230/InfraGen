# InfraGen

InfraGen is an MVP for turning infrastructure requirements into reviewable AWS architecture plans and modular Terraform projects.

Read [PRODUCT_VISION.md](PRODUCT_VISION.md) for the end-to-end product requirements and implementation roadmap. Repository-specific AI coding instructions are in [AGENTS.md](AGENTS.md).

## Run locally

Requires Python 3.10+ and uses only the Python standard library.

```powershell
python -m infragen
```

Then open http://127.0.0.1:8000. Projects are stored in `data/infragen.sqlite3`.

## MVP workflow

1. Create a project and describe the infrastructure you need.
2. Generate an AWS architecture proposal and inspect its components and dependencies.
3. Generate modular Terraform, edit any file in the code viewer, and run the built-in structural validation.
4. Download the project as a ZIP archive.

The planner and generator are deterministic starter services. The service boundaries and JSON contracts are intentionally ready for a model-backed LangGraph workflow; no credentials or unrestricted command execution are involved. Validation checks Terraform structure and required files. If Terraform is installed, the API initializes without a backend and runs `terraform validate`; provider validation is reported separately. Structural checks alone are not Terraform validation.

## Repository layout

- `infragen/api.py` — HTTP routes and request validation
- `infragen/services/` — architecture planning and Terraform generation
- `infragen/store.py` — SQLite persistence
- `infragen/static/` — browser dashboard
- `docs/architecture.md` — system boundaries, contracts, and schema
- `tests/` — standard-library API and service tests

## API

- `GET /api/projects`
- `POST /api/projects`
- `GET /api/projects/{id}`
- `POST /api/projects/{id}/plan`
- `POST /api/projects/{id}/generate`
- `PUT /api/projects/{id}/files`
- `POST /api/projects/{id}/validate`
- `GET /api/projects/{id}/download`
