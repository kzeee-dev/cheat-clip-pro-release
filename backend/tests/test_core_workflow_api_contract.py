"""Static API contract regression tests for the main CCP workflow.

Keep this suite dependency-free: CI can validate API contracts without installing
the heavyweight video/AI runtime (PyTorch, OpenCV, Whisper, or Google SDK).
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYZE = (ROOT / "backend" / "routers" / "analyze.py").read_text(encoding="utf-8")
RENDER = (ROOT / "backend" / "routers" / "render.py").read_text(encoding="utf-8")
TRANSLATION = (ROOT / "backend" / "routers" / "translation.py").read_text(encoding="utf-8")
SCHEMA = (ROOT / "backend" / "schemas" / "render.py").read_text(encoding="utf-8")


class CoreWorkflowApiContractTests(unittest.TestCase):
    def test_health_endpoint_is_registered_and_returns_ok(self):
        self.assertIn('@router.get("/api/health")', ANALYZE)
        self.assertIn('"status": "ok"', ANALYZE)
        self.assertIn('"message": "CHEAT CLIP PRO API is active"', ANALYZE)

    def test_analysis_requires_the_selected_provider_api_key(self):
        self.assertIn('@router.post("/api/analyze")', ANALYZE)
        self.assertIn("if api_provider == \"openrouter\":", ANALYZE)
        self.assertIn("OpenRouter API Key is required", ANALYZE)
        self.assertIn("Gemini API Key is required", ANALYZE)
        self.assertIn("yield _sse(", ANALYZE)

    def test_render_batch_rejects_empty_clip_selection_before_queueing(self):
        self.assertIn('@router.post("/api/render-batch")', RENDER)
        guard = RENDER.index("if not request.clips:")
        rejection = RENDER.index('detail="No clips provided for rendering"', guard)
        queue = RENDER.index("background_tasks.add_task(process_batch_rendering", guard)
        self.assertLess(guard, rejection)
        self.assertLess(rejection, queue)

    def test_render_progress_exposes_sse_and_unknown_batch_404(self):
        self.assertIn('@router.get("/api/render-progress/{batch_id}")', RENDER)
        self.assertIn('raise HTTPException(status_code=404, detail="Batch not found")', RENDER)
        self.assertIn('media_type="text/event-stream"', RENDER)

    def test_translation_rejects_empty_transcript_and_preserves_line_limits(self):
        self.assertIn("transcript: List[Dict[str, Any]] = Field(min_length=1, max_length=5000)", TRANSLATION)
        self.assertIn('@router.post("/api/translate-transcript")', TRANSLATION)
        self.assertIn("Transkrip kosong atau format baris tidak valid.", TRANSLATION)

    def test_render_request_schema_requires_source_video_and_clip_list(self):
        self.assertIn("class RenderBatchRequest(BaseModel):", SCHEMA)
        self.assertIn("video_url: str", SCHEMA)
        self.assertIn("video_id: str", SCHEMA)
        self.assertIn("clips: List[Dict[str, Any]]", SCHEMA)
        self.assertIn("settings: RenderSettingsModel", SCHEMA)


if __name__ == "__main__":
    unittest.main()
