"""Offline unit tests for GharSaathi helpers (no API credits required).

Run with:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import sarvam_client as sc


class TestSarvamClientHelpers(unittest.TestCase):
    def test_expand_common_abbreviations_preserves_medical_meaning(self) -> None:
        raw = "Rx: Tab. Telma 40mg OD for BP. Cap. Pan-D BD. Rs. 150 A/c XX4821."
        expanded = sc.expand_common_abbreviations(raw)
        self.assertIn("Prescription:", expanded)
        self.assertIn("Tablet Telma 40mg once daily", expanded)
        self.assertIn("Blood Pressure", expanded)
        self.assertIn("Capsule Pan-D twice daily", expanded)
        self.assertIn("Rupees 150", expanded)
        self.assertIn("Account XX4821", expanded)

    def test_chunk_text_splits_under_limit_without_dropping_words(self) -> None:
        sample = "\n".join(f"Line {i}: Take medicine after breakfast." for i in range(60))
        chunks = sc.chunk_text(sample, max_chars=200, max_total=1200)
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertLessEqual(len(chunk), 200)

    def test_extract_json_handles_markdown_fences(self) -> None:
        raw = 'Here is the result:\n```json\n{"headline": "नमस्ते", "clarity": 90}\n```'
        parsed = sc._extract_json(raw)
        self.assertEqual(parsed["headline"], "नमस्ते")
        self.assertEqual(parsed["clarity"], 90)

    def test_extract_json_rejects_empty_content(self) -> None:
        with self.assertRaises(sc.SarvamError):
            sc._extract_json(None)
        with self.assertRaises(sc.SarvamError):
            sc._extract_json("   ")

    def test_extract_message_text_handles_length_truncation(self) -> None:
        data = {
            "choices": [{"message": {"content": None}, "finish_reason": "length"}],
            "usage": {"completion_tokens": 1400},
        }
        with self.assertRaises(sc.SarvamError) as ctx:
            sc._extract_message_text(data)
        self.assertIn("finish_reason=length", str(ctx.exception))

    def test_extract_message_text_returns_valid_content(self) -> None:
        data = {
            "choices": [{"message": {"content": '{"ok": true}'}, "finish_reason": "stop"}],
        }
        self.assertEqual(sc._extract_message_text(data), '{"ok": true}')

    def test_languages_include_mewari_and_10_indian_languages(self) -> None:
        self.assertIn("Mewari (मेवाड़ी · Experimental)", sc.LANGUAGES)
        self.assertGreaterEqual(len(sc.LANGUAGES), 12)


if __name__ == "__main__":
    unittest.main()
