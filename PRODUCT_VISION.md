# InfraGen product vision and implementation guide

This is the product source of truth for human contributors and AI coding tools. Read this file, `AGENTS.md`, `README.md`, and the relevant architecture docs before changing behavior. Implement the roadmap incrementally; keep the application runnable at every milestone. Do not claim a capability is complete until its acceptance criteria and tests pass.

## Product

**InfraGen — Plan. Generate. Provision. Deploy. Automate.**

InfraGen is an AI native DevOps engineering platform that turns natural-language application and infrastructure needs into reviewable architecture, modular infrastructure code, Kubernetes and GitOps configuration, CI/CD pipelines, validated deployment plans, and controlled operations. It serves DevOps, SRE, platform, cloud architecture, Kubernetes, and application teams.

The product must be a working engineering system, not a dashboard mockup or a single Terraform text generator. Users own and can edit generated artifacts. An architecture proposal must map to generated code. Every security or cost claim must show evidence, assumptions, and limitations.

## User journey

1. Create or join a workspace and project.
2. Describe the service, reliability goals, cloud, region, compliance constraints, and budget.
3. Review a structured architecture proposal, diagram, dependencies, security decisions, risks, and estimated costs.
4. Edit and approve the architecture.
5. Generate modular, environment-aware IaC, Kubernetes/GitOps and delivery files, with documentation.
6. Review diffs, edit files, run validators, fix findings, and repeat until accepted.
7. Commit a branch and open a pull request through a connected Git provider.
8. Review a Terraform/OpenTofu plan and approve an execution bound to an environment and artifact digest.
9. Observe logs, results, drift, inventory, and audit history; diagnose failures and approve proposed fixes.

## Product principles

- **Review before mutation:** AI may prepare plans and code. Production changes require human approval of the exact plan, environment, and code digest.
- **Credentials stay out of models:** never place secrets, cloud credentials, tokens, or sensitive state in prompts, model traces, generated docs, or ordinary logs.
- **Bounded tools:** agents call typed, allowlisted services. They never receive unrestricted shell, filesystem, network, or cloud access.
- **Traceable output:** each generated artifact links to requirements, architecture decisions, agent/workflow version, validation findings, and source revision.
- **Modular by default:** complex systems are composed from reusable modules and environment configuration, not one huge file.
- **Honest estimates:** estimated costs are distinct from actual billing and include region, date, sizing, usage assumptions, and omitted items.
- **Incremental delivery:** prioritize complete vertical slices with tests and docs. Do not scaffold inactive modules just to imply support.

## Target architecture

```text
Next.js / React / TypeScript UI
  ├── Project, architect, diagram, editor, validation, operations views
  └── FastAPI typed API and authentication boundary
       ├── PostgreSQL (tenants, projects, versions, policies, approvals, audit)
       ├── Redis (cache, ephemeral coordination only)
       ├── Temporal workflows (long-running jobs and retries)
       ├── LangGraph orchestrator (typed state and specialized agent graph)
       │    ├── Architect · IaC · Kubernetes · Ansible · GitOps · CI/CD
       │    └── Security · Cost · Deployment · Troubleshooting
       ├── Artifact and Git integration services
       ├── Isolated execution workers (scoped, ephemeral, audited)
       └── OpenTelemetry → Prometheus / Grafana
```

Qdrant is optional and must only index approved, non-secret knowledge. Support OpenAI, Anthropic, and Ollama behind a provider interface; model choice and configuration are explicit. Keycloak or equivalent provides enterprise identity. Use plugin adapters for GitHub, GitLab, Bitbucket, cloud providers, scanners, and deployment systems.

The current repository is a local standard-library Python prototype. Keep it usable while building the first production-oriented vertical slice. Adopt Next.js, FastAPI, PostgreSQL, and workflow infrastructure as explicit migrations with setup docs, configuration examples, and tests. Do not silently imply that local prototype controls provide production tenant isolation.

## Domain model

Persist versioned, tenant-scoped entities with immutable IDs and UTC timestamps:

- `Tenant`, `User`, `Membership`, `Role`, `Policy`, `CredentialReference` (secret material lives in an external vault).
- `Project`, `Environment`, `RequirementRevision`, `ArchitectureRevision`, `ArchitectureComponent`, `Dependency`.
- `ArtifactRevision` (safe relative path, content/blob reference, digest, source revision, generated timestamp), `ValidationRun`, `Finding`.
- `WorkflowRun`, `WorkflowStep`, `ExecutionPlan`, `Approval`, `ExecutionLog`, `Deployment`, `InventoryResource`, `DriftFinding`.
- `Integration`, `AuditEvent`, `CostEstimate` (assumptions and pricing timestamp mandatory).

Never persist provider credentials in project JSON or artifact files. Enforce tenant and project authorization in database access and API handlers, not only in UI visibility.

## Agent and workflow contract

Use LangGraph for agent orchestration and Temporal for durable long-running jobs. Keep these responsibilities separate. Every node takes and returns Pydantic typed data, has bounded inputs, declares allowed tools, emits provenance, and has timeouts and retry policy. Validate all model output before persistence or downstream use. Preserve user-approved architecture and code revisions; regeneration creates a reviewable revision/diff rather than silently overwriting approved output.

The orchestrator routes intents to specialized agents and tracks workflow state, progress, cancellation, and failure. Initial graph: requirement normalization → Architect → user review gate → IaC Generator → Security Validator → optional repair loop → final review. Cost and Kubernetes agents are added in their roadmap phases. Deployment agent can prepare a plan but cannot approve its own plan.

## Security and operational invariants

