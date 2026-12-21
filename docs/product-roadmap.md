# Product roadmap

## MVP foundation (current increment)

- [x] Local project dashboard and project creation.
- [x] Structured AWS architecture planning API.
- [x] Modular Terraform generation API.
- [x] Editable generated-file API and project ZIP download.
- [x] Structural checks and optional Terraform CLI validation.
- [x] Browser architecture review, dependency graph, code editor, and basic artifact revision history.
- [ ] Architecture component editing, generated-code diffs, and full immutable revision restore.
- [ ] Authentication and project membership.
- [ ] Model-backed planning, editable architecture components, true Terraform formatting, Checkov and TFLint integrations.

## Next increments

1. **Complete the authoring loop:** add in-app requirement editor, architecture component/dependency diagram, generated code tabs/editor, validation findings, and download controls.
2. **Improve generation quality:** typed schemas, model provider adapter, LangGraph orchestration, deterministic fixtures, Terraform formatting, and Checkov/TFLint integrations.
3. **Git and cost:** repository OAuth, branches and pull requests; Infracost estimates with explicit pricing timestamps and assumptions. Generated GitHub Actions, Helm, Kubernetes, and Argo CD starter artifacts exist, but connected repository operations and cluster validation are not implemented.
4. **Kubernetes and GitOps:** Kustomize/Helm/Argo CD artifact templates are generated; next implement schema validation, component traceability, and interactive editing.
5. **Controlled execution:** isolated workers, Terraform plan artifacts, approval and RBAC checks, cancellable jobs, logs, and audited apply operations. No apply/destroy capability exists.
6. **Enterprise operations:** PostgreSQL multi-tenancy, SSO, secrets integrations, inventory, drift detection, observability, and troubleshooting.

## Release gates

- Generated code is modular, reviewable, and validated before download.
- Costs include assumptions and are clearly estimates.
- Production mutations always require an explicit human approval of a concrete plan.
- Credentials remain outside LLM prompts and generated artifacts.
- Each integration has scoped permissions and auditable activity.
