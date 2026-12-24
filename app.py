"""GharSaathi — Reading confusing papers aloud for grandparents in Mewari & Indian languages.

Track 6: Call Family More · Sarvam Year-End Hackathon 2026
"""

from __future__ import annotations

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
    "💊 Sample Prescription": (
        "Dr. A. Mehta Clinic, Udaipur | Date: 24 Dec 2026\n"
        "Rx:\n"
        "1. Tab. Telma 40mg — 1 tablet every morning after breakfast (for Blood Pressure).\n"
        "2. Tab. Pan-D — 1 capsule daily before breakfast for 14 days.\n"
        "3. Tab. Dolo 650mg — 1 tablet ONLY if fever crosses 100°F (after food).\n"
        "Advice: Drink plenty of water, avoid extra salt. Follow-up visit on 7 Jan 2027 "
        "with your morning BP readings."
    ),
    "💡 Sample Electricity Bill": (
        "AVVNL Udaipur — Electricity Bill Statement\n"
        "Consumer Name: Rameshwar Ji | Bill Month: Dec 2026\n"
        "Units Consumed: 184 kWh\n"
        "Current Bill Amount: Rs. 1,420\n"
        "Last Date Without Penalty: 05 Jan 2027\n"
        "Amount After Due Date: Rs. 1,495 (Late fee Rs. 75)\n"
        "Note: Previous bill paid on time. Zero arrears."
    ),
    "🏦 Sample Bank / Pension SMS": (
        "Dear Customer, your Life Certificate (Jeevan Pramaan) for Pension A/c XX4821 "
        "is due for annual submission before 31 Jan 2027. Kindly visit your nearest "
        "branch with Aadhaar & PPO number, or submit online via Jeevan Pramaan app, "
        "to ensure uninterrupted monthly pension credit. Never share your OTP with anyone."
    ),
    "🚨 Sample Fake KYC Scam SMS": (
        "URGENT!! Your SBI Bank account XX4821 will be BLOCKED within 2 hours because "
        "PAN KYC is expired. Click immediately: http://sbi-kyc-verify-now.xyz and enter "
        "your OTP + ATM PIN to avoid penalty Rs 5000. Call officer on 98XXXXXX12 now."
    ),
}

st.set_page_config(
    page_title="GharSaathi — For Our Grandparents",
    page_icon="🏡",
    layout="centered",
)

