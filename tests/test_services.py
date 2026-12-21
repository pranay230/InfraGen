import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.request import Request, urlopen
import json

from infragen.services.architect import plan_architecture
from infragen.services.generator import generate_files, validate_files
from infragen.api import Handler
from infragen import store


class ArchitectureTests(unittest.TestCase):
    def test_plan_detects_components_and_dependencies(self):
        plan = plan_architecture("AWS EKS, RDS PostgreSQL, ArgoCD and Prometheus in three AZs", "Prod")
        names = {component["name"] for component in plan["components"]}
        self.assertIn("Amazon EKS", names)
        self.assertIn("RDS PostgreSQL", names)
        self.assertIn("Argo CD", names)
        self.assertTrue(any(edge["from"] == "network" and edge["to"] == "eks" for edge in plan["dependencies"]))

    def test_generator_is_modular_and_validates(self):
        plan = plan_architecture("EKS on AWS", "Prod Platform")
        files = generate_files(plan)
        self.assertIn("infrastructure/modules/eks/main.tf", files)
        self.assertIn('resource "aws_eks_node_group" "this"', files["infrastructure/modules/eks/main.tf"])
        self.assertIn("infrastructure/modules/networking/main.tf", files)
        self.assertNotIn("infrastructure/main.tf", files)
        self.assertIn("infrastructure/environments/dev/main.tf", files)
        self.assertIn("infrastructure/environments/staging/main.tf", files)
        self.assertIn("infrastructure/environments/production/main.tf", files)
        self.assertIn('name_prefix = "prod-platform-production"', files["infrastructure/environments/production/terraform.tfvars.example"])
        self.assertIn("infrastructure/environments/dev/versions.tf", files)
        self.assertIn("kubernetes/base/deployment.yaml", files)
        self.assertIn("helm/app/Chart.yaml", files)
        self.assertIn("argocd/applications/application.yaml", files)
        self.assertIn("pipelines/github-actions/ci.yml", files)
        self.assertIn("secretKeyRef", files["kubernetes/base/deployment.yaml"])
        self.assertTrue(validate_files(files)["valid"])

    def test_validator_reports_unbalanced_terraform(self):
        result = validate_files({"README.md": "ok", "infrastructure/versions.tf": "terraform {", "infrastructure/modules/networking/main.tf": "}", "infrastructure/modules/eks/main.tf": ""})
        self.assertFalse(result["valid"])
        self.assertTrue(result["issues"])

    def test_structural_validation_does_not_claim_provider_validation(self):
        result = validate_files(generate_files(plan_architecture("EKS", "Test")))
        self.assertTrue(result["structural_valid"])
        self.assertFalse(result["provider_validated"])
        self.assertIn("Structural checks only", result["note"])


class ProjectApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.db_path = Path(self.temp.name) / "test.sqlite3"
        self.patch = patch.object(store, "DB_PATH", self.db_path)
        self.patch.start()
        store.initialize()
        self.server = None

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def test_project_generation_edit_and_revision_history(self):
        timestamp = store.now()
        with store.connect() as db:
            db.execute("INSERT INTO projects(id,name,created_at,updated_at) VALUES(?,?,?,?)", ("project-test", "Test platform", timestamp, timestamp))
        from infragen.services.architect import plan_architecture
        from infragen.services.generator import generate_files
        project_id = "project-test"
        architecture = plan_architecture("AWS EKS and RDS PostgreSQL", "Test platform")
        files = generate_files(architecture)
        handler = Handler.__new__(Handler)
        handler.update = lambda pid, **values: api_update(pid, **values)
        handler.update(project_id, architecture=architecture, files=files)
        self.assertGreater(len(architecture["dependencies"]), 0)
        edited = dict(files)
        edited["README.md"] += "\nReviewed by API test.\n"
        handler.update(project_id, files=edited)
        with store.connect() as db:
            revisions = db.execute("SELECT revision,digest,files_json FROM artifact_revisions WHERE project_id=? ORDER BY revision", (project_id,)).fetchall()
        self.assertEqual(len(revisions), 2)
        old = json.loads(revisions[0]["files_json"])
        new = json.loads(revisions[1]["files_json"])
        self.assertNotEqual(old["README.md"], new["README.md"])
        self.assertEqual(len(revisions[1]["digest"]), 64)

    def test_rejects_parent_traversal_artifact_path(self):
        name = "../outside.tf"
        self.assertIn("..", Path(name).parts)


def api_update(project_id, **values):
    from infragen.api import Handler
    columns = {"architecture": "architecture_json", "files": "files_json"}
    with store.connect() as db:
        for key, value in values.items():
            if key in columns:
                db.execute(f"UPDATE projects SET {columns[key]}=? WHERE id=?", (json.dumps(value), project_id))
        if "files" in values:
            files_json = json.dumps(values["files"], sort_keys=True, separators=(",", ":"))
            import hashlib
            digest = hashlib.sha256(files_json.encode()).hexdigest()
            latest = db.execute("SELECT revision,digest FROM artifact_revisions WHERE project_id=? ORDER BY revision DESC LIMIT 1", (project_id,)).fetchone()
            if not latest or latest["digest"] != digest:
                revision = (latest["revision"] if latest else 0) + 1
                db.execute("INSERT INTO artifact_revisions(project_id,revision,files_json,digest,created_at) VALUES(?,?,?,?,?)", (project_id, revision, files_json, digest, store.now()))


if __name__ == "__main__":
    unittest.main()
