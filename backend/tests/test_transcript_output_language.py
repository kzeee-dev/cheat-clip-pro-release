"""Regression guards for source-audio vs generated-output language separation.

These tests intentionally use only the Python standard library so they can run
without installing Whisper, Torch, or external AI providers.
"""
import ast
import unittest
from pathlib import Path

from backend.utils.text import build_fallback_hashtags, sanitize_transcript_text

ROOT = Path(__file__).resolve().parents[2]
ANALYZE_PATH = ROOT / "backend" / "routers" / "analyze.py"
SCHEMA_PATH = ROOT / "backend" / "schemas" / "analyze.py"


class TranscriptOutputLanguageContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.analyze_source = ANALYZE_PATH.read_text(encoding="utf-8")
        cls.analyze_ast = ast.parse(cls.analyze_source)
        cls.schema_source = SCHEMA_PATH.read_text(encoding="utf-8")

    def test_every_whisper_call_uses_automatic_source_detection(self):
        calls = [
            node for node in ast.walk(self.analyze_ast)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "to_thread"
            and node.args
            and isinstance(node.args[0], ast.Name)
            and node.args[0].id == "transcribe_local_video_file"
        ]
        self.assertGreaterEqual(len(calls), 3, "Expected upload, Twitch, and YouTube Whisper paths")
        for call in calls:
            self.assertGreaterEqual(len(call.args), 4, "Whisper call must pass explicit language argument")
            self.assertIsInstance(call.args[3], ast.Constant)
            self.assertIsNone(call.args[3].value, "Whisper must auto-detect source audio language")

    def test_custom_prompt_cannot_override_selected_output_language(self):
        self.assertIn("USER-SELECTED OUTPUT LANGUAGE ({output_lang_name})", self.analyze_source)
        self.assertIn("key_quotes verbatim in the ORIGINAL SPOKEN LANGUAGE ({source_lang_name})", self.analyze_source)
        self.assertNotIn("generated titles, summaries, quotes, and captions MUST REMAIN IN THE VIDEO'S SPOKEN LANGUAGE", self.analyze_source)

    def test_analysis_prompt_keeps_source_and_output_languages_separate(self):
        self.assertIn("ORIGINAL SPOKEN LANGUAGE: {source_lang_name}", self.analyze_source)
        self.assertIn("USER-SELECTED OUTPUT LANGUAGE: {output_lang_name}", self.analyze_source)
        self.assertIn("Keep transcript and source dialogue in its original language", self.analyze_source)

    def test_response_schema_exposes_both_language_values(self):
        self.assertIn("source_language: Optional[str]", self.schema_source)
        self.assertIn("output_language: Optional[str]", self.schema_source)

    def test_fallback_builds_topic_hashtags_without_filler_words(self):
        tags = build_fallback_hashtags(
            "Cara membuat nasi goreng rumahan dengan bumbu sederhana. "
            "Resep nasi goreng ini mudah dibuat.",
            "id",
        )
        self.assertIn("#nasigoreng", tags)
        self.assertNotRegex(tags, r"#(?:kayak|nggak|gitu|kemarin|masalah)\b")
        self.assertGreaterEqual(len(tags.split()), 2)

    def test_fallback_builds_natural_english_topic_hashtags(self):
        tags = build_fallback_hashtags(
            "Machine learning helps small businesses automate customer support. "
            "Machine learning tools can improve customer support workflows.",
            "en",
        )
        self.assertIn("#machinelearning", tags)
        self.assertIn("#customersupport", tags)
        self.assertNotRegex(tags, r"#(?:like|actually|basically|gonna|wanna)\\b")

    def test_fallback_leaves_hashtags_empty_when_topic_is_unclear(self):
        tags = build_fallback_hashtags(
            "Kayak nggak keload-keload gitu ini masalah yang sama kayak kemarin nah",
            "id",
        )
        self.assertEqual(tags, "")

    def test_fallback_does_not_fabricate_viral_scores(self):
        self.assertIn("hashtag_text = build_fallback_hashtags(clean_text, lang_code)", self.analyze_source)
        self.assertIn('"virality_score": 0', self.analyze_source)
        self.assertIn("viralitas belum dinilai", self.analyze_source)
        self.assertIn('"key_quotes": [key_quote]', self.analyze_source)
        self.assertIn("never at an arbitrary byte/character", self.analyze_source)

    def test_transcript_sanitizer_removes_c1_controls_and_replacement_chars(self):
        self.assertEqual(
            sanitize_transcript_text("Kayak nggak keload\u009d keload \ufffd 🙂"),
            "Kayak nggak keload keload 🙂",
        )

    def test_hashtag_prompt_rejects_filler_word_tags(self):
        self.assertIn("spoken filler, slang, pronouns", self.analyze_source)
        self.assertIn("natural topic phrases", self.analyze_source)


if __name__ == "__main__":
    unittest.main()
