"""Quick CLI smoke test for GharSaathi (Mayura + Sarvam 105B + Bulbul v3).

Usage:
    python test_sarvam.py
"""

from dotenv import load_dotenv

from sarvam_client import (
    explain_document_for_grandparents,
    get_api_key,
    synthesize_speech,
    translate_text,
)

SAMPLE_RX = (
    "Dr. Sharma Clinic, Udaipur. Patient: Dadi ji. Date: 24 Dec 2026.\n"
    "1. Tab. Telma 40mg - 1 tablet once daily after breakfast for BP.\n"
    "2. Tab. Dolo 650mg - 1 tablet only if fever > 100F, after food.\n"
    "Review after 15 days. Bring old BP chart."
)


def main() -> None:
    load_dotenv()
    get_api_key()

    print("1/3 Testing Mayura Translate (EN -> HI)...")
    hi_text = translate_text(SAMPLE_RX, target_language_code="hi-IN", source_language_code="en-IN")
    print(f"   Translated preview: {hi_text[:90]}...")

    print("2/3 Testing Sarvam 105B (Mewari mode)...")
    result = explain_document_for_grandparents(
        original_text=SAMPLE_RX,
        translated_text=hi_text,
        language_label="Mewari (मेवाड़ी · Experimental)",
    )
    print(f"   Type: {result['doc_type']}")
    print(f"   Headline: {result['headline']}")
    print(f"   WhatsApp summary: {result['family_whatsapp_summary']}")

    print("3/3 Testing Bulbul v3 TTS (slow pace=0.85)...")
    audio = synthesize_speech(
        result["spoken_summary"],
        language_code="hi-IN",
        speaker="priya",
        pace=0.85,
    )
    print(f"   Generated {len(audio):,} bytes of WAV audio.")
    print("All good! Run `streamlit run app.py` to launch GharSaathi.")


if __name__ == "__main__":
    main()
