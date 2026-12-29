"""UI constants, localization helpers, phone formatters, and theme CSS for GharSaathi.

Extracted from app.py so helper logic stays modular and unit-testable offline.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any

SAMPLE_DOCS: dict[str, str] = {
    "💊 Medicine Slip": (
        "Dr. A. Mehta Clinic, Udaipur | Date: 24 Dec 2026\n"
        "Rx:\n"
        "1. Tab. Telma 40mg: 1 tablet every morning after breakfast (for Blood Pressure).\n"
        "2. Tab. Pan-D: 1 capsule daily before breakfast for 14 days.\n"
        "3. Tab. Dolo 650mg: 1 tablet ONLY if fever crosses 100°F (after food).\n"
        "Advice: Drink plenty of water, avoid extra salt. Follow-up visit on 7 Jan 2027 "
        "with your morning BP readings."
    ),
    "💡 Electricity Bill": (
        "AVVNL Udaipur: Electricity Bill Statement\n"
        "Consumer Name: Rameshwar Ji | Bill Month: Dec 2026\n"
        "Units Consumed: 184 kWh\n"
        "Current Bill Amount: Rs. 1,420\n"
        "Last Date Without Penalty: 05 Jan 2027\n"
        "Amount After Due Date: Rs. 1,495 (Late fee Rs. 75)\n"
        "Note: Previous bill paid on time. Zero arrears."
    ),
    "🏦 Pension Message": (
        "Dear Customer, your Life Certificate (Jeevan Pramaan) for Pension A/c XX4821 "
        "is due for annual submission before 31 Jan 2027. Kindly visit your nearest "
        "branch with Aadhaar & PPO number, or submit online via Jeevan Pramaan app, "
        "to ensure uninterrupted monthly pension credit. Never share your OTP with anyone."
    ),
    "🚨 Fake Bank Scam": (
        "URGENT!! Your SBI Bank account XX4821 will be BLOCKED within 2 hours because "
        "PAN KYC is expired. Click immediately: http://sbi-kyc-verify-now.xyz and enter "
        "your OTP + ATM PIN to avoid penalty Rs 5000. Call officer on 98XXXXXX12 now."
    ),
}

TEXT_SIZES: dict[str, dict[str, str]] = {
    "Normal": {"body": "20px", "headline": "28px", "section": "28px"},
    "Large": {"body": "22px", "headline": "30px", "section": "30px"},
    "Extra Large": {"body": "25px", "headline": "34px", "section": "32px"},
}

SPOKEN_SCAM_PREFIXES: dict[str, str] = {
    "hi-IN": "सावधान! यह संदेश नकली या धोखाधड़ी वाला लग रहा है। किसी लिंक पर क्लिक न करें और ओटीपी या पिन किसी को न बताएं। ",
    "en-IN": "Warning! This message may be a scam. Do not click any link and do not share your OTP or PIN. ",
    "gu-IN": "સાવધાન! આ સંદેશ નકલી અથવા છેતરપિંડીવાળો હોઈ શકે છે. કોઈ લિંક પર ક્લિક ન કરો અને OTP કે PIN કોઈને ન જણાવો. ",
    "mr-IN": "सावधान! हा संदेश खोटा किंवा फसवणुकीचा असू शकतो. कोणत्याही लिंकवर क्लिक करू नका आणि OTP किंवा PIN कोणालाही सांगू नका. ",
    "ta-IN": "எச்சரிக்கை! இந்தச் செய்தி போலியாக அல்லது மோசடியாக இருக்கலாம். எந்த இணைப்பையும் கிளிக் செய்யாதீர்கள், OTP அல்லது PIN பகிராதீர்கள். ",
    "te-IN": "జాగ్రత్త! ఈ సందేశం నకిలీ లేదా మోసపూరితమైనది కావచ్చు. ఏ లింక్‌పై క్లిక్ చేయకండి మరియు OTP లేదా PIN ఎవరికీ చెప్పకండి. ",
    "kn-IN": "ಎಚ್ಚರಿಕೆ! ಈ ಸಂದೇಶ ನಕಲಿ ಅಥವಾ ಮೋಸದಂತಿದೆ. ಯಾವುದೇ ಲಿಂಕ್ ಒತ್ತಬೇಡಿ ಮತ್ತು OTP ಅಥವಾ PIN ಯಾರಿಗೂ ಹೇಳಬೇಡಿ. ",
    "bn-IN": "সাবধান! এই বার্তাটি ভুয়া বা প্রতারণামূলক হতে পারে। কোনো লিঙ্কে ক্লিক করবেন না এবং OTP বা PIN কাউকে দেবেন না। ",
    "ml-IN": "മുന്നറിയിപ്പ്! ഈ സന്ദേശം വ്യാജമോ തട്ടിപ്പോ ആകാം. ഒരു ലിങ്കിലും ക്ലിക്ക് ചെയ്യരുത്, OTP അല്ലെങ്കിൽ PIN ആരുമായും പങ്കിടരുത്. ",
    "pa-IN": "ਸਾਵਧਾਨ! ਇਹ ਸੁਨੇਹਾ ਨਕਲੀ ਜਾਂ ਧੋਖਾਧੜੀ ਵਾਲਾ ਹੋ ਸਕਦਾ ਹੈ। ਕਿਸੇ ਲਿੰਕ 'ਤੇ ਕਲਿੱਕ ਨਾ ਕਰੋ ਅਤੇ OTP ਜਾਂ PIN ਕਿਸੇ ਨੂੰ ਨਾ ਦੱਸੋ। ",
    "od-IN": "ସାବଧାନ! ଏହି ବାର୍ତ୍ତାଟି ନକଲି କିମ୍ବା ଠକେଇ ହୋଇପାରେ। କୌଣସି ଲିଙ୍କରେ କ୍ଲିକ୍ କରନ୍ତୁ ନାହିଁ ଏବଂ OTP କିମ୍ବା PIN କାହାକୁ ଦିଅନ୍ତୁ ନାହିଁ। ",
}

QA_EXAMPLE_HINTS: dict[str, str] = {
    "hi-IN": 'Tap the microphone and ask anything, like "यह दवाई कब लेनी है?" or "आखिरी तारीख कब है?"',
    "en-IN": 'Tap the microphone and ask anything, like "When should I take this tablet?" or "What is the due date?"',
    "gu-IN": 'Tap the microphone and ask anything, like "આ દવા ક્યારે લેવી?" or "છેલ્લી તારીખ કઈ છે?"',
    "mr-IN": 'Tap the microphone and ask anything, like "ही गोळी कधी घ्यायची?" or "शेवटची तारीख कोणती?"',
    "ta-IN": 'Tap the microphone and ask anything, like "இந்த மாத்திரையை எப்போது எடுக்க வேண்டும்?" or "கடைசி தேதி என்ன?"',
    "te-IN": 'Tap the microphone and ask anything, like "ఈ మందు ఎప్పుడు వేసుకోవాలి?" or "చివరి తేదీ ఏమిటి?"',
    "kn-IN": 'Tap the microphone and ask anything, like "ಈ ಮಾತ್ರೆ ಯಾವಾಗ ತೆಗೆದುಕೊಳ್ಳಬೇಕು?" or "ಕೊನೆಯ ದಿನಾಂਕ ಯಾವುದು?"',
    "bn-IN": 'Tap the microphone and ask anything, like "এই ওষুধ কখন খাব?" or "শেষ তারিখ কবে?"',
    "ml-IN": 'Tap the microphone and ask anything, like "ഈ ഗുളിക എപ്പോഴാണ് കഴിക്കേണ്ടത്?" or "അവസാന തീയതി എന്നാണ്?"',
    "pa-IN": 'Tap the microphone and ask anything, like "ਇਹ ਦਵਾਈ ਕਦੋਂ ਲੈਣੀ ਹੈ?" or "ਆਖ਼ਰੀ ਤਾਰੀਖ਼ ਕੀ ਹੈ?"',
    "od-IN": 'Tap the microphone and ask anything, like "ଏହି ଔଷଧ କେବେ ଖାଇବି?" or "ଶେଷ ତାରିଖ କେବେ?"',
}


_SCAM_SIGNS = [
    r"\b(?:share|enter|send|tell)\b[^.\n]{0,40}\b(?:otp|pin|cvv|password)\b",
    r"https?://\S*(?:kyc|verify|reward|prize|refund)",
    r"\bblocked?\b[^.\n]{0,40}\b(?:hours?|today|immediately)\b",
    r"\b(?:lottery|you (?:have )?won)\b",
    r"\bclick\b[^.\n]{0,20}\b(?:immediately|now)\b",
]


def looks_like_scam(text: str) -> bool:
    """Offline backup check for when Sarvam Prism cannot be reached."""
    hits = 0
    for sentence in re.split(r"(?<=[.!?])\s+|\n", text):
        # "Never share your OTP" is advice, not a scam sign.
        if re.search(r"\b(?:never|do not|don't)\b", sentence, flags=re.IGNORECASE):
            continue
        hits += sum(bool(re.search(p, sentence, flags=re.IGNORECASE)) for p in _SCAM_SIGNS)
    return hits >= 2


def clean_backup(loaded: Any) -> tuple[list[dict[str, str]] | None, list[dict[str, Any]] | None]:
    """Validate a restored notebook so a bad file cannot crash the app."""
    if not isinstance(loaded, dict):
        raise ValueError("This is not a GharSaathi backup file.")
    contacts = events = None
    if isinstance(loaded.get("contacts"), list):
        contacts = [
            {
                key: str(c.get(key) or "").strip()
                for key in ("name", "phone", "memory_note", "cadence", "last_called", "pending", "relationship", "nickname")
            }
            | ({"photo": p} if (p := str(c.get("photo") or "")).startswith("/9j/") and re.fullmatch(r"[A-Za-z0-9+/=]+", p) else {})
            for c in loaded["contacts"]
            if isinstance(c, dict) and str(c.get("name") or "").strip()
        ][:20]
    if isinstance(loaded.get("events"), list):
        events = []
        for e in loaded["events"]:
            try:
                month, day = int(e["month"]), int(e["day"])
                person = str(e["person"]).strip()
            except (KeyError, TypeError, ValueError):
                continue
            if person and 1 <= month <= 12 and 1 <= day <= 31:
                events.append(
                    {
                        "event_type": str(e.get("event_type") or "🌼 Special Day"),
                        "person": person,
                        "month": month,
                        "day": day,
                        "note": str(e.get("note") or ""),
                        "phone": str(e.get("phone") or ""),
                    }
                )
        events = events[:50]
    return contacts, events


def audio_signature(audio_bytes: bytes) -> str:
    """Stable collision-safe SHA-256 signature for deduplicating recorded audio."""
    return hashlib.sha256(audio_bytes).hexdigest()


def normalize_phone_digits(phone: str) -> str:
    """Extract digits for WhatsApp wa.me links (assumes +91 for 10-digit Indian numbers)."""
    digits = re.sub(r"\D", "", phone)
    if len(digits) == 10:
        return "91" + digits
    return digits


def format_tel_href(phone: str) -> str:
    """Build a safe tel: link (assumes +91 for 10-digit Indian numbers)."""
    cleaned = re.sub(r"[^\d+]", "", phone)
    if not cleaned.startswith("+") and len(cleaned) == 10:
        cleaned = "+91" + cleaned
    return f"tel:{cleaned}"


def build_spoken_text(summary: str, safety: dict[str, Any] | None, lang_code: str) -> str:
    """Prepend a localized scam alert before TTS playback if Sarvam Prism flags high risk."""
    if safety and safety.get("scam_prob", 0.0) >= 0.5:
        prefix = SPOKEN_SCAM_PREFIXES.get(lang_code, SPOKEN_SCAM_PREFIXES["en-IN"])
        return prefix + summary
    return summary


def qa_hint_for_language(lang_code: str, dialect: str | None = None) -> str:
    """Return a friendly localized voice-question example for Step 3."""
    if dialect == "mewari":
        return 'Tap the microphone and ask anything, like "आ गोली कदी लेणी है?" or "आखिरी तारीख कदी है?"'
    return QA_EXAMPLE_HINTS.get(lang_code, QA_EXAMPLE_HINTS["en-IN"])


def build_theme_css(sizes: dict[str, str]) -> str:
    """Return the unified GharSaathi scrapbook design-system stylesheet."""
    import scrapbook

    return scrapbook.build_theme_css(sizes)
