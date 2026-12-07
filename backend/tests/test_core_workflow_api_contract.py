"""HTTP-level regression tests for the main CCP workflow contracts.

These tests deliberately avoid external AI/video providers and real media downloads.
They verify the API boundary and failure behavior that the frontend depends on.
"""
import unittest

from fastapi.testclient import TestClient

from backend.main import app


class CoreWorkflowApiContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_endpoint_reports_api_ready(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload.get("status"), "ok")
        self.assertIn("message", payload)

    def test_analyze_without_provider_key_returns_actionable_sse_error(self):
        response = self.client.post(
            "/api/analyze",
            json={"url": "https://www.youtube.com/watch?v=contract-test"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/event-stream", response.headers.get("content-type", ""))
        self.assertIn("API Key is required", response.text)
        self.assertIn('"status":400', response.text)

    def test_render_batch_rejects_empty_clip_selection(self):
        response = self.client.post(
            "/api/render-batch",
            json={
                "video_url": "upload_contract-test",
                "video_id": "contract-test",
                "clips": [],
                "settings": {},
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("No clips", response.json().get("detail", ""))

    def test_render_progress_returns_404_for_unknown_batch(self):
        response = self.client.get("/api/render-progress/does-not-exist")
        self.assertEqual(response.status_code, 404)

    def test_translation_rejects_empty_transcript_at_request_boundary(self):
        response = self.client.post(
            "/api/translate-transcript",
            json={
                "transcript": [],
                "target_language": "Indonesian",
                "provider": "openrouter",
            },
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