st.markdown(
    """
    <style>
    .gs-hero {
        background: linear-gradient(135deg, #4a1d1f 0%, #7c2d12 55%, #b45309 100%);
        padding: 1.5rem 1.75rem;
        border-radius: 18px;
        color: #fffaf0;
        margin-bottom: 1.25rem;
        border: 1px solid rgba(255, 255, 255, 0.16);
    }
    .gs-hero h1 {
        margin: 0;
        font-size: 2.1rem;
        font-weight: 800;
        letter-spacing: -0.02em;
    }
    .gs-hero p {
        margin: 0.45rem 0 0 0;
        font-size: 1.08rem;
        opacity: 0.94;
    }
    .gs-pills {
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
        margin-top: 0.8rem;
    }
    .gs-pill {
        display: inline-block;
        padding: 0.22rem 0.65rem;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 600;
        background: rgba(255, 255, 255, 0.18);
        color: #fffaf0;
    }
    .gs-big-card {
        background: rgba(245, 158, 11, 0.10);
        border: 2px solid rgba(217, 119, 6, 0.40);
        border-radius: 16px;
        padding: 1.25rem 1.4rem;
        margin: 0.8rem 0 1rem 0;
        font-size: 1.18rem;
        line-height: 1.6;
    }
    .gs-headline {
        font-size: 1.4rem;
        font-weight: 800;
        margin-bottom: 0.6rem;
    }
    .gs-point {
        font-size: 1.15rem;
        line-height: 1.55;
        margin: 0.45rem 0;
    }
    .gs-badge {
        display: inline-block;
        padding: 0.18rem 0.65rem;
        border-radius: 999px;
        background: rgba(217, 119, 6, 0.22);
        font-size: 0.82rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
    }
    .gs-answer-box {
        background: rgba(16, 185, 129, 0.12);
        border-left: 5px solid #10b981;
        border-radius: 12px;
        padding: 1rem 1.2rem;
        font-size: 1.14rem;
        line-height: 1.6;
        margin: 0.7rem 0;
    }
    </style>
    <div class="gs-hero">
        <h1>🏡 GharSaathi</h1>
        <p>Snap any confusing prescription, bill, or bank letter — hear it explained warmly in <strong>Mewari</strong> or your mother tongue, and keep family in the loop.</p>
        <div class="gs-pills">
            <span class="gs-pill">Document AI</span>
            <span class="gs-pill">Sarvam Prism · Scam Shield</span>
            <span class="gs-pill">Mayura Translate</span>
            <span class="gs-pill">Sarvam 105B</span>
            <span class="gs-pill">Bulbul v3 TTS</span>
            <span class="gs-pill">Saaras v4 STT</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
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


init_state()

with st.sidebar:
    st.subheader("⚙️ Family Setup")
    env_key = os.getenv("SARVAM_API_KEY", "").strip()
    has_env_key = bool(env_key and env_key != "your_sarvam_api_key_here")
    api_key_input = st.text_input(
        "Sarvam API Key",
        value="",
        type="password",
        placeholder="Using .env key" if has_env_key else "sk_...",
        help="Get your key from https://indus.sarvam.ai/key-management",
    )
    active_key = api_key_input.strip() or (env_key if has_env_key else "")
    st.caption("✅ API key ready" if active_key else "⚠️ Add your key above or in `.env`")

    language_label = st.selectbox("Language for grandparents", list(LANGUAGES.keys()), index=0)
    lang_cfg = LANGUAGES[language_label]

    if lang_cfg["dialect"] == "mewari":
        st.info(
            "**Mewari mode (experimental):** Sarvam Translate & Bulbul don't have a native "
            "`mewari` code yet, so GharSaathi translates to **Hindi** with Mayura, adapts it to "
            "**Mewari (Devanagari)** via Sarvam 105B, and reads it aloud slowly with Bulbul `hi-IN`."
        )

    speaker = st.selectbox("Voice (Bulbul v3)", TTS_SPEAKERS, index=0)
    pace = st.slider("Speaking speed (slower is easier)", min_value=0.70, max_value=1.10, value=0.85, step=0.05)

    st.divider()
    st.markdown("**Try a sample paper (1 click)**")
    for label, text in SAMPLE_DOCS.items():
        if st.button(label, key=f"sample_{label}", use_container_width=True):
            st.session_state.doc_text = text
            st.session_state.result = None
            st.session_state.safety = None
            st.session_state.summary_audio = None
            st.session_state.qa_history = []
            st.session_state.q_draft = ""
            st.rerun()

# Step 1: Upload photo/PDF OR paste text
st.markdown("### 1. Share the confusing paper")
uploaded = st.file_uploader(
    "Upload a PDF or clear photo (prescription, electricity bill, bank letter)",
    type=["pdf", "png", "jpg", "jpeg"],
)

if uploaded is not None:
    if st.button("📖 Read text from file (Document AI)", use_container_width=True):
        with st.spinner("Reading document with Sarvam Vision (Document AI)..."):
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
                st.success("Read the paper! Now click **Explain & Read Aloud** below.")
            except SarvamError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Unexpected error reading file: {exc}")

doc_text = st.text_area(
    "Or paste / edit the text here",
    value=st.session_state.doc_text,
    height=150,
    placeholder="Paste a prescription, bill, SMS, or pick a sample paper from the left sidebar...",
)
st.session_state.doc_text = doc_text

explain_clicked = st.button("🔊 Explain in Simple Words & Read Aloud", type="primary", use_container_width=True)

if explain_clicked:
    if not doc_text.strip():
        st.warning("Upload a document, pick a sample paper, or paste some text first.")
    else:
        try:
            with st.spinner("Step 1/4 · Checking scam & urgency risk with Sarvam Prism..."):
                try:
                    safety = assess_safety_and_urgency(doc_text, api_key=active_key or None)
                except SarvamError:
                    safety = None
            with st.spinner(f"Step 2/4 · Translating with Mayura ({lang_cfg['code']})..."):
                translated = translate_text(
                    doc_text,
                    target_language_code=lang_cfg["code"],
                    source_language_code="auto",
                    api_key=active_key or None,
                )
            with st.spinner(f"Step 3/4 · Simplifying into {language_label} with Sarvam 105B..."):
                result = explain_document_for_grandparents(
                    original_text=doc_text,
                    translated_text=translated,
                    language_label=language_label,
                    api_key=active_key or None,
                )
            with st.spinner("Step 4/4 · Recording warm voice note with Bulbul v3..."):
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
            st.error(f"Unexpected error: {exc}")

# Step 2: Large-print explanation + slow audio playback + WhatsApp family share
if st.session_state.result:
    res: dict[str, Any] = st.session_state.result
    st.divider()
    st.markdown("### 2. Easy Explanation (Large Print)")

    # Sarvam Prism Scam & Urgency Shield
    safety = st.session_state.get("safety")
    if safety:
        scam_pct = round(safety["scam_prob"] * 100)
        family_pct = round(safety["alert_family_prob"] * 100)
        urgency_labels = {
            "no_rush": "🟢 No rush",
            "this_week": "🟡 Action this week",
            "urgent_today": "🔴 Urgent today",
        }
        urgency_badge = urgency_labels.get(safety["urgency"], safety["urgency"])
        if safety["scam_prob"] >= 0.5:
            st.error(
                f"🚨 **SCAM WARNING ({scam_pct}% likelihood — Sarvam Prism):** "
                "Do **NOT** click any link or share your OTP/PIN. Check with your family first!"
            )
        m1, m2, m3 = st.columns(3)
        m1.metric("Scam risk", f"{scam_pct}%")
        m2.metric("Urgency", urgency_badge)
        m3.metric("Share with family", f"{family_pct}%")

    if st.session_state.summary_audio:
        st.caption("▶️ Tap play to listen slowly:")
        st.audio(st.session_state.summary_audio, format="audio/wav")

    points_html = "".join(f'<div class="gs-point">• {p}</div>' for p in res["simple_points"])
    st.markdown(
        f"""
        <div class="gs-big-card">
            <span class="gs-badge">{res['doc_type']}</span>
            <div class="gs-headline">{res['headline']}</div>
            {points_html}
        </div>
        """,
        unsafe_allow_html=True,
    )

    if res["important_dates_or_amounts"]:
        st.markdown("**📅 Important dates, doses & amounts**")
        for item in res["important_dates_or_amounts"]:
            st.markdown(f"- **{item}**")

    if res.get("safety_note"):
        st.warning(f"💛 {res['safety_note']}")

    if lang_cfg["dialect"] == "mewari" and res.get("hindi_backup"):
        with st.expander("See Hindi version (for easy double-checking)"):
            st.write(res["hindi_backup"])

    expand_wa = bool(
        safety and (safety["scam_prob"] >= 0.5 or safety["alert_family_prob"] >= 0.6)
    )
    with st.expander("👨‍👩‍👧 Share summary with family on WhatsApp", expanded=expand_wa):
        wa_text = res.get("family_whatsapp_summary") or res.get("headline", "")
        st.text_area("Family summary", value=wa_text, height=100, label_visibility="collapsed")
        wa_url = f"https://wa.me/?text={quote(wa_text)}"
        st.link_button("📲 Open in WhatsApp", wa_url, use_container_width=True)

    # Step 3: Voice Q&A with Saaras v4
    st.divider()
    st.markdown("### 3. Ask a Question About This Paper")
    st.caption("Tap the mic and ask in your own voice (e.g., *'Yeh dawai kab leni hai?'* or *'Last date kya hai?'*).")

    q_audio = st.audio_input("Record your question", key="grandparent_mic")
    if q_audio is not None:
        q_bytes = q_audio.getvalue()
        sig = (len(q_bytes), hash(q_bytes[:2048]))
        if sig != st.session_state.last_q_audio_sig:
            with st.spinner("Listening with Saaras v4..."):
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
                        st.success(f"Heard: **{heard}**")
                    else:
                        st.warning("Couldn't catch that clearly—please try speaking again.")
                except SarvamError as exc:
                    st.error(str(exc))

    q_text = st.text_input(
        "Your question",
        value=st.session_state.q_draft,
        placeholder="e.g., When should I take this medicine?",
        label_visibility="collapsed",
    )
    st.session_state.q_draft = q_text

    if st.button("💬 Get Answer & Read Aloud", use_container_width=True):
        if not q_text.strip():
            st.warning("Record or type a question first.")
        else:
            try:
                with st.spinner("Thinking with Sarvam 105B..."):
                    qa = answer_followup_question(
                        original_text=doc_text,
                        question=q_text,
                        language_label=language_label,
                        api_key=active_key or None,
                    )
                with st.spinner("Speaking answer with Bulbul v3..."):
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

    for idx, turn in enumerate(reversed(st.session_state.qa_history), start=1):
        st.markdown(f"**Question:** {turn['q']}")
        st.markdown(f'<div class="gs-answer-box">{turn["a"]}</div>', unsafe_allow_html=True)
        st.audio(turn["audio"], format="audio/wav")
        if lang_cfg["dialect"] == "mewari" and turn.get("hi"):
            st.caption(f"Hindi: {turn['hi']}")
