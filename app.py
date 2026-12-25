"""GharSaathi: Reading confusing papers aloud for grandparents in Mewari and Indian languages.

Track 6: Call Family More | Sarvam Year-End Hackathon 2026
"""

from __future__ import annotations

import html
import os
from typing import Any
from urllib.parse import quote

import streamlit as st
from dotenv import load_dotenv

from sarvam_client import (
    LANGUAGES,
    TTS_SPEAKERS,
    SarvamError,
    answer_followup_question,
    assess_safety_and_urgency,
    explain_document_for_grandparents,
    parse_document,
    synthesize_speech,
    transcribe_audio,
    translate_text,
)

load_dotenv()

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
    "Normal": {"body": "18px", "headline": "24px", "section": "22px"},
    "Large": {"body": "21px", "headline": "28px", "section": "25px"},
    "Extra Large": {"body": "24px", "headline": "32px", "section": "28px"},
}

st.set_page_config(
    page_title="GharSaathi: Your Paper & Voice Helper",
    page_icon="🏡",
    layout="centered",
    initial_sidebar_state="collapsed",
)


def init_state() -> None:
    st.session_state.setdefault("doc_text", "")
    st.session_state.setdefault("translated_text", "")
    st.session_state.setdefault("result", None)
    st.session_state.setdefault("safety", None)
    st.session_state.setdefault("summary_audio", None)
    st.session_state.setdefault("qa_history", [])
    st.session_state.setdefault("last_q_audio_sig", None)
    st.session_state.setdefault("q_draft", "")


def reset_all() -> None:
    st.session_state.doc_text = ""
    st.session_state.translated_text = ""
    st.session_state.result = None
    st.session_state.safety = None
    st.session_state.summary_audio = None
    st.session_state.qa_history = []
    st.session_state.last_q_audio_sig = None
    st.session_state.q_draft = ""


init_state()

# Sidebar holds family / technical setup so the main screen stays calm and simple
with st.sidebar:
    st.subheader("⚙️ Family Setup")
    env_key = os.getenv("SARVAM_API_KEY", "").strip()
    has_env_key = bool(env_key and env_key != "your_sarvam_api_key_here")
    api_key_input = st.text_input(
        "Sarvam API Key",
        value="",
        type="password",
        placeholder="Using .env key" if has_env_key else "Paste sk_... key here",
        help="Get your key from https://indus.sarvam.ai/key-management",
    )
    active_key = api_key_input.strip() or (env_key if has_env_key else "")
    st.caption("✅ Ready to use" if active_key else "⚠️ Ask family to add the API key above or in .env")

    st.divider()
    language_label = st.selectbox("Language", list(LANGUAGES.keys()), index=0)
    lang_cfg = LANGUAGES[language_label]

    text_size_label = st.radio(
        "Text size",
        list(TEXT_SIZES.keys()),
        index=1,
        horizontal=True,
    )
    speaker = st.selectbox("Voice", TTS_SPEAKERS, index=0)
    pace = st.slider(
        "Speaking speed (left = slower)",
        min_value=0.70,
        max_value=1.05,
        value=0.85,
        step=0.05,
    )

    if lang_cfg["dialect"] == "mewari":
        st.info(
            "Mewari mode (experimental): uses Hindi translation via Mayura, "
            "adapts wording to Mewari (Devanagari) with Sarvam 105B, and reads "
            "aloud slowly with Bulbul hi-IN."
        )

    st.divider()
    st.caption(
        "Powered by Sarvam AI: Document AI, Sarvam Prism, Mayura Translate, "
        "Sarvam 105B, Bulbul v3, and Saaras v4."
    )

sizes = TEXT_SIZES[text_size_label]

