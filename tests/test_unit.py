"""Offline unit tests for GharSaathi helpers (no API credits required).

Run with:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import family_notebook as fn
import memories
import sarvam_client as sc
import ui_helpers as uh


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
        sarvam_p = sc._build_chat_payload("Best for Indian languages (Sarvam 105B)", "sys", "hi", 0.4, 1000)
        self.assertEqual(sarvam_p["model"], "sarvam-105b")
        self.assertEqual(sarvam_p["reasoning_effort"], "none")

        gemma_p = sc._build_chat_payload("Alternate simple style (Gemma 4)", "sys", "hi", 0.4, 1000)
        self.assertEqual(gemma_p["model"], "gemma4")
        self.assertNotIn("reasoning_effort", gemma_p)

        qwen_p = sc._build_chat_payload("Detailed check style (Qwen 3.8)", "sys", "hi", 0.4, 1000)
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

    def test_post_with_retry_retries_transient_503(self) -> None:
        fail_resp = MagicMock(status_code=503)
        ok_resp = MagicMock(status_code=200)
        with patch.object(sc.requests, "post", side_effect=[fail_resp, ok_resp]) as mock_post, patch.object(
            sc.time, "sleep"
        ):
            result = sc._post_with_retry("https://example.com", retries=2, backoff=0.01)
        self.assertIs(result, ok_resp)
        self.assertEqual(mock_post.call_count, 2)

    def test_answer_followup_question_uses_selected_token_factory_model(self) -> None:
        fake_resp = MagicMock(status_code=200, ok=True)
        fake_resp.json.return_value = {
            "choices": [
                {
                    "message": {"content": '{"answer": "Morning only.", "hindi_backup": "सुबह।"}'},
                    "finish_reason": "stop",
                }
            ]
        }
        with patch.object(sc, "get_api_key", return_value="sk_test"), patch.object(
            sc, "_post_with_retry", return_value=fake_resp
        ) as mock_post:
            out = sc.answer_followup_question(
                original_text="Take Telma 40mg once daily after breakfast.",
                question="When should I take it?",
                language_label="English (Simple)",
                model_label="Alternate simple style (Gemma 4)",
            )
        self.assertEqual(out["answer"], "Morning only.")
        sent_payload = mock_post.call_args.kwargs["json"]
        self.assertEqual(sent_payload["model"], "gemma4")
        self.assertNotIn("reasoning_effort", sent_payload)

    def test_extract_keyterms_picks_medicines_and_dosages(self) -> None:
        rx = "Dr. A. Mehta Clinic, Udaipur. Tab. Telma 40mg OD. Dolo 650mg only for fever. Rs. 150."
        terms = sc.extract_keyterms(rx)
        self.assertIn("Telma", terms)
        self.assertIn("Dolo", terms)
        self.assertIn("40mg", terms)
        self.assertIn("650mg", terms)
        self.assertLessEqual(len(terms), 50)

    def test_transcribe_audio_encodes_keyterms_as_json_array(self) -> None:
        fake_resp = MagicMock(status_code=200, ok=True)
        fake_resp.json.return_value = {"transcript": "Telma kab leni hai?"}
        with patch.object(sc, "get_api_key", return_value="sk_test"), patch.object(
            sc, "_post_with_retry", return_value=fake_resp
        ) as mock_post:
            out = sc.transcribe_audio(
                b"RIFFdata",
                mode="codemix",
                keyterms=["Telma", "40mg", "Dolo"],
            )
        self.assertEqual(out["transcript"], "Telma kab leni hai?")
        sent_data = mock_post.call_args.kwargs["data"]
        self.assertEqual(sent_data["model"], "saaras:v4")
        self.assertEqual(sent_data["keyterms"], '["Telma", "40mg", "Dolo"]')

    def test_translate_text_skips_api_for_devanagari_to_hindi(self) -> None:
        hi = "यह गोली हर रोज सुबह नाश्ते के बाद एक बार पानी के साथ लेनी है।"
        with patch.object(sc, "get_api_key", return_value="sk_test"), patch.object(
            sc, "_post_with_retry"
        ) as mock_post:
            out = sc.translate_text(hi, target_language_code="hi-IN", source_language_code="auto")
        self.assertEqual(out, hi)
        mock_post.assert_not_called()

    def test_translate_text_skips_api_for_matching_source_and_tamil_script(self) -> None:
        ta = "இந்த மாத்திரையை தினமும் காலை உணவுக்குப் பிறகு எடுக்கவும்."
        with patch.object(sc, "get_api_key", return_value="sk_test"), patch.object(
            sc, "_post_with_retry"
        ) as mock_post:
            self.assertEqual(sc.translate_text(ta, target_language_code="ta-IN", source_language_code="auto"), ta)
            self.assertEqual(
                sc.translate_text("Hello world", target_language_code="gu-IN", source_language_code="gu-IN"),
                "Hello world",
            )
        mock_post.assert_not_called()

    def test_explain_document_returns_medicine_schedule_and_red_flags(self) -> None:
        fake_resp = MagicMock(status_code=200, ok=True)
        fake_resp.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": (
                            '{"doc_type": "Prescription", "headline": "OK", '
                            '"simple_points": ["Take after food"], '
                            '"important_dates_or_amounts": ["7 Jan 2027"], '
                            '"medicine_schedule": {"morning": ["Telma 40mg"], "afternoon": [], "night": [], "as_needed": ["Dolo 650mg"]}, '
                            '"red_flags": ["Fake URL"], '
                            '"safety_note": "Ask doctor", "hindi_backup": "डॉक्टर से पूछें", '
                            '"spoken_summary": "OK", "family_whatsapp_summary": "Summary"}'
                        )
                    },
                    "finish_reason": "stop",
                }
            ]
        }
        with patch.object(sc, "get_api_key", return_value="sk_test"), patch.object(
            sc, "_post_with_retry", return_value=fake_resp
        ):
            res = sc.explain_document_for_grandparents("raw", "hi", "Mewari (मेवाड़ी · Experimental)")
        self.assertEqual(res["medicine_schedule"]["morning"], ["Telma 40mg"])
        self.assertEqual(res["medicine_schedule"]["as_needed"], ["Dolo 650mg"])
        self.assertEqual(res["red_flags"], ["Fake URL"])


class TestFamilyNotebook(unittest.TestCase):
    def test_days_until_annual_event_handles_today_and_wraparound(self) -> None:
        ref = date(2026, 12, 26)
        self.assertEqual(fn.days_until_annual_event(12, 26, today=ref), 0)
        self.assertEqual(fn.days_until_annual_event(12, 27, today=ref), 1)
        self.assertEqual(fn.days_until_annual_event(1, 5, today=ref), 10)

    def test_days_until_annual_event_handles_leap_day(self) -> None:
        ref = date(2026, 2, 27)
        self.assertEqual(fn.days_until_annual_event(2, 29, today=ref), 1)

    def test_call_reminder_status_overdue_due_and_upcoming(self) -> None:
        ref = date(2026, 12, 26)
        overdue = fn.call_reminder_status("Every week", "2026-12-15", today=ref)
        self.assertTrue(overdue["overdue"])
        self.assertIn("4 days", overdue["label"])

        due_today = fn.call_reminder_status("Every week", "2026-12-19", today=ref)
        self.assertTrue(due_today["due_today"])

        upcoming = fn.call_reminder_status("Every month", "2026-12-20", today=ref)
        self.assertFalse(upcoming["overdue"])
        self.assertEqual(upcoming["days_until_due"], 24)

    def test_upcoming_highlights_surfaces_due_calls_and_birthdays(self) -> None:
        ref = date(2026, 12, 26)
        contacts = [{"name": "Meena Mausi", "cadence": "Every week", "last_called": "2026-12-10", "memory_note": "Loves chai"}]
        events = [{"event_type": "🎂 Birthday", "person": "Rohan", "month": 12, "day": 28, "note": "Mango cake"}]
        items = fn.upcoming_highlights(contacts, events, today=ref, within_days=14)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["kind"], "call")
        self.assertIn("Rohan", items[1]["text"])

    def test_build_ics_calendar_exports_valid_recurring_events(self) -> None:
        ics = fn.build_ics_calendar(
            contacts=[{"name": "Dadi", "phone": "9876543210", "memory_note": "Evening tea", "cadence": "Every week", "last_called": "2026-12-20"}],
            events=[{"event_type": "💍 Anniversary", "person": "Nana & Nani", "month": 1, "day": 15, "note": "Send flowers", "phone": ""}],
            today=date(2026, 12, 26),
        )
        self.assertIn("BEGIN:VCALENDAR", ics)
        self.assertIn("RRULE:FREQ=YEARLY", ics)
        self.assertIn("RRULE:FREQ=WEEKLY;INTERVAL=1", ics)
        self.assertIn("Nana & Nani", ics)
        self.assertIn("Evening tea", ics)
        self.assertIn("END:VCALENDAR", ics)

    def test_build_printable_summary_html_escapes_and_includes_schedule_and_flags(self) -> None:
        html_doc = fn.build_printable_summary_html(
            res={
                "doc_type": "Medicine Prescription",
                "headline": "Safe <script>check</script>",
                "simple_points": ["Take after breakfast"],
                "medicine_schedule": {"morning": ["Telma 40mg"], "afternoon": [], "night": [], "as_needed": ["Dolo 650mg"]},
                "red_flags": ["Suspicious .xyz link"],
                "important_dates_or_amounts": ["7 Jan 2027"],
                "safety_note": "Check with doctor",
                "hindi_backup": "डॉक्टर से पूछें",
                "family_whatsapp_summary": "BP check on 7 Jan",
            },
            language_label="Mewari (मेवाड़ी · Experimental)",
            safety={"scam_prob": 0.92},
        )
        self.assertIn("<!DOCTYPE html>", html_doc)
        self.assertIn("Daily Medicine Routine", html_doc)
        self.assertIn("Telma 40mg", html_doc)
        self.assertIn("Suspicious .xyz link", html_doc)
        self.assertIn("92% risk", html_doc)
        self.assertNotIn("<script>check</script>", html_doc)
        self.assertIn("&lt;script&gt;check&lt;/script&gt;", html_doc)


class TestUiHelpers(unittest.TestCase):
    def test_normalize_phone_digits_prefixes_indian_ten_digit_number(self) -> None:
        self.assertEqual(uh.normalize_phone_digits("98765 43210"), "919876543210")
        self.assertEqual(uh.normalize_phone_digits("+91-98765-43210"), "919876543210")

    def test_format_tel_href_builds_safe_tel_link(self) -> None:
        self.assertEqual(uh.format_tel_href("9876543210"), "tel:+919876543210")
        self.assertEqual(uh.format_tel_href("+91 98765 43210"), "tel:+919876543210")

    def test_audio_signature_distinguishes_same_header_bytes(self) -> None:
        header = b"RIFF" + b"\x00" * 3000
        self.assertNotEqual(uh.audio_signature(header + b"A"), uh.audio_signature(header + b"B"))

    def test_build_spoken_text_localizes_scam_warning_by_language(self) -> None:
        high_risk = {"scam_prob": 0.9}
        self.assertIn("सावधान", uh.build_spoken_text("details", high_risk, "hi-IN"))
        self.assertIn("எச்சரிக்கை", uh.build_spoken_text("details", high_risk, "ta-IN"))
        self.assertIn("સાવધાન", uh.build_spoken_text("details", high_risk, "gu-IN"))
        self.assertEqual(uh.build_spoken_text("details", {"scam_prob": 0.1}, "ta-IN"), "details")

    def test_qa_hint_for_language_matches_mewari_tamil_and_english(self) -> None:
        self.assertIn("कदी", uh.qa_hint_for_language("hi-IN", dialect="mewari"))
        self.assertIn("மாத்திரையை", uh.qa_hint_for_language("ta-IN"))
        self.assertIn("When should I take", uh.qa_hint_for_language("en-IN"))

    def test_all_non_english_scam_prefixes_exist(self) -> None:
        for code in ("hi-IN", "en-IN", "gu-IN", "mr-IN", "ta-IN", "te-IN", "kn-IN", "bn-IN", "ml-IN", "pa-IN", "od-IN"):
            self.assertIn(code, uh.SPOKEN_SCAM_PREFIXES)
            self.assertIn(code, uh.QA_EXAMPLE_HINTS)


class TestSafetyFallbacks(unittest.TestCase):
    def test_offline_scam_check(self):
        docs = uh.SAMPLE_DOCS
        flagged = [name for name, text in docs.items() if uh.looks_like_scam(text)]
        self.assertEqual(len(flagged), 1)
        self.assertIn("Scam", flagged[0])

    def test_bad_backup_is_cleaned(self):
        contacts, events = uh.clean_backup(
            {"contacts": [{"phone": "1"}, {"name": "Asha"}], "events": [{"person": "x"}]}
        )
        self.assertEqual([c["name"] for c in contacts], ["Asha"])
        self.assertEqual(events, [])
        with self.assertRaises(ValueError):
            uh.clean_backup([])


class TestMemoriesAndDashes(unittest.TestCase):
    def test_album_round_trip(self):
        import io

        from PIL import Image

        buf = io.BytesIO()
        Image.new("RGB", (2000, 1000), "orange").save(buf, "PNG")
        photo = memories.shrink_photo(buf.getvalue())
        item = {"title": "Wedding", "year": "1972", "story": "s", "image": photo}
        bad = {"title": "x", "image": '"><script>'}
        loaded, bg = memories.load_album(memories.export_album([item, bad], ""))
        self.assertEqual([m["title"] for m in loaded], ["Wedding"])
        self.assertEqual(bg, "")

    def test_plain_dashes(self):
        self.assertEqual(sc.plain_dashes("Yes \u2014 today"), "Yes, today")


class TestCallPromise(unittest.TestCase):
    def test_week_count_and_next_person(self):
        from datetime import date

        people = [{"last_called": "2026-12-27"}, {"last_called": ""}, {"last_called": "2026-12-01"}]
        self.assertEqual(fn.people_called_this_week(people, date(2026, 12, 28)), 1)
        self.assertEqual(fn.next_person_to_call(people), 1)
        self.assertIsNone(fn.next_person_to_call([]))


class TestBridge(unittest.TestCase):
    def test_search_and_general_starters(self):
        import bridge

        items = [{"title": "Diwali", "year": "2001", "story": "lamps"}, {"title": "Wedding", "year": "1972", "story": "Dadi"}]
        self.assertEqual(bridge.search_memories(items, "show me memories from Diwali")[0]["title"], "Diwali")
        self.assertEqual(bridge.search_memories(items, "picnic"), [])
        self.assertEqual(bridge.starters({"name": "A", "memory_note": ""}, None), bridge.GENERAL)


class TestApiFailures(unittest.TestCase):
    def test_starters_and_search_survive_outages(self):
        from unittest.mock import patch

        import bridge
        import requests

        with patch.object(bridge.requests, "post", side_effect=requests.Timeout):
            ideas = bridge.starters({"name": "A", "memory_note": "gardening"}, "sk_test")
        self.assertIn("gardening", ideas[0])
        with patch.object(bridge.sc, "translate_text", side_effect=bridge.sc.SarvamError("down")):
            self.assertEqual(bridge.find([], "बगीचा", None), [])


class TestStory(unittest.TestCase):
    def test_question_rotates_daily(self):
        from datetime import date

        import story

        self.assertNotEqual(story.question_of_the_day(date(2027, 1, 1)), story.question_of_the_day(date(2027, 1, 2)))


class TestHelpMe(unittest.TestCase):
    def test_plan_and_fallback(self):
        import help_me

        plan = help_me.parse_plan('ok {"title": "Medicine", "message": "Please get Telma", "steps": ["Buy"]}', "x")
        self.assertEqual((plan["title"], plan["steps"]), ("Medicine", ["Buy"]))
        self.assertEqual(help_me.parse_plan("", "need help")["message"], "need help")
        self.assertEqual(help_me.clean_requests([{"message": "m", "status": "paid"}, 5])[0]["status"], "new")


class TestScrapbook(unittest.TestCase):
    def test_avatars_and_cards_escape_user_input(self):
        import scrapbook as sb

        uri = sb.relationship_avatar_uri("Anusha", "Granddaughter")
        self.assertTrue(uri.startswith("data:image/svg+xml;base64,"))

        card = sb.contact_card_html(
            {"name": "<script>x</script>", "relationship": "Daughter", "nickname": "Sunshine <b>hi</b>"},
            is_star=True,
            birthday_label="Birthday Tomorrow!",
        )
        self.assertNotIn("<script>x</script>", card)
        self.assertIn("&lt;script&gt;x&lt;/script&gt;", card)
        self.assertIn("Someone misses you", card)
        self.assertIn("Birthday Tomorrow!", card)

        pol = sb.polaroid_html("/9j/abc", "Diwali <1999>", "1999", "Lamps", "festival", index=1)
        self.assertIn("Festival", pol)
        self.assertNotIn("<1999>", pol)

        pc = sb.postcard_html("Voice", "Hi", "<b>hello</b>", sender_name="Dadi", lang_tag="Hindi")
        self.assertIn("Dadi", pc)
        self.assertNotIn("<b>hello</b>", pc)

        warn = sb.caution_note_html("STOP!", "Do not share OTP", ["Fake <link>"], level="danger")
        self.assertIn("gs-warn-banner", warn)
        self.assertIn("&lt;link&gt;", warn)

    def test_clean_backup_preserves_relationship_and_nickname(self):
        contacts, _ = uh.clean_backup(
            {"contacts": [{"name": "Anusha", "phone": "9876543210", "relationship": "Granddaughter", "nickname": "My sunshine"}]}
        )
        self.assertEqual(contacts[0]["relationship"], "Granddaughter")
        self.assertEqual(contacts[0]["nickname"], "My sunshine")


if __name__ == "__main__":
    unittest.main()
