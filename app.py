"""GharSaathi: Reading confusing papers aloud for grandparents in Mewari and Indian languages.

Track 6: Call Family More | Sarvam Year-End Hackathon 2026
"""

from __future__ import annotations

import base64
import hmac
import html
import importlib
import json
import os
import re
import time
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import quote

import streamlit as st
import streamlit.components.v1 as components
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

import bridge
import family_notebook
import memories
import help_me
import story
import sarvam_client
import scrapbook as sb
import ui_helpers

# Guard against stale module caches during Streamlit Cloud hot reloads
if not hasattr(sarvam_client, "place_voice_agent_call"):
    sarvam_client = importlib.reload(sarvam_client)
if not hasattr(ui_helpers, "clean_backup"):
    ui_helpers = importlib.reload(ui_helpers)
if not hasattr(sb, "home_welcome_html"):
    sb = importlib.reload(sb)

CALL_CADENCES = family_notebook.CALL_CADENCES
EVENT_TYPES = family_notebook.EVENT_TYPES
MONTH_NAMES = family_notebook.MONTH_NAMES
build_ics_calendar = family_notebook.build_ics_calendar
build_printable_summary_html = family_notebook.build_printable_summary_html
call_reminder_status = family_notebook.call_reminder_status
days_until_annual_event = family_notebook.days_until_annual_event
upcoming_highlights = family_notebook.upcoming_highlights

LANGUAGES = sarvam_client.LANGUAGES
TOKEN_FACTORY_MODELS = sarvam_client.TOKEN_FACTORY_MODELS
TTS_SPEAKERS = sarvam_client.TTS_SPEAKERS
SarvamError = sarvam_client.SarvamError
answer_followup_question = sarvam_client.answer_followup_question
assess_safety_and_urgency = sarvam_client.assess_safety_and_urgency
build_cowork_agent_spec = sarvam_client.build_cowork_agent_spec
build_cowork_task_brief = sarvam_client.build_cowork_task_brief
place_voice_agent_call = sarvam_client.place_voice_agent_call
create_cloned_voice = sarvam_client.create_cloned_voice
dictate_message = sarvam_client.dictate_message
explain_document_for_grandparents = sarvam_client.explain_document_for_grandparents
extract_keyterms = sarvam_client.extract_keyterms
help_with_anything = sarvam_client.help_with_anything
list_cloned_voices = sarvam_client.list_cloned_voices
list_voice_agent_deployments = sarvam_client.list_voice_agent_deployments
parse_document = sarvam_client.parse_document
synthesize_speech = sarvam_client.synthesize_speech
synthesize_with_cloned_voice = sarvam_client.synthesize_with_cloned_voice
transcribe_audio = sarvam_client.transcribe_audio
translate_text = sarvam_client.translate_text

load_dotenv()

SAMPLE_DOCS = ui_helpers.SAMPLE_DOCS
TEXT_SIZES = ui_helpers.TEXT_SIZES
audio_signature = ui_helpers.audio_signature
clean_backup = ui_helpers.clean_backup
looks_like_scam = ui_helpers.looks_like_scam
build_spoken_text = ui_helpers.build_spoken_text
build_theme_css = ui_helpers.build_theme_css
format_tel_href = ui_helpers.format_tel_href
normalize_phone_digits = ui_helpers.normalize_phone_digits
qa_hint_for_language = ui_helpers.qa_hint_for_language

CONTACTS_FILE = Path(__file__).parent / "family_contacts.json"
PERSIST_LOCAL_CONTACTS = os.getenv("GHARSAATHI_LOCAL_CONTACTS", "") == "1"


