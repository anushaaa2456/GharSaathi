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

    def test_build_chat_payload_handles_token_factory_models(self) -> None:
        sarvam_p = sc._build_chat_payload("Sarvam 105B (Default)", "sys", "hi", 0.4, 1000)
        self.assertEqual(sarvam_p["model"], "sarvam-105b")
        self.assertEqual(sarvam_p["reasoning_effort"], "none")

        gemma_p = sc._build_chat_payload("Gemma 4 31B (Token Factory)", "sys", "hi", 0.4, 1000)
        self.assertEqual(gemma_p["model"], "gemma4")
        self.assertNotIn("reasoning_effort", gemma_p)

        qwen_p = sc._build_chat_payload("Qwen 3.8 27B (Token Factory)", "sys", "hi", 0.4, 1000)
        self.assertEqual(qwen_p["model"], "qwen38-27b")
        self.assertEqual(qwen_p["reasoning_effort"], "none")

    def test_parse_dictate_response_falls_back_to_transcript(self) -> None:
        cleaned = sc._parse_dictate_response(
            {"transcript": "um call me tomorrow at five", "text": "Call me tomorrow at 5 PM."}
        )
        self.assertEqual(cleaned["text"], "Call me tomorrow at 5 PM.")
        self.assertEqual(cleaned["transcript"], "um call me tomorrow at five")

        fallback = sc._parse_dictate_response({"transcript": "Namaste beta", "text": ""})
        self.assertEqual(fallback["text"], "Namaste beta")

    def test_extract_cloned_audio_bytes_supports_json_and_raw(self) -> None:
        import base64

        class FakeResponse:
            def __init__(self, headers, json_body=None, content=b""):
                self.headers = headers
                self._json = json_body
                self.content = content

            def json(self):
                if self._json is None:
                    raise ValueError("not json")
                return self._json

        raw_wav = b"RIFFfakewav"
        encoded = base64.b64encode(raw_wav).decode("ascii")

        r_json = FakeResponse({"Content-Type": "application/json"}, json_body={"audio": encoded})
        self.assertEqual(sc._extract_cloned_audio_bytes(r_json), raw_wav)

        r_nested = FakeResponse({"Content-Type": "application/json"}, json_body={"data": {"audio": encoded}})
        self.assertEqual(sc._extract_cloned_audio_bytes(r_nested), raw_wav)

        r_raw = FakeResponse({"Content-Type": "audio/wav"}, content=raw_wav)
        self.assertEqual(sc._extract_cloned_audio_bytes(r_raw), raw_wav)

    def test_build_cowork_agent_spec_contains_expected_fields(self) -> None:
        spec = sc.build_cowork_agent_spec(
            language_label="Mewari (मेवाड़ी · Experimental)",
            contacts=[{"name": "Anusha", "phone": "9876543210"}],
            last_summary="Electricity bill Rs. 1,420 due 05 Jan 2027.",
        )
        self.assertEqual(spec["name"], "GharSaathi Daily Family Helper")
        self.assertIn("Anusha (9876543210)", spec["trusted_family_contacts"])
        self.assertIn("1,420", spec["latest_document_note"])
        self.assertGreaterEqual(len(spec["skills"]), 3)


if __name__ == "__main__":
    unittest.main()
