"""Deterministic starter AWS planner with structured architecture output."""
import re
from uuid import uuid4


def plan_architecture(requirements: str, project_name: str) -> dict:
    text = requirements.lower()
    components = [
        {"id": "network", "name": "VPC & networking", "kind": "network", "description": "Isolated VPC across three availability zones with public and private subnets.", "reason": "Provides network isolation and a resilient foundation.", "risk": "NAT gateways add recurring cost; review egress needs."},
        {"id": "eks", "name": "Amazon EKS", "kind": "compute", "description": "Managed Kubernetes control plane with a scalable managed node group.", "reason": "Runs container workloads with managed control-plane availability.", "risk": "Kubernetes operations and node sizing need ongoing ownership."},
        {"id": "iam", "name": "Workload IAM", "kind": "security", "description": "Dedicated cluster and node roles with scoped permissions.", "reason": "Keeps workload identity separate from human credentials.", "risk": "Review generated policies against workload access requirements."},
    ]
    if any(word in text for word in ("postgres", "database", "rds")):
        components.append({"id": "rds", "name": "RDS PostgreSQL", "kind": "database", "description": "Encrypted PostgreSQL database in private subnets with backups.", "reason": "Provides managed relational persistence without public exposure.", "risk": "Multi-AZ and storage choices materially affect cost."})
    if any(word in text for word in ("kafka", "queue", "messaging")):
        components.append({"id": "messaging", "name": "Managed messaging", "kind": "messaging", "description": "Managed Kafka-compatible messaging service in private networking.", "reason": "Decouples event producers and consumers.", "risk": "Broker sizing and retention drive cost and operational needs."})
    if any(word in text for word in ("prometheus", "grafana", "monitor")):
        components.append({"id": "observability", "name": "Observability", "kind": "observability", "description": "Prometheus metrics and Grafana dashboards for cluster workloads.", "reason": "Makes service health and capacity visible.", "risk": "Define retention and alert ownership before production."})
    if "argocd" in text or "gitops" in text:
        components.append({"id": "gitops", "name": "Argo CD", "kind": "delivery", "description": "GitOps controller synchronising approved manifests from Git.", "reason": "Provides traceable, repeatable application delivery.", "risk": "Protect repository credentials and restrict production sync rights."})
    edges = [{"from": "network", "to": "eks"}, {"from": "iam", "to": "eks"}]
    for item in components[3:]:
        edges.append({"from": "network", "to": item["id"]})
    return {"id": str(uuid4()), "project_name": project_name, "provider": "AWS", "region": _region(text), "availability_zones": 3, "requirements": requirements.strip(), "summary": "A resilient AWS foundation with private workload networking and managed Kubernetes.", "components": components, "dependencies": edges, "security": ["Keep databases and cluster nodes in private subnets.", "Use workload roles and least-privilege IAM.", "Encrypt data at rest and in transit.", "Store secrets in a managed secrets service; never commit credentials."], "risks": ["Confirm availability and recovery objectives before selecting database topology.", "Estimate NAT, control-plane, database, and observability costs before provisioning."], "estimated_monthly_cost": {"amount": None, "currency": "USD", "label": "Not estimated", "note": "Cost estimation needs selected instance sizes and current pricing."}}


def _region(text: str) -> str:
    match = re.search(r"\b(us-east-1|us-west-2|eu-west-1|eu-central-1|ap-south-1|ap-southeast-1)\b", text)
    return match.group(1) if match else "us-east-1"
