"""Story of the day: one warm question, answered aloud, kept in our scrapbook album and shared."""

import html
import io
from datetime import date
from urllib.parse import quote

import requests
import streamlit as st
from PIL import Image

import bridge
import memories
import sarvam_client as sc
import scrapbook as sb
import ui_helpers as uh

STORYTELLER = "Alternate simple style (Gemma 4)"  # served by Token Factory
QUESTIONS = [
    ("What game did you love as a child?", "बचपन में आपका प्यारा खेल कौन सा था?", "टाबरपणा में थांरो चावो खेल कांई हो?"),
    ("What did your mother cook on festivals?", "त्योहार पर माँ क्या बनाती थीं?", "तिंवार पै माँ कांई बणावती?"),
    ("How was your wedding day?", "आपकी शादी का दिन कैसा था?", "थांरा ब्याव रो दिन कस्यो हो?"),
    ("What was your first job or work?", "आपका पहला काम क्या था?", "थांरो पैलो काम कांई हो?"),
    ("Which song takes you back?", "कौन सा गाना पुरानी याद दिलाता है?", "कस्यो गीत जूनी याद दिरावे?"),
    ("What was your village like?", "आपका गाँव कैसा था?", "थांरो गांव कस्यो हो?"),
    ("What do you wish for the children this year?", "इस साल बच्चों के लिए आपकी क्या दुआ है?", "इण साल टाबरां सारू थांरी कांई आसीस है?"),
]


def question_of_the_day(day):
    return QUESTIONS[day.toordinal() % len(QUESTIONS)]


def storybook(text, api_key):
    """Gently retell their words, adding no new facts. Raises SarvamError."""
    system = ("Retell this grandparent's memory as a short, warm story in the same language and in their own "
              "first-person voice. Fix only flow. Never add people, places, dates or events. Reply with the story only.")
    payload = sc._build_chat_payload(STORYTELLER, system, text, 0.4, 700)
    try:
        response = requests.post(f"{sc.BASE_URL}/v2/chat/completions", headers=sc._headers(sc.get_api_key(api_key)), json=payload, timeout=60)
        response.raise_for_status()
        return sc._extract_message_text(response.json()).strip()
    except (requests.RequestException, ValueError) as exc:
        raise sc.SarvamError("The storyteller is resting. Your own words are safe.") from exc


def _page_picture():
    out = io.BytesIO()
    Image.new("RGB", (800, 500), (235, 206, 178)).save(out, "JPEG")
    return memories.shrink_photo(out.getvalue())


