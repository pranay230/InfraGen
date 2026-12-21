import unittest

from infragen.services.architect import plan_architecture
from infragen.services.generator import generate_files, validate_files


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
        self.assertTrue(validate_files(files)["valid"])

    def test_validator_reports_unbalanced_terraform(self):
        result = validate_files({"README.md": "ok", "infrastructure/versions.tf": "terraform {", "infrastructure/modules/networking/main.tf": "}", "infrastructure/modules/eks/main.tf": ""})
        self.assertFalse(result["valid"])
        self.assertTrue(result["issues"])


if __name__ == "__main__":
    unittest.main()