def load_contacts() -> list[dict[str, str]]:
    """Load saved contacts only when local disk persistence is explicitly opted in.

    On public hosted apps (e.g., Streamlit Cloud), contacts stay strictly in the
    visitor's own browser session so phone numbers are never shared across users.
    """
    if not PERSIST_LOCAL_CONTACTS or not CONTACTS_FILE.exists():
        return []
    try:
        data = json.loads(CONTACTS_FILE.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [
                {
                    "name": str(c.get("name", "")).strip(),
                    "phone": str(c.get("phone", "")).strip(),
                    "relationship": str(c.get("relationship") or "").strip(),
                    "nickname": str(c.get("nickname") or "").strip(),
                    "memory_note": str(c.get("memory_note", "")).strip(),
                    "cadence": str(c.get("cadence") or "No reminder"),
                    "last_called": str(c.get("last_called") or "").strip(),
                }
                for c in data
                if str(c.get("name", "")).strip()
            ][:20]
    except (OSError, ValueError):
        pass
    return []


def confirm_remove(key: str) -> bool:
    with st.popover("🗑️"):
        return st.button("Yes, remove", key=key)


def save_contacts(contacts: list[dict[str, str]]) -> None:
    """Persist family contacts to local disk only when explicitly opted in."""
    if not PERSIST_LOCAL_CONTACTS:
        return
    try:
        CONTACTS_FILE.write_text(json.dumps(contacts, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass

st.set_page_config(
    page_title="GharSaathi: Your Paper & Voice Helper",
    page_icon="🏡",
    layout="centered",
    initial_sidebar_state="collapsed",
)


def init_state() -> None:
    st.session_state.setdefault("mode", "home")
    st.session_state.setdefault("language_label", list(LANGUAGES.keys())[0])
    st.session_state.setdefault("model_label", list(TOKEN_FACTORY_MODELS.keys())[0])
    st.session_state.setdefault("family_voice_id", "")
    st.session_state.setdefault("family_voice_name", "")
    st.session_state.setdefault("saved_voices", [])
    st.session_state.setdefault("doc_text", "")
    st.session_state.setdefault("other_help_text", "")
    st.session_state.setdefault("last_other_audio_sig", None)
    st.session_state.setdefault("letter_result", None)
    st.session_state.setdefault("last_letter_audio_sig", None)
    st.session_state.setdefault("translated_text", "")
    st.session_state.setdefault("result", None)
    st.session_state.setdefault("safety", None)
    st.session_state.setdefault("summary_audio", None)
    st.session_state.setdefault("voice_notice", "")
    st.session_state.setdefault("qa_history", [])
    st.session_state.setdefault("last_q_audio_sig", None)
    st.session_state.setdefault("q_draft", "")
    st.session_state.setdefault("family_contacts", load_contacts())
    st.session_state.setdefault("family_events", [])
    st.session_state.setdefault("wish_result", None)
    st.session_state.setdefault("wish_audio", None)
    st.session_state.setdefault("model_compare", None)
    st.session_state.setdefault("memories", [])
    st.session_state.setdefault("open_memory_idx", None)
    st.session_state.setdefault("family_bg", "")
    st.session_state.setdefault("memory_story", "")
    st.session_state.setdefault("memory_audio", {})
    st.session_state.setdefault("last_memory_audio_sig", None)


def reset_all() -> None:
    st.session_state.mode = "paper"
    st.session_state.doc_text = ""
    st.session_state.other_help_text = ""
    st.session_state.last_other_audio_sig = None
    st.session_state.letter_result = None
    st.session_state.last_letter_audio_sig = None
    st.session_state.translated_text = ""
    st.session_state.result = None
    st.session_state.safety = None
    st.session_state.summary_audio = None
    st.session_state.voice_notice = ""
    st.session_state.qa_history = []
    st.session_state.last_q_audio_sig = None
    st.session_state.q_draft = ""
    st.session_state.wish_result = None
    st.session_state.wish_audio = None
    st.session_state.model_compare = None


def get_configured_secret(name: str, placeholder: str = "") -> str:
    """Read a secret from environment (.env) or Streamlit Cloud secrets."""
    val = os.getenv(name, "").strip()
    if val and val != placeholder:
        return val
    try:
        secret_val = str(st.secrets.get(name, "")).strip()
        if secret_val and secret_val != placeholder:
            return secret_val
    except Exception:
        pass
    return ""


def get_configured_api_key() -> str:
    """Read SARVAM_API_KEY from environment (.env) or Streamlit Cloud secrets."""
    return get_configured_secret("SARVAM_API_KEY", placeholder="your_sarvam_api_key_here")


init_state()

# Sidebar holds family / technical setup so the main screen stays calm and simple
with st.sidebar:
    st.subheader("⚙️ Family Setup")
    env_key = get_configured_api_key()
    has_env_key = bool(env_key)
    api_key_input = st.text_input(
        "Sarvam API Key",
        value="",
        type="password",
        placeholder="Using server key" if has_env_key else "Paste sk_... key here",
        help="Get your key from https://indus.sarvam.ai/key-management",
    )
    active_key = api_key_input.strip() or (env_key if has_env_key else "")
    if active_key:
        st.markdown(
            '<div style="background:#dcfce7;color:#166534;border:1.5px solid #22c55e;'
            'border-radius:10px;padding:0.42rem 0.7rem;font-weight:700;font-size:0.95rem;'
            'margin-top:0.2rem;">✅ Ready to use</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div style="background:#fef3c7;color:#92400e;border:1.5px solid #f59e0b;'
            'border-radius:10px;padding:0.42rem 0.7rem;font-weight:700;font-size:0.95rem;'
            'margin-top:0.2rem;">⚠️ Ask family to add the API key above or in Secrets/.env</div>',
            unsafe_allow_html=True,
        )

    st.divider()
    language_label = st.session_state.language_label
    lang_cfg = LANGUAGES[language_label]

    model_keys = list(TOKEN_FACTORY_MODELS.keys())
    if st.session_state.model_label not in model_keys:
        st.session_state.model_label = model_keys[0]
    model_label = st.selectbox(
        "Explanation style",
        model_keys,
        index=model_keys.index(st.session_state.model_label),
        help=(
            "Pick which helper writes your explanation. Leave on the first option for "
            "the most natural Indian-language wording, or try another style to compare."
        ),
    )
    st.caption(TOKEN_FACTORY_MODELS[model_label].get("description", ""))
    st.session_state.model_label = model_label
    speaker = st.selectbox("Default voice (Bulbul)", TTS_SPEAKERS, index=0)
    pace = st.slider(
        "Speaking speed (left = slower)",
        min_value=0.70,
        max_value=1.05,
        value=0.85,
        step=0.05,
    )

    st.divider()
    with st.expander("🎙️ Family Voice (Content Studio)"):
        st.caption("Clone a child or grandchild's voice once so elders hear familiar comfort.")
        voice_name_in = st.text_input("Family member name", placeholder="e.g., Anusha")
        voice_clip = st.audio_input("Record 10 to 15 sec sample", key="clone_voice_mic")
        voice_consent = st.checkbox("This person agreed to have their voice copied")
        if st.button("✨ Save Family Voice", width="stretch"):
            if not voice_consent:
                st.warning("Please ask the person first, then tick the box.")
            elif not active_key:
                st.warning("Add your Sarvam API key first.")
            elif not voice_name_in.strip():
                st.warning("Enter a family member name.")
            elif voice_clip is None:
                st.warning("Record a short 10 to 15 second clip first.")
            else:
                with st.spinner("Creating family voice..."):
                    try:
                        created = create_cloned_voice(
                            audio_bytes=voice_clip.getvalue(),
                            name=voice_name_in.strip(),
                            language_code=lang_cfg["code"],
                            filename=voice_clip.name or "family_voice.wav",
                            mime_type=voice_clip.type or "audio/wav",
                            api_key=active_key,
                        )
                        st.session_state.family_voice_id = created["voice_id"]
                        st.session_state.family_voice_name = created["name"]
                        existing_ids = {v.get("voice_id") for v in st.session_state.saved_voices}
                        if created["voice_id"] not in existing_ids:
                            st.session_state.saved_voices.append(created)
                        st.success(f"Saved and selected voice: {created['name']}!")
                        st.rerun()
                    except SarvamError as exc:
                        st.error(str(exc))

        # The server key's voice library is shared, so public visitors must not list it.
        can_list = bool(api_key_input.strip()) or PERSIST_LOCAL_CONTACTS
        if can_list and st.button("🔄 Load Saved Voices", width="stretch"):
            if not active_key:
                st.warning("Add your Sarvam API key first.")
            else:
                try:
                    st.session_state.saved_voices = list_cloned_voices(api_key=active_key)
                    if not st.session_state.saved_voices:
                        st.info("No saved family voices yet.")
                except SarvamError as exc:
                    st.error(str(exc))

        if st.session_state.saved_voices:
            voice_options = {"Default Bulbul voice": ""}
            for v in st.session_state.saved_voices:
                vid = v.get("voice_id", "")
                if vid:
                    voice_options[f"{v.get('name') or vid} (Family)"] = vid
            option_labels = list(voice_options.keys())
            option_ids = list(voice_options.values())
            current_idx = (
                option_ids.index(st.session_state.family_voice_id)
                if st.session_state.family_voice_id in option_ids
                else 0
            )
            chosen_voice_label = st.selectbox(
                "Active playback voice",
                option_labels,
                index=current_idx,
            )
            st.session_state.family_voice_id = voice_options[chosen_voice_label]
            st.session_state.family_voice_name = (
                chosen_voice_label if st.session_state.family_voice_id else ""
            )
        elif st.session_state.family_voice_id:
            st.caption(f"Active: **{st.session_state.family_voice_name}**")
            if st.button("Use default Bulbul voice", width="stretch"):
                st.session_state.family_voice_id = ""
                st.session_state.family_voice_name = ""
                st.rerun()

    if lang_cfg["dialect"] == "mewari":
        active_voice_note = st.session_state.family_voice_name or f"Bulbul ({speaker}) hi-IN"
        st.info(
            f"Mewari mode (experimental): uses Hindi translation via Mayura, "
            f"adapts wording to Mewari (Devanagari) with few-shot examples via {model_label}, "
            f"and reads aloud slowly with {active_voice_note}."
        )

    contacts: list[dict[str, str]] = st.session_state.family_contacts
    with st.expander("👨‍👩‍👧 Trusted Family Contacts"):
        if PERSIST_LOCAL_CONTACTS:
            st.caption("Saved only on this device (never uploaded to GitHub).")
        else:
            st.caption("Private to this browser session only (never shared with other visitors or uploaded to GitHub).")
        if contacts:
            for i, contact in enumerate(list(contacts)):
                c_name, c_del = st.columns([3, 1])
                with c_name:
                    st.write(f"**{contact['name']}** ({contact['phone']})")
                with c_del:
                    if confirm_remove(f"del_contact_{i}"):
                        contacts.pop(i)
                        save_contacts(contacts)
                        st.rerun()

        if len(contacts) < 4:
            with st.form("add_contact_form", clear_on_submit=True):
                new_name = st.text_input("Name", placeholder="e.g., Anusha")
                new_phone = st.text_input("Phone", placeholder="e.g., 9876543210")
                if st.form_submit_button("Save Contact", width="stretch"):
                    if new_name.strip() and len(re.sub(r"\D", "", new_phone)) >= 10:
                        contacts.append(
                            {
                                "name": new_name.strip(),
                                "phone": new_phone.strip(),
                                "memory_note": "",
                                "cadence": "No reminder",
                                "last_called": "",
                            }
                        )
                        save_contacts(contacts)
                        st.success(f"Saved {new_name.strip()}!")
                        st.rerun()
                    else:
                        st.warning("Enter a name and a valid phone number.")
        st.caption("Tip: Tap **🎂 Birthdays & Calls** on the main screen for memory notes, call schedules, and phone calendar reminders.")

    st.divider()
    with st.expander("☎️ Voice Agent (Samvaad)"):
        st.caption("Connect your Sarvam Samvaad workspace to view deployed phone-call agents.")
        org_id_in = st.text_input("Org ID", value=get_configured_secret("SARVAM_ORG_ID"), placeholder="org_...")
        ws_id_in = st.text_input("Workspace ID", value=get_configured_secret("SARVAM_WORKSPACE_ID"), placeholder="ws_...")
        if st.button("Check Deployed Voice Agents", width="stretch"):
            try:
                agents = list_voice_agent_deployments(org_id_in, ws_id_in, api_key=active_key or None)
                if agents:
                    st.success(f"Found {len(agents)} deployment(s)!")
                    for agent in agents[:5]:
                        st.write(f"- {agent.get('name') or agent.get('id') or agent}")
                else:
                    st.info("No Voice Agent deployments found in this workspace yet.")
            except SarvamError as exc:
                st.error(str(exc))
        st.caption("Ready phone-agent prompt: `integrations/voice_agent_prompt.md`.")

    with st.expander("🤝 Daily Reminder Agent (Cowork)"):
        st.caption("Make a daily reminder task for Sarvam Cowork (`indus.sarvam.ai/indus`).")
        last_note = ""
        if st.session_state.get("result"):
            last_note = st.session_state.result.get("family_whatsapp_summary", "")
        cowork_spec = build_cowork_agent_spec(
            language_label=language_label,
            contacts=contacts,
            last_summary=last_note,
        )
        st.download_button(
            "📥 Download task brief for Cowork",
            data=build_cowork_task_brief(cowork_spec),
            file_name="gharsaathi_cowork_task.md",
            mime="text/markdown",
            width="stretch",
        )
        st.caption("Open Sarvam Cowork and paste or attach this file.")
        st.caption("Skill guide: `integrations/cowork_skill.md`.")

    st.divider()
    st.caption(
        "Powered by Sarvam AI (11 of 11): Document AI, Sarvam Prism, Mayura Translate, "
        "Sarvam 105B, Token Factory, Saaras v4, Dictate v1, Bulbul v3, Content Studio, "
        "Voice Agents (Samvaad), and Cowork."
    )

saved = st.session_state.pop("saved_prefs", {})
if saved.get("size") in TEXT_SIZES:
    st.session_state.text_size = saved["size"]
if saved.get("language") in LANGUAGES:
    st.session_state.language_label = st.session_state.main_language_picker = saved["language"]
st.session_state.setdefault("text_size", list(TEXT_SIZES)[1])
# Developer and family settings stay out of a grandparent's way. Open them with ?setup=1
SETUP = st.query_params.get("setup") == "1"
if not SETUP:
    st.markdown(
        '<style>[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],'
        '[data-testid="stExpandSidebarButton"]{display:none !important;}</style>',
        unsafe_allow_html=True,
    )
text_size_label = st.radio("Text size · अक्षर", list(TEXT_SIZES), key="text_size", horizontal=True)
sizes = TEXT_SIZES[text_size_label]

# Scrapbook design system CSS (high-contrast inks, vintage paper textures, large touch targets)
st.markdown(
    build_theme_css(sizes)
    + sb.hero_html(
        language_label.split(" ")[0],
        "Show any confusing paper, send voice postcards, keep family memories, and hear warm answers in",
    ),
    unsafe_allow_html=True,
)

# Quick controls strip right on the main screen (1-tap language switch + reset)
if st.session_state.family_bg:
    st.markdown(
        "<style>.stApp{background:linear-gradient(rgba(255,250,240,.84),rgba(255,250,240,.84)),"
        f"url(data:image/jpeg;base64,{st.session_state.family_bg}) center/cover fixed !important;}}"
        '[data-testid="stHeader"]{background:transparent;}</style>',
        unsafe_allow_html=True,
    )

st.session_state.setdefault("main_language_picker", st.session_state.language_label)
lang_col, reset_col = st.columns([2.2, 1], vertical_alignment="bottom")
with lang_col:
    selected_lang = st.selectbox(
        "Speaking language · भाषा",
        list(LANGUAGES.keys()),
        key="main_language_picker",
    )
    if selected_lang != st.session_state.language_label:
        st.session_state.language_label = selected_lang
        st.rerun()
    language_label = st.session_state.language_label
    lang_cfg = LANGUAGES[language_label]
with reset_col:
    pass

def synthesize_audio_safe(
    text: str,
    language_code: str,
    speaker: str,
    pace: float,
    api_key: str | None,
) -> tuple[bytes | None, str]:
    """Use saved Content Studio family voice if chosen, falling back visibly to Bulbul v3."""
    if not text.strip():
        return None, ""
    notice = ""
    cloned_id = st.session_state.get("family_voice_id", "").strip()
    if cloned_id:
        cloned_name = st.session_state.get("family_voice_name") or "Family Voice"
        try:
            audio = synthesize_with_cloned_voice(
                text=text,
                voice_id=cloned_id,
                language_code=language_code,
                api_key=api_key,
            )
            return audio, ""
        except SarvamError as exc:
            notice = f"{cloned_name} could not speak ({exc}). Using default Bulbul voice instead."
    try:
        audio = synthesize_speech(
            text=text,
            language_code=language_code,
            speaker=speaker,
            pace=pace,
            api_key=api_key,
        )
        return audio, notice
    except SarvamError as exc:
        err_note = f"Voice playback is unavailable right now ({exc}). Please read the large-print card below."
        return None, f"{notice} {err_note}".strip() if notice else err_note


def tr(english: str, hindi: str, mewari: str) -> str:
    if lang_cfg["dialect"] == "mewari":
        return mewari
    return hindi if lang_cfg["code"] == "hi-IN" else english


# Family setup is remembered on this phone, so it is done only once
phone_memory = components.declare_component("phone_memory", path=str(Path(__file__).parent / "phone_memory"))


# Step 1: one clear menu, in the elder's own language
LABELS = {
    "en": ["What would you like to do?", "Read a Paper", "Ask for Help", "Voice Letter", "Our Memories", "Birthdays & Calls"],
    "hi": ["आप क्या करना चाहेंगे?", "कागज़ पढ़ें", "मदद पूछें", "आवाज़ वाली चिट्ठी", "हमारी यादें", "जन्मदिन और फ़ोन"],
    "mewari": ["थे कांई करणो चावो?", "कागद बांचो", "मदद पूछो", "बोल'र चिट्ठी", "आपणी यादां", "जलमदिन अर फोन"],
}


@st.cache_data(show_spinner=False)
def translated_labels(code: str, _key: str) -> list[str]:
    """Other languages: translate once with Mayura. Errors raise, so they are not cached."""
    return [translate_text(t, code, "en-IN", api_key=_key or None) for t in LABELS["en"]]


def menu_labels() -> list[str]:
    if lang_cfg["dialect"] == "mewari":
        return LABELS["mewari"]
    short = lang_cfg["code"][:2]
    if short in LABELS:
        return LABELS[short]
    try:
        return translated_labels(lang_cfg["code"], active_key)
    except SarvamError:
        return LABELS["en"]


def open_mode(mode: str) -> None:
    st.session_state.mode = mode
    st.session_state.result = None
    st.session_state.safety = None
    st.session_state.summary_audio = None
    st.session_state.letter_result = None
    st.session_state.qa_history = []


menu = [
    (tr("🏡 Home", "🏡 घर", "🏡 घर"), "home", "btn_home"),
    (tr("💌 Voice Bridge", "💌 आवाज़ का पुल", "💌 बोली रो पुल"), "letter", "btn_voice_letter"),
    (tr("🖼️ Our Memories", "🖼️ हमारी यादें", "🖼️ आपणी यादां"), "memories", "btn_memories"),
    (tr("🤝 Everyday Help", "🤝 रोज़ की मदद", "🤝 रोज री मदद"), "paper", "btn_paper"),
]
with st.container(key="menu"):
    menu_cols = st.columns(2) + st.columns(2)
for col, (label, mode, key) in zip(menu_cols, menu):
    with col:
        active = st.session_state.mode == mode or (mode == "paper" and st.session_state.mode == "other")
        st.button(label, key=key, type="primary" if active else "secondary", width="stretch",
                  on_click=open_mode, args=(mode,))


def speak(text: str, code: str = "") -> None:
    wav, msg = synthesize_audio_safe(text, code or lang_cfg["code"], speaker, pace, active_key or None)
    if wav:
        st.audio(wav, format="audio/wav")
    if msg:
        st.caption(msg)


if st.session_state.mode != "home":
    st.button(tr("⬅️ Back", "⬅️ वापस", "⬅️ पाछा"), key="back", width="stretch", on_click=open_mode, args=("home",))
HEADINGS = {
    "paper": (
        ("everyday help desk", "सुविधा मेज़", "रोज रो काम"),
        ("Show us your paper", "अपना कागज़ दिखाएँ", "आपणो कागद दिखावो"),
        ("Take a photo, upload a slip, or paste a message to hear it simply.", "फ़ोटो लें या कागज़ पेस्ट करें और आसान भाषा में सुनें।", "फोटू लो या कागद लिखो अर सोरी भाषा में सुणो।"),
    ),
    "other": (
        ("ask anything", "कुछ भी पूछें", "काईं भी पूछो"),
        ("Speak your question", "अपना सवाल बोलें", "आपणो सवाल बोलो"),
        ("No problem is too small. Speak or tap a quick starter below.", "कोई भी छोटा-बड़ा सवाल बोलकर पूछ सकते हैं।", "कोई भी सवाल बोल'र पूछ सको।"),
    ),
    "letter": (
        ("voice postcards", "आवाज़ पोस्टकार्ड", "बोली पोस्टकार्ड"),
        ("Send a message to your family", "अपनों को संदेश भेजें", "आपणा ने संदेसो भेजो"),
        ("Speak naturally and we turn it into a neat postcard for WhatsApp.", "बस बोलें, हम सुंदर संदेश तैयार कर देंगे।", "बस बोलो, म्हे सुंदर संदेसो त्यार कर देवांला।"),
    ),
    "memories": (
        ("our photo album", "हमारा एल्बम", "आपणो एल्बम"),
        ("Would you like to see an old photo?", "पुरानी फ़ोटो देखेंगे?", "जूनी फोटू देखोला?"),
        ("Tap any Polaroid to open the story, hear it aloud, or save a keepsake.", "किसी भी फ़ोटो को खोलकर कहानी पढ़ें और सुनें।", "कोई भी फोटू खोल'र वात सुणो।"),
    ),
}
if st.session_state.mode in HEADINGS:
    hk, hh, hhint = HEADINGS[st.session_state.mode]
    st.markdown(sb.chapter_banner_html(tr(*hk), tr(*hh), tr(*hhint)), unsafe_allow_html=True)
bridge.how_to(st.session_state.mode, tr, speak)
if st.session_state.mode == "home":
    bridge.guide(tr, speak)

if st.session_state.mode == "home":
    hour = datetime.now(timezone(timedelta(hours=5, minutes=30))).hour
    part = 0 if hour < 12 else 1 if hour < 17 else 2
    greeting_text = tr(
        ["Good morning", "Good afternoon", "Good evening"][part],
        ["सुप्रभात", "नमस्ते", "शुभ संध्या"][part],
        "राम राम सा",
    )
    people_now = st.session_state.family_contacts
    events_now = st.session_state.family_events
    upcoming_bday_count = len([h for h in upcoming_highlights(people_now, events_now) if h["kind"] == "event"])
    pending_msg_count = sum(bool(p.get("pending")) for p in people_now)
    waiting = sum(r["status"] != "done" for r in st.session_state.setdefault("requests", []))
    st.markdown(
        sb.home_welcome_html(
            greeting=greeting_text,
            greeting_icon=["🌅", "🌤️", "🪔"][part],
            called_week=family_notebook.people_called_this_week(people_now),
            total_people=len(people_now),
            waiting_reqs=waiting,
            upcoming_birthdays=upcoming_bday_count,
            pending_msgs=pending_msg_count,
            tr_corner=tr("our little family corner", "हमारा प्यारा परिवार कोना", "आपणो प्यारो परिवार कोनो"),
        ),
        unsafe_allow_html=True,
    )
    h_col1, h_col2 = st.columns(2)
    with h_col1:
        st.button(
            tr("📖 Today's story", "📖 आज की कहानी", "📖 आज री वात"),
            key="btn_story",
            width="stretch",
            on_click=open_mode,
            args=("story",),
        )
    with h_col2:
        st.button(
            tr("🙏 Help me do this", "🙏 काम में मदद करो", "🙏 काम में मदद करो"),
            key="btn_help_me",
            width="stretch",
            on_click=open_mode,
            args=("help_me",),
        )
    if waiting:
        st.markdown(
            sb.sticky_note_html(
                status_label=tr("A little reminder", "छोटा सा रिमाइंडर", "छोटो सो यादगार"),
                title=tr("Requests not finished", "अधूरे काम", "अधूरा काम") + f": {waiting}",
                tone="butter",
            ),
            unsafe_allow_html=True,
        )
    bridge.render_home(active_key or None, save_contacts, speak, tr, on_voice_shortcut=lambda: open_mode("letter"))
    st.markdown(sb.scrapbook_divider_html(tr("family calendar", "परिवार कैलेंडर", "परिवार कैलेंडर")), unsafe_allow_html=True)
    st.button(tr("🎂 Birthdays and reminders", "🎂 जन्मदिन और यादें", "🎂 जलमदिन अर यादगार"), key="btn_reminders", width="stretch", on_click=open_mode, args=("reminders",))

if st.session_state.mode == "help_me":
    st.session_state.setdefault("requests", [])
    help_me.render(active_key or None, get_configured_secret("SARVAM_COWORK_AGENT_ID"), tr, speak, lang_cfg["code"])

if st.session_state.mode == "story":
    story.render(active_key or None, tr, speak, lang_cfg["code"])

if st.session_state.mode in ("paper", "other"):
    a_col, b_col = st.columns(2)
    a_col.button("📄 Read a Paper", key="help_paper", width="stretch", on_click=open_mode, args=("paper",))
    b_col.button("💬 Ask for Help", key="btn_other_help", width="stretch", on_click=open_mode, args=("other",))

if st.session_state.mode == "paper":
    with st.expander("🧪 Try an example"):
        for label, text in SAMPLE_DOCS.items():
            if st.button(label, key=f"sample_{label}", width="stretch"):
                open_mode("paper")
                st.session_state.doc_text = text
                st.session_state.q_draft = ""
                st.rerun()

if st.session_state.mode == "memories":
    items: list[dict[str, str]] = st.session_state.memories
    open_idx = st.session_state.get("open_memory_idx")
    if open_idx is not None and 0 <= open_idx < len(items):
        m_open = items[open_idx]
        if st.button(tr("⬅️ Back to all photos", "⬅️ सभी फ़ोटो पर लौटें", "⬅️ सब फोटू पै पाछा"), key="close_mem_detail", width="stretch"):
            st.session_state.open_memory_idx = None
            st.rerun()
        st.markdown(sb.memory_detail_html(m_open), unsafe_allow_html=True)
        if m_open.get("audio"):
            st.markdown(sb.audio_banner_html(tr("Saved family voice recording", "सहेजी हुई आवाज़", "राख्योड़ी बोली")), unsafe_allow_html=True)
            st.audio(base64.b64decode(m_open["audio"]), format="audio/wav")
        if st.button(tr("🔊 Hear this memory", "🔊 यह याद सुनें", "🔊 आ याद सुणो"), key=f"hear_detail_{open_idx}", type="primary", width="stretch"):
            with st.spinner("Getting the story ready..."):
                wav, note = synthesize_audio_safe(
                    f"{m_open['title']}. {m_open['year']}. {m_open['story']}",
                    lang_cfg["code"], speaker, pace, active_key or None,
                )
            st.session_state.memory_audio = {"index": open_idx, "wav": wav, "note": note}
        played_d = st.session_state.memory_audio
        if played_d.get("index") == open_idx:
            if played_d.get("wav"):
                st.markdown(sb.audio_banner_html(tr("Listening to this memory", "यह याद सुन रहे हैं", "आ याद सुण रिया हां")), unsafe_allow_html=True)
                st.audio(played_d["wav"], format="audio/wav", autoplay=True)
            if played_d.get("note"):
                st.caption(played_d["note"])
        with st.popover("🗑️ Remove this memory"):
            if st.button("Yes, remove this memory", key=f"delmem_detail_{open_idx}"):
                items.pop(open_idx)
                st.session_state.open_memory_idx = None
                st.session_state.memory_audio = {}
                st.rerun()
    else:
        if not items:
            st.markdown(
                sb.sticky_note_html(
                    status_label=tr("Empty album page", "खाली पन्ना", "खाली पन्नो"),
                    title=tr("No memories yet", "अभी कोई याद नहीं है", "हाल कोई याद कोनी"),
                    message=tr("Ask someone in the family to add the first photo below.", "नीचे से परिवार की पहली फ़ोटो जोड़ें।", "नीचे सूं घर री पैली फोटू जोड़ो।"),
                    tone="peach",
                ),
                unsafe_allow_html=True,
            )

        query = st.text_input("🔎 Find a memory", placeholder="e.g., Diwali, wedding, Dadi's childhood") if items else ""
        shown = bridge.find(items, query, active_key or None) if query else items
        if query and not shown:
            st.info("No saved memory matches those words.")
        cols = st.columns(2)
        for i, m in enumerate(shown):
            real_idx = items.index(m)
            with cols[i % 2]:
                st.markdown(
                    sb.polaroid_html(
                        image_b64=m["image"],
                        title=m["title"],
                        year=m.get("year", ""),
                        story=m.get("story", ""),
                        tags=m.get("tags", ""),
                        index=i,
                        compact=True,
                    ),
                    unsafe_allow_html=True,
                )
                mc1, mc2 = st.columns(2)
                with mc1:
                    if st.button(tr("📖 Open", "📖 खोलें", "📖 खोलो"), key=f"openmem_{real_idx}", width="stretch"):
                        st.session_state.open_memory_idx = real_idx
                        st.rerun()
                with mc2:
                    if st.button(tr("🔊 Hear", "🔊 सुनें", "🔊 सुणो"), key=f"hear_{real_idx}", width="stretch"):
                        with st.spinner("Getting the story ready..."):
                            wav, note = synthesize_audio_safe(
                                f"{m['title']}. {m['year']}. {m['story']}",
                                lang_cfg["code"], speaker, pace, active_key or None,
                            )
                        st.session_state.memory_audio = {"index": real_idx, "wav": wav, "note": note}
                played = st.session_state.memory_audio
                if played.get("index") == real_idx:
                    if played.get("wav"):
                        st.audio(played["wav"], format="audio/wav", autoplay=True)
                    if played.get("note"):
                        st.caption(played["note"])
                with st.popover("🗑️ Remove"):
                    if st.button("Yes, remove this memory", key=f"delmem_{real_idx}"):
                        items.remove(m)
                        st.session_state.memory_audio = {}
                        st.rerun()

    with st.expander("➕ Add a photo or collage (for family members)", expanded=not items):
        photo = st.file_uploader("Photo or collage", type=["png", "jpg", "jpeg"], key="mem_photo")
        title = st.text_input("What is this memory?", placeholder="e.g., Dada and Dadi's wedding")
        year = st.text_input("Year (optional)", placeholder="e.g., 1972")
        spoken = st.audio_input("Tell the story by voice (optional)", key="mem_mic")
        if spoken is not None:
            sig = audio_signature(spoken.getvalue())
            if sig != st.session_state.last_memory_audio_sig:
                try:
                    with st.spinner("Writing down the story..."):
                        heard = dictate_message(
                            audio_bytes=spoken.getvalue(),
                            language_code=lang_cfg["code"],
                            api_key=active_key or None,
                        )
                    st.session_state.memory_story = heard["text"]
                    st.session_state.last_memory_audio_sig = sig
                except SarvamError as exc:
                    st.error(str(exc))
        story = st.text_area("The story", key="memory_story", max_chars=800)
        st.text_input("People and tags (optional)", key="mem_tags", placeholder="e.g., Dadi, Diwali")

        def add_memory() -> None:
            upload = st.session_state.get("mem_photo")
            if upload is None:
                st.session_state.memory_msg = "Please choose a photo first."
            elif len(st.session_state.memories) >= memories.MAX_MEMORIES:
                st.session_state.memory_msg = "The album is full."
            else:
                try:
                    st.session_state.memories.append(
                        {
                            "title": title.strip() or "A memory",
                            "year": year.strip(),
                            "story": st.session_state.memory_story.strip(),
                            "image": memories.shrink_photo(upload.getvalue()),
                            "tags": st.session_state.mem_tags.strip(),
                            "audio": base64.b64encode(spoken.getvalue()).decode() if spoken and len(spoken.getvalue()) < 2_000_000 else "",
                        }
                    )
                    st.session_state.memory_story = ""
                    st.session_state.memory_msg = ""
                except ValueError as exc:
                    st.session_state.memory_msg = str(exc)

        st.button("Add to our memories", type="primary", width="stretch", on_click=add_memory)
        if st.session_state.get("memory_msg"):
            st.warning(st.session_state.memory_msg)

    with st.expander("🏡 Family photo as background"):
        bg = st.file_uploader("Choose a family photo", type=["png", "jpg", "jpeg"], key="bg_photo")
        if bg is not None and st.button("Use this photo", width="stretch"):
            try:
                st.session_state.family_bg = memories.shrink_photo(bg.getvalue(), 1600)
                st.rerun()
            except ValueError as exc:
                st.warning(str(exc))
        if st.session_state.family_bg and st.button("Remove background", width="stretch"):
            st.session_state.family_bg = ""
            st.rerun()

    with st.expander("💾 Save or open the album"):
        st.caption("Photos stay only while this page is open. Save the album file to open it again later.")
        if items or st.session_state.family_bg:
            st.download_button(
                "Save album",
                data=memories.export_album(items, st.session_state.family_bg),
                file_name="gharsaathi_album.json",
                mime="application/json",
                width="stretch",
            )
        album = st.file_uploader("Open a saved album", type=["json"], key="album_file")
        if album is not None and st.button("Open this album", width="stretch"):
            try:
                loaded, bg_data = memories.load_album(album.getvalue().decode("utf-8"))
                st.session_state.memories = loaded
                st.session_state.family_bg = bg_data
                st.session_state.memory_audio = {}
                st.rerun()
            except (ValueError, UnicodeDecodeError) as exc:
                st.error(str(exc))
elif st.session_state.mode == "reminders":
    st.markdown(
        sb.chapter_banner_html(
            tr("family calendar notes", "परिवार कैलेंडर नोट", "परिवार कैलेंडर नोट"),
            tr("Family Reminders & Birthdays", "जन्मदिन और फ़ोन यादगार", "जलमदिन अर फोन यादगार"),
            tr(
                "Handwritten notes pinned to your family calendar. Remember every loved one, log birthdays, and save reminders to your phone.",
                "परिवार के जन्मदिन और ख़ास दिन सहेजें और समय पर फ़ोन करें।",
                "परिवार रा जलमदिन अर खास दिन राखो अर टेम पै फोन करो।",
            ),
        ),
        unsafe_allow_html=True,
    )

    tab_people, tab_dates, tab_backup = st.tabs(
        ["📞 People & Call Reminders", "🎂 Birthdays & Anniversaries", "📅 Calendar & Backup"]
    )

    with tab_people:
        with st.form("notebook_add_contact", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                nb_name = st.text_input("Name", placeholder="e.g., Meena Mausi")
                nb_rel = st.selectbox("Relationship", sb.RELATIONSHIPS, index=0)
            with c2:
                nb_phone = st.text_input("Phone number (optional)", placeholder="e.g., 9876543210")
                nb_nick = st.text_input("Sweet label (optional)", placeholder="e.g., My little sunshine")
            nb_note = st.text_input(
                "One-line note to remember them by",
                placeholder="e.g., Loves Udaipur chai, daughter just started college in Pune",
            )
            nb_cadence = st.selectbox("Remind me to call", list(CALL_CADENCES.keys()), index=1)
            if st.form_submit_button("➕ Save Person & Reminder", type="primary", width="stretch"):
                if nb_name.strip():
                    st.session_state.family_contacts.append(
                        {
                            "name": nb_name.strip(),
                            "phone": nb_phone.strip(),
                            "relationship": nb_rel,
                            "nickname": nb_nick.strip(),
                            "memory_note": nb_note.strip(),
                            "cadence": nb_cadence,
                            "last_called": "",
                        }
                    )
                    save_contacts(st.session_state.family_contacts)
                    st.success(f"Saved {nb_name.strip()}!")
                    st.rerun()
                else:
                    st.warning("Please enter a name.")

        nb_contacts: list[dict[str, str]] = st.session_state.family_contacts
        if not nb_contacts:
            st.markdown(
                sb.sticky_note_html(
                    status_label="Start your family notebook",
                    title="Add your first family member or friend above",
                    message="Keep a sweet note and get gentle reminders to call.",
                    tone="sage",
                ),
                unsafe_allow_html=True,
            )
        for idx, contact in enumerate(list(nb_contacts)):
            status = call_reminder_status(
                str(contact.get("cadence") or "No reminder"),
                contact.get("last_called"),
            )
            note_tone = "peach" if status["overdue"] else ("butter" if status["due_today"] else "sage")
            st.markdown(
                sb.contact_card_html(contact=contact, is_star=status["overdue"] or status["due_today"])
                + sb.sticky_note_html(
                    status_label=f"🔔 {status['label']}",
                    title=contact.get("cadence") or "No reminder",
                    tone=note_tone,
                    done=bool(contact.get("last_called") and not status["overdue"] and not status["due_today"]),
                ),
                unsafe_allow_html=True,
            )
            b_cols = st.columns(4)
            with b_cols[0]:
                if st.button("✅ Called today", key=f"called_{idx}", width="stretch"):
                    st.session_state.family_contacts[idx]["last_called"] = date.today().isoformat()
                    save_contacts(st.session_state.family_contacts)
                    st.rerun()
            with b_cols[1]:
                if contact.get("phone"):
                    st.link_button("📞 Call", format_tel_href(contact["phone"]), width="stretch")
            with b_cols[2]:
                if contact.get("phone"):
                    wa_hi = quote(f"Namaste {contact['name']}! Thinking of you today, would love to talk.")
                    st.link_button(
                        "📲 WhatsApp",
                        f"https://wa.me/{normalize_phone_digits(contact['phone'])}?text={wa_hi}",
                        width="stretch",
                    )
            with b_cols[3]:
                if confirm_remove(f"nb_del_{idx}"):
                    st.session_state.family_contacts.pop(idx)
                    save_contacts(st.session_state.family_contacts)
                    st.rerun()

    with tab_dates:
        with st.form("notebook_add_event", clear_on_submit=True):
            ec1, ec2 = st.columns(2)
            with ec1:
                ev_type = st.selectbox("Occasion", EVENT_TYPES)
                ev_month_name = st.selectbox("Month", MONTH_NAMES, index=date.today().month - 1)
            with ec2:
                ev_person = st.text_input("Person or couple name", placeholder="e.g., Rohan (Grandson)")
                ev_day = st.number_input("Day", min_value=1, max_value=31, value=date.today().day)
            ev_note = st.text_input("One-line memory / gift idea (optional)", placeholder="e.g., Loves mango cake")
            ev_phone = st.text_input("Phone number (optional)", placeholder="e.g., 9876543210")
            if st.form_submit_button("🎉 Save Special Date", width="stretch"):
                if ev_person.strip():
                    st.session_state.family_events.append(
                        {
                            "event_type": ev_type,
                            "person": ev_person.strip(),
                            "month": MONTH_NAMES.index(ev_month_name) + 1,
                            "day": int(ev_day),
                            "note": ev_note.strip(),
                            "phone": ev_phone.strip(),
                        }
                    )
                    st.success(f"Saved {ev_type} for {ev_person.strip()}!")
                    st.rerun()
                else:
                    st.warning("Please enter a name.")

        nb_events: list[dict[str, Any]] = st.session_state.family_events
        if not nb_events:
            st.info("Log birthdays and anniversaries above so you never forget to call and send blessings.")
        sorted_events = sorted(
            enumerate(nb_events),
            key=lambda pair: days_until_annual_event(int(pair[1]["month"]), int(pair[1]["day"])),
        )
        for idx, ev in sorted_events:
            days_left = days_until_annual_event(int(ev["month"]), int(ev["day"]))
            when = "🎉 TODAY!" if days_left == 0 else ("⏰ Tomorrow!" if days_left == 1 else f"In {days_left} days")
            month_str = MONTH_NAMES[int(ev["month"]) - 1]
            st.markdown(
                sb.birthday_note_html(
                    event_type=str(ev["event_type"]),
                    person=str(ev["person"]),
                    date_label=f"{month_str} {int(ev['day'])}",
                    when_label=when,
                    note=str(ev.get("note") or ""),
                    avatar_uri=bridge._match_avatar_for_person(str(ev["person"]), st.session_state.family_contacts),
                ),
                unsafe_allow_html=True,
            )
            ec_cols = st.columns(3)
            with ec_cols[0]:
                if st.button("✨ Write Warm Wish", key=f"wish_{idx}", width="stretch"):
                    wish_prompt = (
                        f"Write a short, warm, loving {ev['event_type']} wish for {ev['person']}."
                        + (f" Personal detail: {ev['note']}." if ev.get("note") else "")
                    )
                    with st.spinner(f"Writing warm wish in {language_label.split(' ')[0]}..."):
                        try:
                            wish = help_with_anything(
                                user_request=wish_prompt,
                                language_label=language_label,
                                model_label=model_label,
                                api_key=active_key or None,
                            )
                            wish_audio, _ = synthesize_audio_safe(
                                text=wish["spoken_summary"],
                                language_code=lang_cfg["code"],
                                speaker=speaker,
                                pace=pace,
                                api_key=active_key or None,
                            )
                            st.session_state.wish_result = {
                                "person": ev["person"],
                                "phone": ev.get("phone", ""),
                                "wish": wish,
                            }
                            st.session_state.wish_audio = wish_audio
                            st.rerun()
                        except SarvamError as exc:
                            st.error(str(exc))
            with ec_cols[1]:
                if ev.get("phone"):
                    st.link_button("📞 Call", format_tel_href(ev["phone"]), width="stretch")
            with ec_cols[2]:
                if confirm_remove(f"ev_del_{idx}"):
                    st.session_state.family_events.pop(idx)
                    st.rerun()

        if st.session_state.get("wish_result"):
            wr = st.session_state.wish_result
            wdata = wr["wish"]
            wish_msg = f"{wdata['headline']}\n" + "\n".join(wdata["simple_points"][:2])
            st.markdown(
                sb.postcard_html(
                    badge=f"Blessing for {wr['person']}",
                    headline=wdata["headline"],
                    body_text="\n".join(wdata["simple_points"]),
                    lang_tag=language_label.split(" ")[0],
                    stamp_label="WISH",
                    stamp_tint="#B85D43",
                ),
                unsafe_allow_html=True,
            )
            if st.session_state.get("wish_audio"):
                st.markdown(sb.audio_banner_html("Hear your warm wish aloud"), unsafe_allow_html=True)
                st.audio(st.session_state.wish_audio, format="audio/wav")
            wa_target = normalize_phone_digits(wr["phone"]) if wr.get("phone") else ""
            st.link_button(
                f"📲 Send Wish to {wr['person']} on WhatsApp",
                f"https://wa.me/{wa_target}?text={quote(wish_msg)}",
                width="stretch",
            )

    with tab_backup:
        st.caption(
            "Download a calendar file to get real notifications on your phone or Google Calendar "
            "even when GharSaathi is closed."
        )
        has_any = bool(st.session_state.family_contacts or st.session_state.family_events)
        if has_any:
            ics_data = build_ics_calendar(
                st.session_state.family_contacts,
                st.session_state.family_events,
            )
            st.download_button(
                "📅 Download Phone Calendar Reminders (.ics)",
                data=ics_data,
                file_name="gharsaathi_family_reminders.ics",
                mime="text/calendar",
                width="stretch",
            )
        else:
            st.info("Add at least one contact with a call reminder or one birthday/anniversary first.")

        st.divider()
        st.caption("Private backup: your notebook stays in this browser session only. Save a copy to reload anytime.")
        backup_payload = json.dumps(
            {
                "contacts": st.session_state.family_contacts,
                "events": st.session_state.family_events, "requests": st.session_state.get("requests", []),
            },
            ensure_ascii=False,
            indent=2,
        )
        st.download_button(
            "💾 Export Private Notebook Backup (.json)",
            data=backup_payload,
            file_name="gharsaathi_notebook.json",
            mime="application/json",
            width="stretch",
        )
        uploaded_backup = st.file_uploader("Restore a saved notebook backup (.json)", type=["json"], key="nb_restore")
        if uploaded_backup is not None and st.button("📥 Load Backup File", width="stretch"):
            try:
                loaded = json.loads(uploaded_backup.getvalue().decode("utf-8"))
                new_contacts, new_events = clean_backup(loaded)
                if new_contacts is not None:
                    st.session_state.family_contacts = new_contacts
                    save_contacts(new_contacts)
                if new_events is not None:
                    st.session_state.family_events = new_events
                st.success("Notebook restored!")
                st.rerun()
            except (ValueError, UnicodeDecodeError, AttributeError) as exc:
                st.error(f"Could not read backup file: {exc}")
elif st.session_state.mode == "letter":
    st.markdown(
        sb.chapter_banner_html(
            tr("write a voice postcard", "आवाज़ पोस्टकार्ड लिखें", "बोली पोस्टकार्ड लिखो"),
            tr("Speak a message for your family", "अपनों के लिए संदेश बोलें", "आपणा सारू संदेसो बोलो"),
            tr(
                "Talk naturally. GharSaathi cleans pauses, keeps dates clear, and prepares a lovely postcard (plus an English copy for grandkids).",
                "आराम से बोलें। हम इसे साफ पोस्टकार्ड में बदलकर परिवार के लिए तैयार कर देंगे।",
                "आराम सूं बोलो। म्हे इणने साफ पोस्टकार्ड में बणा'र त्यार कर देवांला।",
            ),
        ),
        unsafe_allow_html=True,
    )
    letter_audio = st.audio_input(tr("🎤 Record a message for your family", "🎤 अपनों के लिए संदेश बोलें", "🎤 आपणा सारू संदेसो बोलो"), key="voice_letter_mic")
    if letter_audio is not None:
        l_bytes = letter_audio.getvalue()
        l_sig = audio_signature(l_bytes)
        if l_sig != st.session_state.last_letter_audio_sig:
            with st.spinner("Turning your voice into a neat letter..."):
                try:
                    dictated = dictate_message(
                        audio_bytes=l_bytes,
                        filename=letter_audio.name or "letter.wav",
                        mime_type=letter_audio.type or "audio/wav",
                        language_code=lang_cfg["code"],
                        mode="codemix" if lang_cfg["dialect"] == "mewari" else "transcribe",
                        api_key=active_key or None,
                    )
                    en_copy = ""
                    if dictated["text"] and lang_cfg["code"] != "en-IN":
                        try:
                            en_copy = translate_text(
                                dictated["text"],
                                target_language_code="en-IN",
                                source_language_code=lang_cfg["code"],
                                api_key=active_key or None,
                            )
                        except SarvamError:
                            en_copy = ""
                    st.session_state.letter_result = {**dictated, "english": en_copy}
                    st.session_state.last_letter_audio_sig = l_sig
                    st.rerun()
                except SarvamError as exc:
                    st.error(str(exc))

    if st.session_state.letter_result:
        lr = st.session_state.letter_result
        st.markdown(
            sb.postcard_html(
                badge="Your voice postcard",
                headline="Ready to send to family!",
                body_text=lr["text"],
                lang_tag=language_label.split(" ")[0],
                footer_note="Cleaned gently with Dictate so every word is easy to read.",
                stamp_label="LOVE",
                stamp_tint="#B85D43",
            ),
            unsafe_allow_html=True,
        )
        if lr.get("english"):
            st.markdown(
                sb.sticky_note_html(
                    status_label="English copy for grandkids",
                    title="Easy English version",
                    message=lr["english"],
                    tone="butter",
                ),
                unsafe_allow_html=True,
            )
        if lr.get("transcript") and lr["transcript"] != lr["text"]:
            with st.expander("See raw words heard before cleanup"):
                st.write(lr["transcript"])

        wa_letter = lr["text"]
        if lr.get("english"):
            wa_letter = f"{lr['text']}\n\n(English: {lr['english']})"

        to_lang = st.selectbox("Also translate for the listener", ["No translation", *bridge.LANGS])
        if to_lang != "No translation" and st.button("Preview translation", width="stretch"):
            try:
                code = bridge.LANGS[to_lang]
                st.session_state.letter_tr = (lr["text"], translate_text(lr["text"], code, "auto", api_key=active_key or None), code)
            except SarvamError as exc:
                st.error(f"{exc} You can still send the original.")
        done = st.session_state.get("letter_tr")
        if done and done[0] == lr["text"] and to_lang != "No translation" and done[2] == bridge.LANGS[to_lang]:
            st.markdown(
                sb.postcard_html(
                    badge=f"Translated postcard ({to_lang})",
                    headline=f"Ready in {to_lang}",
                    body_text=done[1],
                    lang_tag=to_lang,
                    stamp_label="SEND",
                    stamp_tint="#557153",
                ),
                unsafe_allow_html=True,
            )
            wav, _ = synthesize_audio_safe(done[1], done[2], speaker, pace, active_key or None)
            if wav:
                st.markdown(sb.audio_banner_html(f"Preview your postcard in {to_lang}"), unsafe_allow_html=True)
                st.audio(wav, format="audio/wav")
                st.download_button("⬇️ Save audio to attach in WhatsApp", wav, "message.wav", "audio/wav", width="stretch")
            wa_letter = f"{done[1]}\n\n(Original: {lr['text']})"

        saved_contacts: list[dict[str, str]] = st.session_state.family_contacts
        if saved_contacts:
            for c in saved_contacts:
                digits = normalize_phone_digits(c["phone"])
                st.link_button(
                    f"📲 Send Letter to {c['name']} on WhatsApp",
                    f"https://wa.me/{digits}?text={quote(wa_letter)}",
                    width="stretch",
                )
        else:
            st.link_button(
                "📲 Send Letter on WhatsApp",
                f"https://wa.me/?text={quote(wa_letter)}",
                width="stretch",
            )
    st.markdown(sb.scrapbook_divider_html("or listen to a message"), unsafe_allow_html=True)
    bridge.render_incoming(active_key or None, speak, save_contacts)
elif st.session_state.mode == "other":
    st.markdown('<div class="gs-step">2. Speak or type what you need help with</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="gs-hint">Tap a quick idea below, speak into the mic, or type anything at all.</div>',
        unsafe_allow_html=True,
    )

    quick_helps = [
        ("📱 WhatsApp Photo", "How do I send a photo to my family on WhatsApp?"),
        ("🛡️ OTP Scam Call", "Someone just called claiming to be from my bank and asked for my OTP. What should I do?"),
        ("🎂 Birthday Wish", "Please write a warm birthday wish for my grandson."),
    ]
    qh_cols = st.columns(3)
    for col, (qh_label, qh_prompt) in zip(qh_cols, quick_helps):
        with col:
            if st.button(qh_label, key=f"qh_{qh_label}", width="stretch"):
                st.session_state.other_help_text = qh_prompt
                st.session_state.result = None
                st.session_state.safety = None
                st.session_state.summary_audio = None
                st.rerun()

    other_audio = st.audio_input(tr("🎤 Speak your question", "🎤 सवाल बोलें", "🎤 सवाल बोलो"), key="other_help_mic")
    if other_audio is not None:
        o_bytes = other_audio.getvalue()
        o_sig = audio_signature(o_bytes)
        if o_sig != st.session_state.last_other_audio_sig:
            with st.spinner("Listening carefully..."):
                try:
                    stt = transcribe_audio(
                        audio_bytes=o_bytes,
                        filename=other_audio.name or "help.wav",
                        mime_type=other_audio.type or "audio/wav",
                        mode="codemix",
                        api_key=active_key or None,
                    )
                    heard = (stt.get("transcript") or "").strip()
                    if heard:
                        st.session_state.other_help_text = heard
                        st.session_state.last_other_audio_sig = o_sig
                        st.success(f"I heard: {heard}")
                    else:
                        st.warning("I could not hear that clearly. Please try speaking again.")
                except SarvamError as exc:
                    st.error(str(exc))

    other_text = st.text_area(
        "Type what you need help with",
        value=st.session_state.other_help_text,
        height=135,
        placeholder="Tell me anything you need help with...",
        label_visibility="collapsed",
    )
    st.session_state.other_help_text = other_text

    if st.button(tr("🔊 Help Me & Read Aloud", "🔊 मदद करें और सुनाएँ", "🔊 मदद करो अर सुणावो"), type="primary", width="stretch"):
        if not other_text.strip():
            st.warning("First speak or type what you need help with.")
        else:
            try:
                with st.spinner("Checking if this sounds safe..."):
                    try:
                        safety = assess_safety_and_urgency(other_text, api_key=active_key or None)
                    except SarvamError:
                        safety = (
                            {"scam_prob": 1.0, "urgency": "urgent_today", "offline": True}
                            if looks_like_scam(other_text)
                            else None
                        )
                with st.spinner(f"Preparing easy {language_label.split(' ')[0]} help..."):
                    result = help_with_anything(
                        user_request=other_text,
                        language_label=language_label,
                        model_label=model_label,
                        api_key=active_key or None,
                    )
                with st.spinner("Recording slow, clear voice..."):
                    spoken_full = build_spoken_text(result["spoken_summary"], safety, lang_cfg["code"])
                    audio, voice_notice = synthesize_audio_safe(
                        text=spoken_full,
                        language_code=lang_cfg["code"],
                        speaker=speaker,
                        pace=pace,
                        api_key=active_key or None,
                    )
                st.session_state.doc_text = other_text.strip()
                st.session_state.result = result
                st.session_state.safety = safety
                st.session_state.summary_audio = audio
                st.session_state.voice_notice = voice_notice
                st.session_state.qa_history = []
                st.session_state.q_draft = ""
                st.rerun()
            except SarvamError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Something went wrong: {exc}")
elif st.session_state.mode == "paper":
    if st.toggle("📷 Take a photo of the paper"):
        shot = st.camera_input("Hold the paper flat, in good light")
        if shot is not None and audio_signature(shot.getvalue()) != st.session_state.get("last_shot"):
            try:
                with st.spinner("Reading your paper..."):
                    st.session_state.doc_text = parse_document(
                        file_bytes=shot.getvalue(), filename="paper.jpg", mime_type="image/jpeg",
                        language="en-IN", api_key=active_key or None,
                    )
                st.session_state.last_shot = audio_signature(shot.getvalue())
                st.session_state.auto_explain = True
            except SarvamError as exc:
                st.error(str(exc))

    uploaded = st.file_uploader(
        "Choose a photo of your paper",
        type=["pdf", "png", "jpg", "jpeg"],
    )

    if uploaded is not None:
        ocr_lang_options = {
            "English (en-IN)": "en-IN",
            "Hindi (hi-IN)": "hi-IN",
            "Gujarati (gu-IN)": "gu-IN",
            "Marathi (mr-IN)": "mr-IN",
            "Tamil (ta-IN)": "ta-IN",
            "Telugu (te-IN)": "te-IN",
            "Kannada (kn-IN)": "kn-IN",
            "Bengali (bn-IN)": "bn-IN",
            "Malayalam (ml-IN)": "ml-IN",
            "Punjabi (pa-IN)": "pa-IN",
            "Odia (od-IN)": "od-IN",
        }
        ocr_col1, ocr_col2 = st.columns([1.2, 2], vertical_alignment="bottom")
        with ocr_col1:
            ocr_lang_label = st.selectbox("Language printed on paper", list(ocr_lang_options.keys()), index=0)
        with ocr_col2:
            read_doc_clicked = st.button("📖 Read Words From This Photo / PDF", width="stretch")
        if read_doc_clicked:
            with st.spinner("Reading your paper carefully..."):
                try:
                    extracted = parse_document(
                        file_bytes=uploaded.getvalue(),
                        filename=uploaded.name,
                        mime_type=uploaded.type or "application/octet-stream",
                        language=ocr_lang_options[ocr_lang_label],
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
        tr("🔊 Explain Clearly & Read Aloud", "🔊 आसान भाषा में सुनाएँ", "🔊 सोरी भाषा में सुणावो"),
        type="primary",
        width="stretch",
    )

    if st.session_state.pop("auto_explain", False) or explain_clicked:
        if not doc_text.strip():
            st.warning("First tap a sample button, upload a photo, or paste a message above.")
        else:
            try:
                with st.spinner("Checking if this paper is safe..."):
                    try:
                        safety = assess_safety_and_urgency(doc_text, api_key=active_key or None)
                    except SarvamError:
                        safety = (
                            {"scam_prob": 1.0, "urgency": "urgent_today", "offline": True}
                            if looks_like_scam(doc_text)
                            else None
                        )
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
                        model_label=model_label,
                        api_key=active_key or None,
                    )
                with st.spinner("Recording slow, clear voice..."):
                    spoken_full = build_spoken_text(result["spoken_summary"], safety, lang_cfg["code"])
                    audio, voice_notice = synthesize_audio_safe(
                        text=spoken_full,
                        language_code=lang_cfg["code"],
                        speaker=speaker,
                        pace=pace,
                        api_key=active_key or None,
                    )
                st.session_state.translated_text = translated
                st.session_state.result = result
                st.session_state.safety = safety
                st.session_state.summary_audio = audio
                st.session_state.voice_notice = voice_notice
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
    if st.session_state.get("voice_notice"):
        st.warning(st.session_state["voice_notice"])
    if st.session_state.summary_audio:
        st.markdown(
            sb.audio_banner_html(
                "Tap Play below to hear it slowly",
                f"Reading gently in {language_label.split(' ')[0]}",
            ),
            unsafe_allow_html=True,
        )
        st.audio(st.session_state.summary_audio, format="audio/wav", autoplay=True)
    elif not st.session_state.get("voice_notice"):
        st.info("Voice playback is unavailable right now, so please read the large-print card below.")

    # Unambiguous Safety / Caution Note (decorative styling never softens warnings)
    red_flags = [str(f) for f in (res.get("red_flags") or []) if str(f).strip()]
    if safety:
        scam_pct = round(safety["scam_prob"] * 100)
        if safety["scam_prob"] >= 0.5:
            st.markdown(
                sb.caution_note_html(
                    title_html=f'🚨 STOP! This looks like a FAKE or SCAM message{"" if safety.get("offline") else f" ({scam_pct}% risk)"}.',
                    body_html="Do NOT click any link. Do NOT share your OTP or ATM PIN. Call your family first!",
                    items=red_flags,
                    level="danger",
                ),
                unsafe_allow_html=True,
            )
        elif safety["urgency"] == "urgent_today":
            st.markdown(
                sb.caution_note_html(
                    title_html="⏰ Important: This paper needs attention today.",
                    body_html="Please share it with your family.",
                    level="amber",
                ),
                unsafe_allow_html=True,
            )
        elif safety["urgency"] == "this_week":
            st.markdown(
                sb.caution_note_html(
                    title_html="📅 Gentle reminder: No panic, just take care of this soon.",
                    level="amber",
                ),
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                sb.caution_note_html(
                    title_html="✅ No scam signs found.",
                    body_html="If anyone ever asks for money or an OTP, call your family first.",
                    level="safe",
                ),
                unsafe_allow_html=True,
            )
    elif not red_flags:
        st.markdown(
            sb.caution_note_html(
                title_html="⚠️ The scam check could not run.",
                body_html="Ask family before paying or clicking anything.",
                level="amber",
            ),
            unsafe_allow_html=True,
        )
    elif red_flags:
        st.markdown(
            sb.caution_note_html(
                title_html="🚨 Warning signs spotted:",
                items=red_flags,
                level="danger",
            ),
            unsafe_allow_html=True,
        )

    # Large-print Desk Paper Explanation Sheet
    st.markdown(
        sb.paper_sheet_html(
            doc_type=str(res["doc_type"]),
            headline=str(res["headline"]),
            points=[str(p) for p in res["simple_points"]],
            kicker="handy desk note",
        ),
        unsafe_allow_html=True,
    )

    # Structured Medicine Schedule Sticky Notes (Morning / Afternoon / Night + Only If Needed)
    med_sched = res.get("medicine_schedule") or {}
    if any(med_sched.get(slot) for slot in ("morning", "afternoon", "night", "as_needed")):
        st.markdown("**💊 Daily Medicine Routine**")
        s_cols = st.columns(3)
        slots = [
            ("morning", "🌅 Morning", "peach"),
            ("afternoon", "☀️ Afternoon", "butter"),
            ("night", "🌙 Night", "blue"),
        ]
        for col, (slot_key, slot_title, slot_tone) in zip(s_cols, slots):
            slot_items = [str(x) for x in (med_sched.get(slot_key) or [])]
            with col:
                st.markdown(
                    sb.schedule_slot_html(slot_title, slot_items, slot_tone),
                    unsafe_allow_html=True,
                )
        if med_sched.get("as_needed"):
            st.markdown(
                sb.schedule_slot_html(
                    "🩹 Only If Needed",
                    [str(x) for x in med_sched["as_needed"]],
                    "sage",
                ),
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

    context_label = "your question" if st.session_state.mode == "other" else "your paper"
    if res.get("safety_note"):
        st.markdown(
            f'<div class="gs-amber-banner">💛 {html.escape(res["safety_note"])}</div>',
            unsafe_allow_html=True,
        )

    # One-tap WhatsApp family share button + large-print printable HTML card
    wa_text = res.get("family_whatsapp_summary") or res.get("headline", "")
    wa_url = f"https://wa.me/?text={quote(wa_text)}"
    save_col, wa_col_top = st.columns(2)
    with wa_col_top:
        st.link_button("📲 Send to Family (WhatsApp)", wa_url, width="stretch")
    with save_col:
        printable_html = build_printable_summary_html(
            res=res,
            language_label=language_label,
            safety=safety,
        )
        st.download_button(
            "📄 Save / Print Card (.html)",
            data=printable_html,
            file_name="gharsaathi_summary_card.html",
            mime="text/html",
            width="stretch",
        )

    with st.expander("See Hindi text / family copy"):
        if lang_cfg["dialect"] == "mewari" and res.get("hindi_backup"):
            st.markdown("**Simple Hindi version:**")
            st.write(res["hindi_backup"])
        st.markdown("**English note sent on WhatsApp:**")
        st.write(wa_text)

    if SETUP:
        with st.expander("👪 For family: compare explanation styles (Token Factory)"):
            st.caption(
                "Not sure which wording feels clearest? Compare the default Indian-language helper "
                "against an alternate style on this same paper (runs only when you click Compare)."
            )
            compare_pair = (
                "Best for Indian languages (Sarvam 105B)",
                "Alternate simple style (Gemma 4)",
            )
            if st.button("⚖️ Compare Both Styles Now", key="btn_compare_models", width="stretch"):
                compare_out: dict[str, dict[str, Any]] = {}
                for cmp_label in compare_pair:
                    with st.spinner(f"Asking {cmp_label}..."):
                        t0 = time.monotonic()
                        try:
                            if st.session_state.mode == "other":
                                cmp_res = help_with_anything(
                                    user_request=st.session_state.doc_text,
                                    language_label=language_label,
                                    model_label=cmp_label,
                                    api_key=active_key or None,
                                )
                            else:
                                cmp_res = explain_document_for_grandparents(
                                    original_text=st.session_state.doc_text,
                                    translated_text=st.session_state.translated_text or st.session_state.doc_text,
                                    language_label=language_label,
                                    model_label=cmp_label,
                                    api_key=active_key or None,
                                )
                            compare_out[cmp_label] = {
                                "ok": True,
                                "elapsed": round(time.monotonic() - t0, 1),
                                "data": cmp_res,
                            }
                        except SarvamError as exc:
                            compare_out[cmp_label] = {
                                "ok": False,
                                "elapsed": round(time.monotonic() - t0, 1),
                                "error": str(exc),
                            }
                st.session_state.model_compare = compare_out

            if st.session_state.get("model_compare"):
                left_col, right_col = st.columns(2)
                for col, cmp_label in zip((left_col, right_col), compare_pair):
                    entry = st.session_state.model_compare.get(cmp_label) or {}
                    with col:
                        if entry.get("ok"):
                            cdata = entry["data"]
                            pts_html = "".join(
                                f'<div class="gs-point" style="font-size:0.98rem;">• {html.escape(p)}</div>'
                                for p in cdata["simple_points"][:3]
                            )
                            st.markdown(
                                f'<div class="gs-cream-card" style="padding:1rem 1.1rem;">'
                                f'<span class="gs-badge">{html.escape(cmp_label)} · {entry["elapsed"]}s</span>'
                                f'<div class="gs-headline" style="font-size:1.18rem;">{html.escape(cdata["headline"])}</div>'
                                f'{pts_html}</div>',
                                unsafe_allow_html=True,
                            )
                        elif entry:
                            st.error(f"{cmp_label} ({entry.get('elapsed', 0)}s): {entry.get('error')}")

    # Step 3: Ask a question in their own voice
    st.markdown(sb.scrapbook_divider_html("ask a follow-up question"), unsafe_allow_html=True)
    st.markdown('<div class="gs-step">3. Have a doubt? Ask by speaking</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="gs-hint">{html.escape(qa_hint_for_language(lang_cfg["code"], lang_cfg["dialect"]))}</div>',
        unsafe_allow_html=True,
    )

    q_audio = st.audio_input(tr("🎤 Ask about this paper", "🎤 इस कागज़ के बारे में पूछें", "🎤 इण कागद रे बारे में पूछो"), key="grandparent_mic")
    if q_audio is not None:
        q_bytes = q_audio.getvalue()
        sig = audio_signature(q_bytes)
        if sig != st.session_state.last_q_audio_sig:
            with st.spinner("Listening carefully..."):
                try:
                    doc_keyterms = extract_keyterms(st.session_state.doc_text)
                    stt = transcribe_audio(
                        audio_bytes=q_bytes,
                        filename=q_audio.name or "question.wav",
                        mime_type=q_audio.type or "audio/wav",
                        mode="codemix",
                        keyterms=doc_keyterms,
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

    if st.button(tr("💬 Answer & Read Aloud", "💬 जवाब सुनाएँ", "💬 जवाब सुणावो"), width="stretch"):
        if not q_text.strip():
            st.warning("Please speak or type your question first.")
        else:
            try:
                with st.spinner("Checking question safety..."):
                    try:
                        q_safety = assess_safety_and_urgency(
                            f"Paper:\n{st.session_state.doc_text[:800]}\nQuestion:\n{q_text}",
                            api_key=active_key or None,
                        )
                    except SarvamError:
                        q_safety = None
                with st.spinner(f"Finding the answer for {context_label}..."):
                    qa = answer_followup_question(
                        original_text=st.session_state.doc_text,
                        question=q_text,
                        language_label=language_label,
                        model_label=model_label,
                        api_key=active_key or None,
                    )
                with st.spinner("Recording voice reply..."):
                    q_spoken = build_spoken_text(qa["answer"], q_safety, lang_cfg["code"])
                    q_wav, q_voice_notice = synthesize_audio_safe(
                        text=q_spoken,
                        language_code=lang_cfg["code"],
                        speaker=speaker,
                        pace=pace,
                        api_key=active_key or None,
                    )
                st.session_state.qa_history.append(
                    {
                        "q": q_text.strip(),
                        "a": qa["answer"],
                        "hi": qa["hindi_backup"],
                        "audio": q_wav,
                        "voice_notice": q_voice_notice,
                        "safety": q_safety,
                    }
                )
                st.session_state.q_draft = ""
                st.rerun()
            except SarvamError as exc:
                st.error(str(exc))

    for turn in reversed(st.session_state.qa_history):
        st.markdown(f"**You asked:** {turn['q']}")
        t_safety = turn.get("safety")
        if t_safety and t_safety.get("scam_prob", 0.0) >= 0.5:
            st.warning(
                f"🚨 Caution ({round(t_safety['scam_prob'] * 100)}% scam risk): "
                "Do not share OTP, PIN, or money before checking with family!"
            )
        elif t_safety and t_safety.get("urgency") == "urgent_today":
            st.info("⏰ Important question: please also double-check with your doctor or family.")
        st.markdown(f'<div class="gs-answer-card">{html.escape(turn["a"])}</div>', unsafe_allow_html=True)
        if turn.get("voice_notice"):
            st.caption(f"Note: {turn['voice_notice']}")
        if turn.get("audio"):
            st.markdown(sb.audio_banner_html("Hear your answer aloud"), unsafe_allow_html=True)
            st.audio(turn["audio"], format="audio/wav")
        if lang_cfg["dialect"] == "mewari" and turn.get("hi"):
            st.caption(f"Hindi: {turn['hi']}")

# Always-visible Call / WhatsApp Family section (even before scanning a paper!)
st.divider()
if st.session_state.result:
    _r = st.session_state.result
    _wa = _r.get("family_whatsapp_summary") or _r.get("headline", "")
    help_msg = (
        f"Namaste! I have a {_r['doc_type']}. I listened to the explanation on GharSaathi, "
        f"but I still have a doubt and would love to talk to you.\n\n"
        f"Quick summary:\n{_wa}"
    )
    family_heading = "4. Still not sure? Talk to your family"
    family_sub = "Never feel stuck or worried alone. Call or message someone you trust with one tap."
else:
    help_msg = "Namaste! I wanted to talk to you for a minute. Could you please call me when free?"
    family_heading = "📞 Need help or want to talk right now?"
    family_sub = "You do not have to scan a paper first. Call or message your family anytime with one tap."

if st.session_state.mode in ("paper", "other"):
    st.markdown(sb.family_bridge_card_html(family_heading, family_sub), unsafe_allow_html=True)

    # Voice Agent phone call: shown only when the owner has configured it in Secrets/.env
    call_cfg = {
        key: get_configured_secret(f"SARVAM_{key}")
        for key in (
            "ORG_ID", "WORKSPACE_ID", "AGENT_APP_ID", "AGENT_VERSION",
            "CONNECTION_ID", "AGENT_PHONE", "CALL_ALLOWLIST", "CALL_PIN",
        )
    }
    if all(call_cfg.values()):
        with st.expander("🤖 Get a phone call from GharSaathi"):
            st.caption("A Sarvam Voice Agent rings an approved family number and talks it through.")
            allowed = [n.strip() for n in call_cfg["CALL_ALLOWLIST"].split(",") if n.strip()]
            number = st.selectbox("Number to ring", allowed, format_func=lambda n: f"Number ending {n[-4:]}")
            pin = st.text_input("Family PIN", type="password")
            if st.button("📞 Ring this phone now", width="stretch"):
                if not hmac.compare_digest(pin.encode(), call_cfg["CALL_PIN"].encode()):
                    st.warning("That PIN is not right.")
                elif time.monotonic() - st.session_state.get("last_call_at", -120.0) < 120:
                    st.warning("A call was just placed. Please wait two minutes.")
                else:
                    try:
                        res_now = st.session_state.result or {}
                        place_voice_agent_call(
                            org_id=call_cfg["ORG_ID"],
                            workspace_id=call_cfg["WORKSPACE_ID"],
                            app_id=call_cfg["AGENT_APP_ID"],
                            app_version=int(call_cfg["AGENT_VERSION"]),
                            connection_id=call_cfg["CONNECTION_ID"],
                            agent_phone=call_cfg["AGENT_PHONE"],
                            user_phone=number,
                            language_code=lang_cfg["code"],
                            paper_summary=res_now.get("family_whatsapp_summary", ""),
                            api_key=active_key or None,
                        )
                        st.session_state.last_call_at = time.monotonic()
                        st.success("Calling now. Please pick up the phone.")
                    except (SarvamError, ValueError) as exc:
                        st.error(str(exc))

    saved_contacts: list[dict[str, str]] = st.session_state.family_contacts
    if saved_contacts:
        for contact in saved_contacts:
            name = contact["name"]
            phone = contact["phone"]
            if not phone:
                continue
            wa_digits = normalize_phone_digits(phone)
            tel_href = format_tel_href(phone)
            wa_href = f"https://wa.me/{wa_digits}?text={quote(help_msg)}"
            call_col, wa_col = st.columns(2)
            with call_col:
                st.link_button(f"📞 Call {name}", tel_href, width="stretch")
            with wa_col:
                st.link_button(f"📲 WhatsApp {name}", wa_href, width="stretch")
    else:
        st.link_button(
            "📲 Ask Family to Call Me (WhatsApp)",
            f"https://wa.me/?text={quote(help_msg)}",
            width="stretch",
        )
        st.caption(
             "Family can add names and numbers on the Home screen."
        )

if SETUP and st.session_state.mode == "paper":
  with st.expander("👪 For family and judges: how this works"):
    st.markdown(
        "- **Reading:** Document AI, then Sarvam Prism (scam check), Mayura and Sarvam 105B\n"
        "- **Voice:** Saaras listens, Dictate tidies letters, Bulbul or Content Studio speaks\n"
        "- **Family:** Voice Agents can ring a phone, Cowork takes a reminder task, "
        "Token Factory compares writing styles"
    )

st.markdown(sb.scrapbook_divider_html("with love"), unsafe_allow_html=True)
st.markdown('<div class="sb-footer">Made with ❤️ for our grandparents &bull; GharSaathi</div>', unsafe_allow_html=True)

# Read the phone's copy once, then keep it up to date
restored = st.session_state.get("phone_restored", False)
payload = json.dumps(
    {"contacts": st.session_state.family_contacts, "events": st.session_state.family_events,
     "prefs": {"size": text_size_label, "language": language_label}},
    ensure_ascii=False,
)
stored = phone_memory(value=payload if restored else "", key="phone_memory", default=None)
if not restored and stored is not None:
    st.session_state.phone_restored = True
    try:
        data = json.loads(stored)
        contacts, events = clean_backup(data)
        if not st.session_state.get("requests"):
            st.session_state.requests = help_me.clean_requests(data.get("requests"))
        if isinstance(data.get("prefs"), dict):
            st.session_state.saved_prefs = data["prefs"]
        if contacts and not st.session_state.family_contacts:
            st.session_state.family_contacts = contacts
        if events and not st.session_state.family_events:
            st.session_state.family_events = events
    except ValueError:
        pass
    st.rerun()
