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
                for key in ("name", "phone", "memory_note", "cadence", "last_called", "pending")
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
    """Return the warm, high-contrast Fraunces + Nunito + Noto Sans Devanagari stylesheet."""
    return f"""
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,800&family=Noto+Sans+Devanagari:wght@400;600;700&family=Nunito:wght@500;600;700;800&display=swap" rel="stylesheet">
    <style>
    html, body, .stApp, [class*="css"] {{
        font-family: 'Nunito', 'Noto Sans Devanagari', sans-serif !important;
    }}
    .block-container {{
        max-width: 780px;
        padding-top: 3.2rem !important;
        padding-bottom: 3rem;
    }}
    .gs-hero {{
        background: linear-gradient(135deg, #5c2414 0%, #8c3b16 60%, #b45309 100%);
        padding: 1.7rem 1.9rem;
        border-radius: 22px;
        color: #fffaf0;
        margin-top: 0.5rem;
        margin-bottom: 1.25rem;
        box-shadow: 0 8px 24px rgba(92, 36, 20, 0.20);
    }}
    .gs-hero h1 {{
        font-family: 'Fraunces', 'Noto Sans Devanagari', serif !important;
        margin: 0;
        font-size: 2.55rem;
        font-weight: 800;
        color: #fffaf0;
        letter-spacing: -0.02em;
    }}
    .gs-hero p {{
        font-family: 'Nunito', 'Noto Sans Devanagari', sans-serif !important;
        margin: 0.5rem 0 0 0;
        font-size: {sizes["body"]};
        line-height: 1.55;
        color: #fff7ed;
    }}
    .gs-step {{
        font-family: 'Fraunces', 'Noto Sans Devanagari', serif !important;
        font-size: {sizes["section"]};
        font-weight: 800;
        margin: 1.25rem 0 0.35rem 0;
        line-height: 1.3;
    }}
    .gs-hint {{
        font-size: calc({sizes["body"]} - 2px);
        opacity: 0.88;
        margin-bottom: 0.7rem;
    }}
    .gs-cream-card {{
        background: #fff8eb;
        color: #231914;
        border: 2.5px solid #d97706;
        border-radius: 20px;
        padding: 1.4rem 1.55rem;
        margin: 0.8rem 0 1rem 0;
        box-shadow: 0 6px 18px rgba(120, 53, 15, 0.09);
    }}
    .gs-badge {{
        display: inline-block;
        padding: 0.25rem 0.85rem;
        border-radius: 999px;
        background: #fde68a;
        color: #78350f;
        font-size: 0.92rem;
        font-weight: 700;
        margin-bottom: 0.65rem;
    }}
    .gs-headline {{
        font-family: 'Fraunces', 'Noto Sans Devanagari', serif !important;
        font-size: {sizes["headline"]};
        font-weight: 800;
        color: #1c130e;
        line-height: 1.38;
        margin-bottom: 0.8rem;
    }}
    .gs-point {{
        font-family: 'Nunito', 'Noto Sans Devanagari', sans-serif !important;
        font-size: {sizes["body"]};
        color: #29201a;
        line-height: 1.7;
        margin: 0.55rem 0;
        padding-left: 0.2rem;
    }}
    .gs-dates-box {{
        background: #fef3c7;
        color: #291d0e;
        border: 2px solid #f59e0b;
        border-radius: 14px;
        padding: 1rem 1.25rem;
        margin: 0.8rem 0;
        font-size: {sizes["body"]};
        line-height: 1.65;
    }}
    .gs-safe-banner {{
        background: #ecfdf5;
        color: #064e3b;
        border: 2.5px solid #10b981;
        border-radius: 14px;
        padding: 1rem 1.25rem;
        font-size: {sizes["body"]};
        font-weight: 700;
        margin: 0.8rem 0;
    }}
    .gs-warn-banner {{
        background: #fef2f2;
        color: #7f1d1d;
        border: 3px solid #dc2626;
        border-radius: 14px;
        padding: 1.15rem 1.3rem;
        font-size: {sizes["body"]};
        font-weight: 800;
        line-height: 1.55;
        margin: 0.8rem 0;
    }}
    .gs-amber-banner {{
        background: #fffbeb;
        color: #78350f;
        border: 2.5px solid #f59e0b;
        border-radius: 14px;
        padding: 1rem 1.25rem;
        font-size: {sizes["body"]};
        font-weight: 700;
        margin: 0.8rem 0;
    }}
    .gs-answer-card {{
        background: #ecfdf5;
        color: #064e3b;
        border-left: 6px solid #059669;
        border-radius: 14px;
        padding: 1.1rem 1.3rem;
        font-size: {sizes["body"]};
        line-height: 1.7;
        margin: 0.65rem 0;
    }}
    .gs-family-card {{
        background: #fdf2f8;
        color: #500724;
        border: 2.5px solid #db2777;
        border-radius: 20px;
        padding: 1.3rem 1.45rem;
        margin: 0.9rem 0 0.8rem 0;
    }}
    .gs-family-card h3 {{
        font-family: 'Fraunces', 'Noto Sans Devanagari', serif !important;
        margin: 0 0 0.35rem 0;
        color: #831843;
        font-size: {sizes["section"]};
        font-weight: 800;
    }}
    .gs-family-card p {{
        margin: 0;
        font-size: {sizes["body"]};
        line-height: 1.55;
        color: #500724;
    }}
    .gs-listen-label {{
        background: #eff6ff;
        color: #1e3a8a;
        border: 2px solid #3b82f6;
        border-radius: 14px;
        padding: 0.7rem 1rem;
        font-size: {sizes["body"]};
        font-weight: 700;
        margin-bottom: 0.45rem;
    }}
    .stButton > button, .stLinkButton > a, .stDownloadButton > button {{
        font-family: 'Nunito', 'Noto Sans Devanagari', sans-serif !important;
        min-height: 54px !important;
        border-radius: 14px !important;
        font-size: 1.14rem !important;
        font-weight: 700 !important;
    }}
    .st-key-btn_other_help button {{
        background: #fef3c7 !important;
        color: #78350f !important;
        border: 2px solid #d97706 !important;
    }}
    .st-key-btn_other_help button:hover {{
        background: #fde68a !important;
    }}
    .st-key-btn_voice_letter button {{
        background: #fce7f3 !important;
        color: #831843 !important;
        border: 2px solid #db2777 !important;
    }}
    .st-key-btn_voice_letter button:hover {{
        background: #fbcfe8 !important;
    }}
    .st-key-btn_reminders button {{
        background: #ecfdf5 !important;
        color: #065f46 !important;
        border: 2px solid #10b981 !important;
    }}
    .st-key-btn_reminders button:hover {{
        background: #d1fae5 !important;
    }}
    .gs-reminder-card {{
        background: #f0fdf4;
        color: #14532d;
        border: 2px solid #16a34a;
        border-radius: 16px;
        padding: 1rem 1.25rem;
        margin: 0.7rem 0;
        font-size: {sizes["body"]};
        line-height: 1.55;
    }}
    .gs-contact-card {{
        background: #fff8eb;
        color: #231914;
        border: 2px solid #e7cfb0;
        border-radius: 16px;
        padding: 1rem 1.2rem;
        margin: 0.65rem 0;
    }}
    .gs-sched-card {{
        background: #f8fafc;
        color: #1e293b;
        border: 2px solid #cbd5e1;
        border-radius: 14px;
        padding: 0.9rem 1rem;
        margin: 0.35rem 0;
        font-size: calc({sizes["body"]} - 2px);
        line-height: 1.55;
        height: 100%;
    }}
    .gs-sched-title {{
        font-weight: 800;
        font-size: 1.02rem;
        color: #0f172a;
        margin-bottom: 0.35rem;
    }}
    textarea, input {{
        font-family: 'Nunito', 'Noto Sans Devanagari', sans-serif !important;
        font-size: 1.08rem !important;
        background-color: #ffffff !important;
        color: #231914 !important;
        border-color: #d6c7b2 !important;
    }}
    [data-testid="stSidebar"] small, [data-testid="stCaptionContainer"] {{
        color: #574337 !important;
    }}
    .gs-photo {{
        background: #ffffff;
        color: #231914;
        padding: 0.6rem 0.6rem 0.3rem;
        margin: 0.8rem 0 0.4rem;
        box-shadow: 0 6px 16px rgba(60, 30, 15, 0.20);
        font-size: {sizes["body"]};
    }}
    .gs-photo img {{ width: 100%; display: block; margin-bottom: 0.5rem; }}
    .stButton button p, .stLinkButton a p, .stDownloadButton button p {{ font-size: {sizes["body"]} !important; line-height: 1.3; }}
    [data-testid="stWidgetLabel"] p, [data-testid="stExpander"] summary p {{ font-size: {sizes["body"]} !important; }}
    [data-testid="stCaptionContainer"] p {{ font-size: 1rem !important; opacity: 1; }}
    .st-key-menu button {{ min-height: 76px !important; padding: 0.4rem !important; }}
    .st-key-menu button * {{ white-space: normal !important; overflow: visible !important; text-overflow: clip !important; }}
    .st-key-btn_memories button[kind="secondary"] {{ background: #eff6ff !important; color: #1e3a8a !important; border: 2px solid #3b82f6 !important; }}
    @media (max-width: 640px) {{
        .gs-hero {{ padding: 1rem 1.1rem; border-radius: 16px; }}
        .gs-hero h1 {{ font-size: 1.9rem; }}
        .gs-hero p {{ display: none; }}
        .st-key-menu [data-testid="stHorizontalBlock"] {{ flex-direction: row; flex-wrap: wrap; gap: 0.6rem; }}
        .st-key-menu [data-testid="stColumn"] {{ min-width: calc(50% - 0.4rem) !important; flex: 1 1 calc(50% - 0.4rem) !important; }}
    }}
    .stApp {{ background-color: #fbf6ec; color: #2b1a12; line-height: 1.6; }}
    .gs-hero {{ background: #6e2a1e !important; box-shadow: none; }}
    [data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li, input, textarea {{ font-size: {sizes["body"]} !important; font-family: 'Noto Sans', 'Noto Sans Devanagari', sans-serif; }}
    h3, .gs-step {{ font-size: {sizes["section"]} !important; }}
    .stButton button, .stLinkButton a, .stDownloadButton button, [data-testid="stFormSubmitButton"] button {{ min-height: 60px; border-radius: 16px; }}
    button[kind="primary"], a[kind="primary"] {{ background: #8c2f1b !important; border-color: #8c2f1b !important; color: #fffaf0 !important; }}
    button[kind="primary"] *, a[kind="primary"] * {{ color: #fffaf0 !important; }}
    [data-testid="stCaptionContainer"] p {{ color: #4a352a !important; }}
    .stApp .st-key-menu .stButton button[kind="primary"] {{ background: #8c2f1b !important; color: #fffaf0 !important; border: 2px solid #8c2f1b !important; }}
    .stApp {{ background-image: radial-gradient(#ead9bd 1px, transparent 1px); background-size: 22px 22px; }}
    h3 {{ font-family: Georgia, 'Noto Serif Devanagari', serif; color: #6e2a1e; }}
    .gs-story {{ background: #fffdf7; border: 1px solid #e3cda8; border-left: 8px solid #8c2f1b; border-radius: 18px; padding: 1.1rem 1.2rem; margin: 0.6rem 0; font-family: Georgia, 'Noto Serif Devanagari', serif; font-size: {sizes["headline"]}; line-height: 1.55; color: #2b1a12; box-shadow: 0 6px 18px rgba(80, 40, 15, 0.10); }}
    [data-testid="stVerticalBlockBorderWrapper"] {{ background: #fffdf7; border-radius: 18px; }}
    </style>
    """
