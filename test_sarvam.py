"""Quick CLI smoke test for GharSaathi (Mayura + Sarvam 105B + Bulbul v3).

Usage:
    python test_sarvam.py
"""

from dotenv import load_dotenv

from sarvam_client import (
    assess_safety_and_urgency,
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

SAMPLE_SCAM = (
    "URGENT! Your SBI account will be BLOCKED in 2 hours. "
    "Click http://sbi-kyc-verify-now.xyz and enter OTP + ATM PIN now."
)


def main() -> None:
    load_dotenv()
    get_api_key()

    print("1/4 Testing Sarvam Prism (Scam & Urgency Shield)...")
    rx_safety = assess_safety_and_urgency(SAMPLE_RX)
    scam_safety = assess_safety_and_urgency(SAMPLE_SCAM)
    print(f"   Prescription scam risk: {rx_safety['scam_prob']:.0%} ({rx_safety['urgency']})")
    print(f"   Fake KYC SMS scam risk: {scam_safety['scam_prob']:.0%} ({scam_safety['urgency']})")

    print("2/4 Testing Mayura Translate (EN -> HI)...")
    hi_text = translate_text(SAMPLE_RX, target_language_code="hi-IN", source_language_code="en-IN")
    print(f"   Translated preview: {hi_text[:90]}...")

    print("3/4 Testing Sarvam 105B (Mewari mode)...")
    result = explain_document_for_grandparents(
        original_text=SAMPLE_RX,
        translated_text=hi_text,
        language_label="Mewari (मेवाड़ी · Experimental)",
    )
    print(f"   Type: {result['doc_type']}")
    print(f"   Headline: {result['headline']}")
    print(f"   WhatsApp summary: {result['family_whatsapp_summary']}")

    print("4/4 Testing Bulbul v3 TTS (slow pace=0.85)...")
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
