"""Family connection screens: today's moment, voice bridge and after-call notes."""

import html
import re
from datetime import date
from urllib.parse import quote

import requests
import streamlit as st

import family_notebook as fn
import memories
import sarvam_client as sc

LANGS = {"Hindi": "hi-IN", "English": "en-IN", "Gujarati": "gu-IN", "Marathi": "mr-IN", "Tamil": "ta-IN",
         "Telugu": "te-IN", "Kannada": "kn-IN", "Bengali": "bn-IN", "Malayalam": "ml-IN", "Punjabi": "pa-IN"}
GENERAL = ["How has your day been?", "What did you cook this week?", "Tell me a story from when you were young."]


def search_memories(items, query):
    """Rank saved memories by words shared with the question."""
    skip = {"the", "and", "about", "tell", "show", "from", "what", "memories", "memory", "stories", "did", "her", "his", "me"}
    words = {w for w in re.findall(r"\w+", query.lower()) if len(w) > 2} - skip
    scored = []
    for m in items:
        text = f"{m['title']} {m['year']} {m['story']} {m.get('tags', '')}".lower()
        score = sum(w in text for w in words)
        if score:
            scored.append((score, m))
    return [m for _, m in sorted(scored, key=lambda x: -x[0])]


def find(items, query, api_key):
    """Word search; if nothing matches, try the question in English and Hindi."""
    found = search_memories(items, query)
    for code in ("en-IN", "hi-IN"):
        if found:
            break
        try:
            found = search_memories(items, sc.translate_text(query, code, "auto", api_key=api_key))
        except sc.SarvamError:
            break
    return found


def starters(person, api_key):
    """2-3 openers from the saved note only; general ones when there is no note."""
    note = person.get("memory_note", "").strip()
    if not note:
        return GENERAL
    prompt = ("Write 3 short, warm questions to ask a relative on a phone call, one per line. "
              "Use only the facts in the note. Never invent events or details.")
    payload = sc._build_chat_payload(sc.DEFAULT_MODEL_LABEL, prompt, f"Name: {person['name']}\nNote: {note}", 0.3, 250)
    try:
        key = sc.get_api_key(api_key)
        response = requests.post("https://api.sarvam.ai/v2/chat/completions", headers=sc._headers(key), json=payload, timeout=40)
        response.raise_for_status()
        lines = sc._extract_message_text(response.json()).splitlines()
        found = [re.sub(r"^[\s\d.)*-]+", "", x).strip() for x in lines]
        return [x for x in found if x][:3] or GENERAL
    except (sc.SarvamError, requests.RequestException, ValueError):
        return [f"Last time you noted: {note}. How is that going?", GENERAL[0]]


def render_home(api_key, save_contacts, speak):
    st.markdown("### 🏡 Today's Family Moment")
    st.caption("Your family's little bridge home")
    people = st.session_state.family_contacts
    for h in fn.upcoming_highlights(people, st.session_state.family_events):
        if "Time to call" not in h["text"]:
            st.info(h["text"])
    if not people:
        add_person(people, save_contacts)
        return
    st.caption(f"This week in our family: {fn.people_called_this_week(people)} called · "
               f"{len(st.session_state.memories)} memories saved")
    first = fn.next_person_to_call(people)
    for i in sorted(range(len(people)), key=lambda i: i != first):
        p = people[i]
        with st.container(border=True):
            st.markdown(f"#### {'⭐ ' if i == first else ''}{html.escape(p['name'])}")
            if p.get("photo"):
                st.markdown(f'<img src="data:image/jpeg;base64,{p["photo"]}" alt="" style="width:96px;height:96px;object-fit:cover;border-radius:50%">', unsafe_allow_html=True)
            if p.get("pending"):
                st.warning(f"Waiting for your reply: {p['pending']}")
                if st.button("✅ I replied", key=f"replied_{i}", width="stretch"):
                    p["pending"] = ""
                    save_contacts(people)
                    st.rerun()
            with st.popover("📷 Photo"):
                pic = st.file_uploader("Their photo", type=["png", "jpg", "jpeg"], key=f"pic_{i}")
                if pic is not None and st.button("Use photo", key=f"usepic_{i}"):
                    try:
                        p["photo"] = memories.shrink_photo(pic.getvalue(), 200)
                        save_contacts(people)
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))
            st.caption(f"Last talked: {p['last_called']}" if p["last_called"] else "No call noted yet")
            digits = re.sub(r"\D", "", p["phone"])
            if len(digits) >= 10:
                a, b = st.columns(2)
                a.link_button("📞 Call", f"tel:{'+' if p['phone'].startswith('+') else ''}{digits}", width="stretch")
                wa = digits if len(digits) > 10 else "91" + digits
                b.link_button("💬 WhatsApp", f"https://wa.me/{wa}?text={quote('Thinking of you.')}", width="stretch")
            else:
                st.caption("Add a full phone number to call.")
            if st.button("💡 What can we talk about?", key=f"talk_{i}", width="stretch"):
                st.session_state[f"ideas_{i}"] = starters(p, api_key)
            for idea in st.session_state.get(f"ideas_{i}", []):
                st.markdown(f"- {html.escape(idea)}")
            if st.session_state.get(f"ideas_{i}") and st.button("🔊 Read these aloud", key=f"say_{i}"):
                speak(" ".join(st.session_state[f"ideas_{i}"]))
            with st.expander("✅ We talked. What about?"):
                capture(i, p, api_key, save_contacts)
    add_person(people, save_contacts)