def render(api_key, tr, speak, lang_code):
    st.markdown(
        sb.chapter_banner_html(
            tr("today's scrapbook page", "आज का याद वाला पन्ना", "आज रो याद वाळो पन्नो"),
            tr("Story of the day", "आज की कहानी", "आज री वात"),
            tr(
                "One gentle question every day. Speak from the heart, keep it in Our Memories, and send it to family.",
                "हर दिन एक प्यारा सवाल। दिल से बोलें, यादों में सहेजें और परिवार को भेजें।",
                "हर दिन एक प्यारो सवाल। दिल सूं बोलो, यादां में राखो अर घरवाळां ने भेजो।",
            ),
        ),
        unsafe_allow_html=True,
    )
    question = tr(*question_of_the_day(date.today()))
    st.markdown(
        f'<div class="gs-story"><div class="sb-tape sb-tape-pink"></div>'
        f'<div class="sb-hand-kicker">{html.escape(tr("a question for you", "आपके लिए एक सवाल", "थांरे सारू एक सवाल"))}</div>'
        f'{html.escape(question)}</div>',
        unsafe_allow_html=True,
    )
    if st.button(tr("🔊 Hear the question", "🔊 सवाल सुनें", "🔊 सवाल सुणो"), width="stretch"):
        speak(question)
    clip = st.audio_input(tr("🎤 Tell your story", "🎤 अपनी कहानी सुनाएँ", "🎤 आपणी वात सुणावो"))
    if clip is not None:
        sig = uh.audio_signature(clip.getvalue())
        if st.session_state.get("story_sig") != sig:
            try:
                with st.spinner(tr("Listening warmly...", "सुन रहे हैं...", "सुण रिया हां...")):
                    st.session_state.story_text = sc.dictate_message(audio_bytes=clip.getvalue(), language_code=lang_code, api_key=api_key)["text"]
                st.session_state.story_sig = sig
            except sc.SarvamError as exc:
                st.error(f"{exc} " + tr("You can type below.", "नीचे लिख सकते हैं।", "नीचे लिख सको।"))
    text = st.text_area(tr("Your words", "आपके शब्द", "थांरा सबद"), key="story_text")
    if not text.strip():
        return
    if st.button(tr("✨ Make it a storybook page", "✨ कहानी बनाएँ", "✨ वात बणावो"), width="stretch"):
        try:
            with st.spinner(tr("Turning your words into a keepsake page...", "पन्ना सजा रहे हैं...", "पन्नो सजा रिया हां...")):
                st.session_state.story_page = (text, storybook(text, api_key))
        except sc.SarvamError as exc:
            st.warning(str(exc))
    source, page = st.session_state.get("story_page", ("", ""))
    final = page if source == text and page else text
    if final != text:
        st.markdown(
            f'<div class="gs-story"><div class="sb-tape sb-tape-sage"></div>'
            f'<div class="sb-hand-kicker">{html.escape(tr("a memory to cherish", "सहेजने लायक याद", "राखण लायक याद"))}</div>'
            f'{html.escape(final)}</div>',
            unsafe_allow_html=True,
        )
    c_hear, c_keep = st.columns(2)
    with c_hear:
        if st.button(tr("🔊 Hear it", "🔊 सुनें", "🔊 सुणो"), width="stretch"):
            speak(final)
    with c_keep:
        if st.button(tr("💛 Keep in memories", "💛 यादों में रखें", "💛 यादां में राखो"), type="primary", width="stretch"):
            if len(st.session_state.memories) >= memories.MAX_MEMORIES:
                st.warning(tr("The album is full.", "एल्बम भर गया है।", "एल्बम भर ग्यो है।"))
            else:
                st.session_state.memories.append({"title": question[:80], "year": str(date.today().year),
                                                  "story": final[:800], "image": _page_picture(), "tags": "story", "audio": ""})
                st.success(tr("Kept! Save the album to keep it for later.", "रख लिया! बाद के लिए एल्बम सेव करें।", "राख लीधो! पछै सारू एल्बम सेव करो।"))

    st.markdown(sb.scrapbook_divider_html(tr("Send as a postcard", "पोस्टकार्ड की तरह भेजें", "पोस्टकार्ड ज्यों भेजो")), unsafe_allow_html=True)
    listener = st.selectbox(tr("Send to family in", "परिवार को भेजें", "घरवाळां ने भेजो"), list(bridge.LANGS), index=1)
    if st.button(tr("📤 Get postcard ready to send", "📤 पोस्टकार्ड तैयार करें", "📤 पोस्टकार्ड त्यार करो"), width="stretch"):
        try:
            st.session_state.story_send = (final, listener, sc.translate_text(final, bridge.LANGS[listener], "auto", api_key=api_key))
        except sc.SarvamError as exc:
            st.warning(str(exc))
    ready = st.session_state.get("story_send")
    if ready and ready[:2] == (final, listener):
        st.markdown(
            sb.postcard_html(
                badge=tr("Story postcard", "कहानी पोस्टकार्ड", "वात पोस्टकार्ड"),
                headline=question,
                body_text=ready[2],
                lang_tag=listener,
                stamp_label="STORY",
                stamp_tint="#557153",
            ),
            unsafe_allow_html=True,
        )
        st.link_button("💬 WhatsApp", "https://wa.me/?text=" + quote(ready[2][:1500]), width="stretch")
