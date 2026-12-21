# InfraGen contributor onboarding

## 1. Prerequisites

- Python 3.10 or newer.
- Git.
- Optional: Terraform CLI if you want provider-aware validation in addition to the built-in structural checks.

InfraGen currently has no third-party runtime dependencies. No cloud credentials are needed for local planning, generation, validation, or download.

## 2. Start the application

From the repository root:

```powershell
python -m infragen
```

Visit <http://127.0.0.1:8000>. Stop the server with Ctrl+C. Project data is created at `data/infragen.sqlite3` and is ignored by Git.

## 3. First project workflow

1. Choose **New project**, provide a name, and create it.
2. Submit a requirement to `POST /api/projects/{id}/plan` (the architect form/editor is the next frontend increment). Example: `Production AWS EKS in three AZs, private nodes, PostgreSQL, and GitOps with ArgoCD.`
3. Review the structured component list, dependencies, risks, and security recommendations.
4. Call `POST /api/projects/{id}/generate` to create modular Terraform.
5. Edit files using `PUT /api/projects/{id}/files`, validate using `POST /api/projects/{id}/validate`, then download from `GET /api/projects/{id}/download`.

The generated Terraform is not provisioned by InfraGen. Review the code and Terraform plan in your own controlled environment before any future apply action.

## 4. Code map

- `infragen/api.py`: local HTTP API, request bounds, static serving and ZIP endpoint.
- `infragen/store.py`: SQLite schema and event helper.
- `infragen/services/architect.py`: structured AWS plan.
- `infragen/services/generator.py`: modular Terraform files and structural validation.
- `infragen/static/`: dashboard HTML, CSS and browser behavior.
- `docs/architecture.md`: API and service design.
- `docs/product-roadmap.md`: incremental delivery plan.

## 5. Development conventions

- Keep API handlers thin; put planning, generation and validation logic in services.
- Use structured JSON contracts. Include actionable validation findings with file paths.
- Never include credentials in prompts, architecture documents, generated files, or logs.
- Never expose unrestricted shell execution to an AI agent.
- Do not add provisioning operations without plan review, explicit approval, isolation, and auditable identity.
- Keep generated modules small and independently reviewable.

## 6. Troubleshooting

- **Port already used:** run `python -c "from infragen.api import serve; serve(port=8010)"` and open port 8010.
- **Project data reset:** stop the server, back up the SQLite file, then remove `data/infragen.sqlite3` if you intend to start fresh.
- **Terraform validation skipped:** install Terraform and make sure `terraform` is available on PATH. Structural checks always run first.