- Enforce RBAC, tenant boundaries, environment permissions, session security, API authentication, encryption in transit and at rest, and append-only audit events.
- Use least privilege, scoped short-lived credentials, external secret stores, and isolated ephemeral execution workers.
- Agents never invoke arbitrary shell commands. Worker operations are allowlisted, parameterized, resource-limited, and recorded.
- `plan` must complete and its artifact digest must be reviewed before `apply`. `destroy` requires a separate explicit approval. Production approval is never inferred from a prior action.
- Bind approval to project, environment, plan digest, code revision, requester, approver, and expiry. Any material plan change invalidates approval.
- Support cancellation, timeouts, idempotency, safe retries, concurrency locks, and state-lock handling.
- Redact secrets from logs, traces, exceptions, and model context. Audit who did what, when, against which revision and environment.
- Show deployment and security status from actual integrations. Do not hardcode production workflow results.

## Phased roadmap and acceptance criteria

### Phase 0 — stable foundation (current prototype)

Keep the existing dashboard, project API, AWS planner, modular Terraform generator, editor, structural validation, ZIP download, docs, and tests working. Add API-level tests and CI before broadening features. Fix known prototype gaps (for example, diagrams and interactive code authoring must remain usable; provider-aware Terraform validation requires initialized modules and must report when unavailable).

### Phase 1 — complete authoring MVP

- Project CRUD, requirement revisions, AWS architecture planning, interactive component/dependency diagram, architecture editing and explicit approval.
- Generate reusable Terraform modules and dev/staging/production composition, variables, outputs, examples, backend guidance, and README.
- Code tree/editor with dirty state, save, diffs, file regeneration, version history, and safe project ZIP download.
- Run Terraform fmt/validate and Checkov in isolated bounded jobs; findings map to files/resources and include severity and remediation. Never apply infrastructure.
- **Accept when:** a new user can describe a three-AZ AWS EKS service, inspect/edit/approve a diagram, generate and edit modular Terraform, validate it, see actionable findings, and download a reproducible project. Automated tests cover APIs, generator structure, validation, persistence, and path safety.

### Phase 2 — security, quality, cost, and Git

- TFLint and Infracost adapters, GitHub and GitLab OAuth/repository selection, branch/diff/commit and PR creation, credential vault references, project RBAC and audit.
- Cost estimate includes region, pricing timestamp, resource breakdown, assumptions, and estimate-versus-billing label. PR generation requires user review.
- **Accept when:** users can validate a revision, understand findings and cost deltas, create a PR from a generated branch, and audit every external action.

### Phase 3 — Kubernetes and GitOps

- Generate Kubernetes deployments/stateful sets/services/ingress/configmaps/secret references/PVC/HPA/PDB/network policies/probes/resources; support Helm and Kustomize.
- Generate Argo CD Applications, Projects, ApplicationSets and app-of-apps; support FluxCD as an adapter. Validate with Kubeconform and selected security/policy tools.
- **Accept when:** approved architecture components trace to manifests, validation findings are reviewable, and GitOps configuration can be exported without cluster credentials.

### Phase 4 — controlled deployment

- Temporal workflows and isolated workers for Terraform/OpenTofu init/fmt/validate/plan/apply/destroy, plus bounded Ansible/Kubernetes/Helm/Argo CD operations.
- Real-time logs, workflow stages, history, retry/cancel, environment ACLs, approval requests, state lock handling and audit trail.
- **Accept when:** a non-production plan can be reviewed and applied after approval; production apply and all destruction require approval tied to immutable plan digest. Tests prove no approval means no mutation.

### Phase 5 — pipelines and application delivery

- GitHub/GitLab/Bitbucket repository analysis (with scoped authorization), language/framework/dependency/build/test/env detection, Dockerfile generation, and GitHub Actions/GitLab CI/Jenkins pipelines.
- Pipeline stages: checkout, install, tests, static/security scans, image build/scan/publish, Helm update, Argo CD sync, deployment verification.
- **Accept when:** generated pipeline is editable, tested against fixtures, secret-safe, and deployed via the approved GitOps or execution path.

### Phase 6 — operations and multi-cloud

- Inventory, state references, drift detection, environment comparison, resource/health/utilization, history, troubleshooting, log/event analysis, cost optimization, and Azure/GCP support.
- **Accept when:** each displayed inventory/drift/health item has a source and freshness timestamp, and suggested repairs require review before execution.

## Engineering workflow for AI coding tools

At every task:

1. Read this guide and relevant local `AGENTS.md` files; inspect actual code and git status.
2. State the vertical slice and acceptance criteria in a short plan. Preserve unrelated changes.
3. Trace the existing API, persistence, UI, and security boundaries before editing.
4. Implement the smallest complete slice, with migration/config/docs and tests where applicable. Do not fabricate integrations or data.
5. Run the documented formatter, lint, unit, API, and build checks available in the repo. Report checks not run and why.
6. Review diffs for secret leakage, tenant/auth bypass, unsafe paths, unbounded work, destructive operations, and inaccurate product claims.
7. Update roadmap status only when acceptance criteria pass. Report files changed, behavior, checks, limitations, and commit state.

Ask for user input only where a product decision, external authorization, credential, or irreversible action is actually required. Never make a production change or external communication without explicit authorization. Keep onboarding commands and local setup current as the stack evolves.

## Definition of done

A feature is done only when its user flow works end to end, API and persistence contracts are documented, errors and loading states are handled, authorization and audit requirements are enforced, tests cover important success/failure/security cases, generated artifacts are reproducible and editable, and the roadmap/docs accurately reflect what is implemented. A mock, static screen, or unconnected API is not a completed feature.
