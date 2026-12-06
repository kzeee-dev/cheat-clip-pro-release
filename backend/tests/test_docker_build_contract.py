"""Regression checks for the repository-root Docker build context."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class DockerBuildContractTests(unittest.TestCase):
    def test_dockerfile_sources_exist_in_repository_root_context(self):
        dockerfile = (ROOT / "frontend" / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("COPY frontend/package.json frontend/package-lock.json ./", dockerfile)
        self.assertIn("COPY frontend/ ./", dockerfile)
        self.assertIn("COPY requirements.txt ./", dockerfile)
        self.assertIn("COPY backend ./backend", dockerfile)
        self.assertTrue((ROOT / "frontend" / "package.json").is_file())
        self.assertTrue((ROOT / "frontend" / "package-lock.json").is_file())
        self.assertTrue((ROOT / "requirements.txt").is_file())
        self.assertTrue((ROOT / "backend" / "main.py").is_file())

    def test_compose_uses_repository_root_as_build_context(self):
        compose = (ROOT / "frontend" / "docker-compose.yml").read_text(encoding="utf-8")
        self.assertIn("context: ..", compose)
        self.assertIn("dockerfile: frontend/Dockerfile", compose)

    def test_container_healthcheck_targets_real_api_route(self):
        dockerfile = (ROOT / "frontend" / "Dockerfile").read_text(encoding="utf-8")
        analyze_router = (ROOT / "backend" / "routers" / "analyze.py").read_text(encoding="utf-8")
        self.assertIn("http://localhost:8000/api/health", dockerfile)
        self.assertIn('@router.get("/api/health")', analyze_router)


if __name__ == "__main__":
    unittest.main()