# Warm, high-contrast CSS tuned for older eyes (explicit dark ink on cream cards in all themes)
st.markdown(
    f"""
    <style>
    .block-container {{
        max-width: 780px;
        padding-top: 1.5rem;
        padding-bottom: 3rem;
    }}
    .gs-hero {{
        background: linear-gradient(135deg, #5c2414 0%, #8c3b16 60%, #b45309 100%);
        padding: 1.6rem 1.8rem;
        border-radius: 20px;
        color: #fffaf0;
        margin-bottom: 1.3rem;
        box-shadow: 0 6px 20px rgba(92, 36, 20, 0.18);
    }}
    .gs-hero h1 {{
        margin: 0;
        font-size: 2.35rem;
        font-weight: 800;
        color: #fffaf0;
        letter-spacing: -0.02em;
    }}
    .gs-hero p {{
        margin: 0.5rem 0 0 0;
        font-size: {sizes["body"]};
        line-height: 1.5;
        color: #fff7ed;
    }}
    .gs-step {{
        font-size: {sizes["section"]};
        font-weight: 800;
        margin: 1.2rem 0 0.35rem 0;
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
        border-radius: 18px;
        padding: 1.35rem 1.5rem;
        margin: 0.8rem 0 1rem 0;
        box-shadow: 0 4px 14px rgba(120, 53, 15, 0.08);
    }}
    .gs-badge {{
        display: inline-block;
        padding: 0.25rem 0.8rem;
        border-radius: 999px;
        background: #fde68a;
        color: #78350f;
        font-size: 0.92rem;
        font-weight: 700;
        margin-bottom: 0.65rem;
    }}
    .gs-headline {{
        font-size: {sizes["headline"]};
        font-weight: 800;
        color: #1c130e;
        line-height: 1.35;
        margin-bottom: 0.75rem;
    }}
    .gs-point {{
        font-size: {sizes["body"]};
        color: #29201a;
        line-height: 1.65;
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
        line-height: 1.6;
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
        line-height: 1.5;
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
        line-height: 1.65;
        margin: 0.65rem 0;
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
    .stButton > button, .stLinkButton > a {{
        min-height: 54px !important;
        border-radius: 14px !important;
        font-size: 1.05rem !important;
        font-weight: 700 !important;
    }}
    textarea, input {{
        font-size: 1.08rem !important;
    }}
    </style>
    <div class="gs-hero">
        <h1>🏡 GharSaathi</h1>
        <p>Show any confusing doctor slip, bill, or bank message. Hear it clearly in simple <strong>{html.escape(language_label.split(" ")[0])}</strong>, and stay safe from scams.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Quick controls strip right on the main screen (no hunting in the sidebar!)
lang_col, reset_col = st.columns([2.2, 1])
with lang_col:
    st.markdown(f"**Speaking language:** {html.escape(language_label)}")
with reset_col:
    if st.button("🔄 Start Over", use_container_width=True):
        reset_all()
        st.rerun()

# Step 1: Add the paper
st.markdown('<div class="gs-step">1. Show or paste your paper</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="gs-hint">Tap a sample below to try it right away, upload a photo/PDF, or paste a message.</div>',
    unsafe_allow_html=True,
)

sample_items = list(SAMPLE_DOCS.items())
row1 = st.columns(2)
row2 = st.columns(2)
for col, (label, text) in zip(row1 + row2, sample_items):
    with col:
        if st.button(label, key=f"sample_{label}", use_container_width=True):
            st.session_state.doc_text = text
            st.session_state.result = None
            st.session_state.safety = None
            st.session_state.summary_audio = None
            st.session_state.qa_history = []
            st.session_state.q_draft = ""
            st.rerun()

uploaded = st.file_uploader(
    "Upload a photo or PDF of your paper",
    type=["pdf", "png", "jpg", "jpeg"],
)

if uploaded is not None:
    if st.button("📖 Read Words From This Photo / PDF", use_container_width=True):
        with st.spinner("Reading your paper carefully..."):
            try:
                extracted = parse_document(
                    file_bytes=uploaded.getvalue(),
                    filename=uploaded.name,
                    mime_type=uploaded.type or "application/octet-stream",
                    language="en-IN",
                    api_key=active_key or None,
                )
                st.session_state.doc_text = extracted
                st.session_state.result = None
                st.session_state.safety = None
                st.session_state.summary_audio = None
                st.session_state.qa_history = []
                st.success("Got it! Now tap the big orange button below.")
            except SarvamError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Could not read that file: {exc}")

doc_text = st.text_area(
    "Paper text",
    value=st.session_state.doc_text,
    height=155,
    placeholder="Paste your message, bill, or doctor slip here...",
    label_visibility="collapsed",
)
st.session_state.doc_text = doc_text

# Step 2: One giant button
st.markdown('<div class="gs-step">2. Listen and understand</div>', unsafe_allow_html=True)
explain_clicked = st.button(
    "🔊 Explain Clearly & Read Aloud",
    type="primary",
    use_container_width=True,
)

if explain_clicked:
    if not doc_text.strip():
        st.warning("First tap a sample button, upload a photo, or paste a message above.")
    else:
        try:
            with st.spinner("Checking if this paper is safe..."):
                try:
                    safety = assess_safety_and_urgency(doc_text, api_key=active_key or None)
                except SarvamError:
                    safety = None
            with st.spinner("Turning English into simple words..."):
                translated = translate_text(
                    doc_text,
                    target_language_code=lang_cfg["code"],
                    source_language_code="auto",
                    api_key=active_key or None,
                )
            with st.spinner(f"Preparing easy {language_label.split(' ')[0]} explanation..."):
                result = explain_document_for_grandparents(
                    original_text=doc_text,
                    translated_text=translated,
                    language_label=language_label,
                    api_key=active_key or None,
                )
            with st.spinner("Recording slow, clear voice..."):
                audio = synthesize_speech(
                    text=result["spoken_summary"],
                    language_code=lang_cfg["code"],
                    speaker=speaker,
                    pace=pace,
                    api_key=active_key or None,
                )
            st.session_state.translated_text = translated
            st.session_state.result = result
            st.session_state.safety = safety
            st.session_state.summary_audio = audio
            st.session_state.qa_history = []
            st.session_state.q_draft = ""
            st.rerun()
        except SarvamError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(f"Something went wrong: {exc}")

# Results section: big audio player first, clear safety banner, high-contrast cream card
if st.session_state.result:
    res: dict[str, Any] = st.session_state.result
    safety = st.session_state.get("safety")

    st.divider()

    # Big Audio Player RIGHT at the top
    if st.session_state.summary_audio:
        st.markdown(
            '<div class="gs-listen-label">▶️ Tap the Play button below to hear it slowly</div>',
            unsafe_allow_html=True,
        )
        st.audio(st.session_state.summary_audio, format="audio/wav")

    # Plain-language Safety Banner (no confusing decimals)
    if safety:
        scam_pct = round(safety["scam_prob"] * 100)
        if safety["scam_prob"] >= 0.5:
            st.markdown(
                f'<div class="gs-warn-banner">'
                f'🚨 STOP! This looks like a FAKE or SCAM message ({scam_pct}% risk).<br>'
                f'Do NOT click any link. Do NOT share your OTP or ATM PIN. Call your family first!'
                f'</div>',
                unsafe_allow_html=True,
            )
        elif safety["urgency"] == "urgent_today":
            st.markdown(
                '<div class="gs-amber-banner">⏰ Important: This paper needs attention today. Please share it with your family.</div>',
                unsafe_allow_html=True,
            )
        elif safety["urgency"] == "this_week":
            st.markdown(
                '<div class="gs-amber-banner">📅 Gentle reminder: No panic, just take care of this soon.</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="gs-safe-banner">✅ This looks safe and normal. No scam signs found.</div>',
                unsafe_allow_html=True,
            )

    # Large-print Cream Explanation Card
    safe_doc_type = html.escape(res["doc_type"])
    safe_headline = html.escape(res["headline"])
    points_html = "".join(
        f'<div class="gs-point">• {html.escape(p)}</div>' for p in res["simple_points"]
    )
    st.markdown(
        f"""
        <div class="gs-cream-card">
            <span class="gs-badge">{safe_doc_type}</span>
            <div class="gs-headline">{safe_headline}</div>
            {points_html}
        </div>
        """,
        unsafe_allow_html=True,
    )

    if res["important_dates_or_amounts"]:
        dates_html = "".join(
            f"<div>• <strong>{html.escape(item)}</strong></div>"
            for item in res["important_dates_or_amounts"]
        )
        st.markdown(
            f'<div class="gs-dates-box"><strong>📅 Important dates, doses & amounts:</strong>{dates_html}</div>',
            unsafe_allow_html=True,
        )

    if res.get("safety_note"):
        st.markdown(
            f'<div class="gs-amber-banner">💛 {html.escape(res["safety_note"])}</div>',
            unsafe_allow_html=True,
        )

    # One-tap WhatsApp family share button right out in the open!
    wa_text = res.get("family_whatsapp_summary") or res.get("headline", "")
    wa_url = f"https://wa.me/?text={quote(wa_text)}"
    st.link_button("📲 Send This Summary to Family on WhatsApp", wa_url, use_container_width=True)

    with st.expander("See Hindi text / family copy"):
        if lang_cfg["dialect"] == "mewari" and res.get("hindi_backup"):
            st.markdown("**Simple Hindi version:**")
            st.write(res["hindi_backup"])
        st.markdown("**English note sent on WhatsApp:**")
        st.write(wa_text)

    # Step 3: Ask a question in their own voice
    st.divider()
    st.markdown('<div class="gs-step">3. Have a doubt? Ask by speaking</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="gs-hint">Tap the microphone and ask anything, like "Yeh dawai kab leni hai?" or "Last date kya hai?"</div>',
        unsafe_allow_html=True,
    )

    q_audio = st.audio_input("Tap to speak your question", key="grandparent_mic")
    if q_audio is not None:
        q_bytes = q_audio.getvalue()
        sig = (len(q_bytes), hash(q_bytes[:2048]))
        if sig != st.session_state.last_q_audio_sig:
            with st.spinner("Listening carefully..."):
                try:
                    stt = transcribe_audio(
                        audio_bytes=q_bytes,
                        filename=q_audio.name or "question.wav",
                        mime_type=q_audio.type or "audio/wav",
                        mode="codemix",
                        api_key=active_key or None,
                    )
                    heard = (stt.get("transcript") or "").strip()
                    if heard:
                        st.session_state.q_draft = heard
                        st.session_state.last_q_audio_sig = sig
                        st.success(f"I heard: {heard}")
                    else:
                        st.warning("I could not hear that clearly. Please try speaking again.")
                except SarvamError as exc:
                    st.error(str(exc))

    q_text = st.text_input(
        "Or type your question here",
        value=st.session_state.q_draft,
        placeholder="Example: Should I take this tablet before food?",
    )
    st.session_state.q_draft = q_text

    if st.button("💬 Answer & Read Aloud", use_container_width=True):
        if not q_text.strip():
            st.warning("Please speak or type your question first.")
        else:
            try:
                with st.spinner("Finding the answer in your paper..."):
                    qa = answer_followup_question(
                        original_text=doc_text,
                        question=q_text,
                        language_label=language_label,
                        api_key=active_key or None,
                    )
                with st.spinner("Recording voice reply..."):
                    q_wav = synthesize_speech(
                        text=qa["answer"],
                        language_code=lang_cfg["code"],
                        speaker=speaker,
                        pace=pace,
                        api_key=active_key or None,
                    )
                st.session_state.qa_history.append(
                    {"q": q_text.strip(), "a": qa["answer"], "hi": qa["hindi_backup"], "audio": q_wav}
                )
                st.session_state.q_draft = ""
                st.rerun()
            except SarvamError as exc:
                st.error(str(exc))

    for turn in reversed(st.session_state.qa_history):
        st.markdown(f"**You asked:** {turn['q']}")
        st.markdown(f'<div class="gs-answer-card">{html.escape(turn["a"])}</div>', unsafe_allow_html=True)
        st.audio(turn["audio"], format="audio/wav")
        if lang_cfg["dialect"] == "mewari" and turn.get("hi"):
            st.caption(f"Hindi: {turn['hi']}")

st.divider()
st.caption("Made with ❤️ for our grandparents · Powered by Sarvam AI (open the left sidebar `>` for language, text size & API key setup).")