def add_person(people, save_contacts):
    with st.expander("➕ Add a family member", expanded=not people):
        with st.form("add_person", clear_on_submit=True):
            name = st.text_input("Name · नाम")
            phone = st.text_input("Phone with country code · फ़ोन", placeholder="+91...")
            if st.form_submit_button("Save", width="stretch") and name.strip():
                people.append({"name": name.strip(), "phone": phone.strip(), "memory_note": "",
                               "cadence": "Every week", "last_called": ""})
                save_contacts(people)
                st.rerun()

def capture(i, person, api_key, save_contacts):
    """Optional note after a call. The user records it; calls are never recorded."""
    key = f"note_{i}"
    clip = st.audio_input("Say it (optional)", key=f"clip_{i}")
    if clip is not None and st.session_state.get(f"sig_{i}") != hash(clip.getvalue()):
        try:
            with st.spinner("Writing it down..."):
                st.session_state[key] = sc.dictate_message(audio_bytes=clip.getvalue(), language_code="hi-IN", api_key=api_key)["text"]
            st.session_state[f"sig_{i}"] = hash(clip.getvalue())
        except sc.SarvamError as exc:
            st.error(f"{exc} You can type instead.")
    text = st.text_area("Check and edit", key=key, max_chars=300)
    if st.button("Save this update", key=f"keep_{i}", width="stretch"):
        person["last_called"] = date.today().isoformat()
        if text.strip():
            person["memory_note"] = text.strip()
        save_contacts(st.session_state.family_contacts)
        st.rerun()


def render_incoming(api_key, speak, save_contacts):
    """A relative's voice message: keep the original, add text and audio in my language."""
    st.markdown("### 📥 Understand a message you received")
    up = st.file_uploader("Upload their voice message", type=["wav", "mp3", "m4a", "ogg", "opus"])
    st.caption("Short messages work best: about 30 seconds or less.")
    people = st.session_state.family_contacts
    sender = st.selectbox("Who sent it?", range(len(people)), format_func=lambda i: people[i]["name"]) if people else None
    mine = st.selectbox("I want to hear it in", list(LANGS), key="in_lang")
    if up is None:
        return
    st.caption("Original recording")
    st.audio(up.getvalue(), format=up.type)
    if sender is not None and st.button("⏳ Remind me to reply", width="stretch"):
        people[sender]["pending"] = f"voice message received {date.today():%d %b}"
        save_contacts(people)
        st.success("Added to Home.")
    if st.button("Translate this message", type="primary", width="stretch"):
        try:
            with st.spinner("Listening and translating..."):
                heard = sc.transcribe_audio(up.getvalue(), filename=up.name, mime_type=up.type, mode="transcribe", api_key=api_key)
                original = heard["transcript"] if isinstance(heard, dict) else heard
                translated = sc.translate_text(original, LANGS[mine], "auto", api_key=api_key)
            st.markdown(f"**What they said:** {html.escape(original)}")
            st.markdown(f"**In {mine}:** {html.escape(translated)}")
            speak(translated, LANGS[mine])
        except sc.SarvamError as exc:
            st.error(f"{exc} Please play the original above.")
