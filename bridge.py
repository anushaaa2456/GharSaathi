"""Family connection screens: scrapbook home, voice bridge postcards and after-call notes."""

import html
import re
from datetime import date
from urllib.parse import quote

import requests
import streamlit as st

import family_notebook as fn
import memories
import sarvam_client as sc
import scrapbook as sb
import ui_helpers as uh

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


HELP = {
    "home": [("Find the person with the star.", "तारे वाले नाम को देखें।", "तारा वाळो नाम देखो।"),
             ("Press the big Call button.", "फ़ोन वाला बटन दबाएँ।", "फोन वाळो बटन दबावो।"),
             ("After talking, press We talked.", "बात के बाद 'बात हो गई' दबाएँ।", "बात पछै 'बात व्हेगी' दबावो।")],
    "letter": [("Press the microphone and speak.", "माइक दबाकर बोलें।", "माइक दबा'र बोलो।"),
               ("Press the microphone again to stop.", "रुकने के लिए फिर दबाएँ।", "रुकण सारू पाछो दबावो।"),
               ("Send it on WhatsApp.", "व्हाट्सऐप पर भेजें।", "व्हाट्सऐप पै भेजो।")],
    "memories": [("Look at the photos.", "फ़ोटो देखें।", "फोटू देखो।"),
                 ("Press Hear this memory.", "'यह याद सुनें' दबाएँ।", "'आ याद सुणो' दबावो।")],
    "paper": [("Take a photo of the paper.", "कागज़ की फ़ोटो लें।", "कागद री फोटू लो।"),
              ("Wait a little.", "थोड़ा रुकें।", "थोड़ो ठमो।"),
              ("Listen to the answer.", "जवाब सुनें।", "जवाब सुणो।")],
}


def how_to(mode, tr, speak):
    """A read-aloud guide, so nobody has to remember the steps."""
    steps = None if mode == "home" else HELP.get("paper" if mode == "other" else mode)
    if steps and st.button(tr("❓ How do I use this? (listen)", "❓ कैसे करें? (सुनें)", "❓ कीकर करां? (सुणो)"), key="how_to", width="stretch"):
        lines = [f"{i}. {tr(*step)}" for i, step in enumerate(steps, 1)]
        st.markdown(
            sb.sticky_note_html(
                status_label=tr("📖 Quick steps", "📖 आसान कदम", "📖 सोरा कदम"),
                title=tr("Here is how it works", "ऐसे इस्तेमाल करें", "इंया चलावो"),
                steps=lines,
                tone="butter",
            ),
            unsafe_allow_html=True,
        )
        speak(" ".join(lines))


GUIDE = [
    ("🏡 Home: press the big Call button to talk to your family.", "🏡 घर: अपनों से बात करने के लिए फ़ोन बटन दबाएँ।", "🏡 घर: आपणा सूं बात करण ने फोन बटन दबावो।"),
    ("💌 Message: press the microphone, speak, then send it.", "💌 संदेश: माइक दबाएँ, बोलें, फिर भेजें।", "💌 संदेसो: माइक दबावो, बोलो, पछै भेजो।"),
    ("🖼️ Memories: see old photos and hear their stories.", "🖼️ यादें: पुरानी फ़ोटो देखें और कहानी सुनें।", "🖼️ यादां: जूनी फोटू देखो अर वारी वात सुणो।"),
    ("🤝 Help: take a photo of any paper and listen.", "🤝 मदद: किसी भी कागज़ की फ़ोटो लें और सुनें।", "🤝 मदद: कोई भी कागद री फोटू लो अर सुणो।"),
    ("⬅️ Lost? Press Back.", "⬅️ अटक गए? 'वापस' दबाएँ।", "⬅️ अटक ग्या? 'पाछा' दबावो।"),
]


def guide(tr, speak):
    """One short guide to the whole app, shown on Home and read aloud on request."""
    first_visit = not st.session_state.family_contacts
    if st.toggle(tr("📖 How to use this app", "📖 ऐप कैसे चलाएँ", "📖 ऐप कीकर चलावां"), value=first_visit, key="show_guide"):
        st.markdown(
            sb.sticky_note_html(
                status_label=tr("A little welcome note", "छोटा सा स्वागत नोट", "छोटो सो सुवागत नोट"),
                title=tr("How to use GharSaathi", "घरसाथी कैसे चलाएँ", "घरसाथी कीकर चलावां"),
                steps=[tr(*step) for step in GUIDE],
                tone="peach",
            ),
            unsafe_allow_html=True,
        )
        if st.button(tr("🔊 Read it to me", "🔊 पढ़कर सुनाएँ", "🔊 बांच'र सुणावो"), key="read_guide", width="stretch"):
            speak(" ".join(tr(*step) for step in GUIDE))


def _match_upcoming_event(name: str, events: list[dict]) -> str:
    """Return a short birthday/occasion label if an event matches this contact soon."""
    target = (name or "").strip().lower()
    if not target:
        return ""
    for ev in events:
        ev_person = str(ev.get("person") or "").strip().lower()
        if not ev_person or (target not in ev_person and ev_person not in target):
            continue
        try:
            days_left = fn.days_until_annual_event(int(ev["month"]), int(ev["day"]))
        except (KeyError, TypeError, ValueError):
            continue
        if days_left <= 30:
            when = "Today!" if days_left == 0 else ("Tomorrow!" if days_left == 1 else f"in {days_left}d")
            kind = str(ev.get("event_type") or "Special Day").split(" ", 1)[-1]
            return f"{kind} {when}"
    return ""


def _match_avatar_for_person(person_name: str, people: list[dict]) -> str:
    """Return a matching contact photo/avatar URI for a calendar note."""
    target = (person_name or "").strip().lower()
    for p in people:
        pname = str(p.get("name") or "").strip().lower()
        if pname and (pname in target or target in pname):
            return sb.contact_photo_or_avatar_uri(p)
    return sb.relationship_avatar_uri(person_name)


def render_home(api_key, save_contacts, speak, tr, on_voice_shortcut=None):
    people = st.session_state.family_contacts
    events = st.session_state.family_events

    # Prominent "Call Someone" action right on the Home dashboard
    if people:
        first_idx = fn.next_person_to_call(people)
        if first_idx is not None:
            top_person = people[first_idx]
            top_digits = re.sub(r"\D", "", top_person.get("phone", ""))
            if len(top_digits) >= 10:
                top_tel = f"tel:{'+' if top_person['phone'].startswith('+') else ''}{top_digits}"
                st.link_button(
                    tr(
                        f"📞 Call Someone: ring {top_person['name']}",
                        f"📞 अभी बात करें: {top_person['name']} को फ़ोन लगाएँ",
                        f"📞 अबार बात करो: {top_person['name']} ने फोन लगावो",
                    ),
                    top_tel,
                    type="primary",
                    width="stretch",
                )

    # Upcoming birthdays & special dates as charming little calendar notes
    upcoming_events = []
    for ev in events:
        try:
            days_left = fn.days_until_annual_event(int(ev["month"]), int(ev["day"]))
        except (KeyError, TypeError, ValueError):
            continue
        if days_left <= 14:
            upcoming_events.append((days_left, ev))
    upcoming_events.sort(key=lambda pair: pair[0])

    if upcoming_events:
        st.markdown(sb.scrapbook_divider_html(tr("Upcoming special days", "आने वाले ख़ास दिन", "आवण वाळा खास दिन")), unsafe_allow_html=True)
        for days_left, ev in upcoming_events[:3]:
            when = "Today!" if days_left == 0 else ("Tomorrow!" if days_left == 1 else f"In {days_left} days")
            month_name = fn.MONTH_NAMES[int(ev["month"]) - 1]
            st.markdown(
                sb.birthday_note_html(
                    event_type=str(ev.get("event_type") or "🌼 Special Day"),
                    person=str(ev.get("person") or "Family"),
                    date_label=f"{month_name} {int(ev['day'])}",
                    when_label=when,
                    note=str(ev.get("note") or ""),
                    avatar_uri=_match_avatar_for_person(str(ev.get("person") or ""), people),
                ),
                unsafe_allow_html=True,
            )

    # Pending voice messages displayed like little incoming postcards
    pending_people = [(i, p) for i, p in enumerate(people) if p.get("pending")]
    if pending_people:
        st.markdown(sb.scrapbook_divider_html(tr("Postcards waiting for you", "आपके लिए आए संदेश", "थांरे सारू आया संदेसा")), unsafe_allow_html=True)
        for pi, pp in pending_people:
            st.markdown(
                sb.postcard_html(
                    badge=tr("Waiting for your reply", "जवाब का इंतज़ार", "जवाब री बाट"),
                    headline=tr(f"Voice note from {pp['name']}", f"{pp['name']} का संदेश", f"{pp['name']} रो संदेसो"),
                    body_text=str(pp["pending"]),
                    sender_name=pp["name"],
                    sender_avatar_uri=sb.contact_photo_or_avatar_uri(pp),
                    footer_note=tr("Tap below once you reply", "जवाब देकर नीचे दबाएँ", "जवाब दे'र नीचे दबावो"),
                    stamp_label="REPLY",
                    stamp_tint="#6B2737",
                ),
                unsafe_allow_html=True,
            )
            if st.button(tr(f"✅ I replied to {pp['name']}", f"✅ {pp['name']} को जवाब दे दिया", f"✅ {pp['name']} ने जवाब दे दीधो"), key=f"replied_{pi}", width="stretch"):
                pp["pending"] = ""
                save_contacts(people)
                st.rerun()

    st.markdown(
        sb.chapter_banner_html(
            tr("our favourite people", "हमारे प्यारे लोग", "आपणा प्यारा लोग"),
            tr("Whom would you like to talk to today?", "आज किससे बात करेंगे?", "आज किण सूं बात करोला?"),
            tr("Tap Call to ring them, or send a warm voice postcard.", "फ़ोन दबाकर बात करें या प्यारा संदेश भेजें।", "फोन दबा'र बात करो या प्यारो संदेसो भेजो।"),
        ),
        unsafe_allow_html=True,
    )

    if not people:
        st.markdown(
            sb.sticky_note_html(
                status_label=tr("Start your scrapbook", "अपनी किताब शुरू करें", "आपणी किताब सुरु करो"),
                title=tr("Add your first loved one", "अपने पहले प्यारे का नाम जोड़ें", "पैला आपणा रो नाम जोड़ो"),
                steps=[
                    tr("1. Choose your language above.", "1. ऊपर भाषा चुनें।", "1. ऊपर भासा चुणो।"),
                    tr("2. Add one family member below.", "2. नीचे एक अपने का नाम जोड़ें।", "2. नीचे एक आपणा रो नाम जोड़ो।"),
                    tr("3. Press Call anytime to talk.", "3. कभी भी फ़ोन दबाकर बात करें।", "3. कदी भी फोन दबा'र बात करो।"),
                ],
                tone="sage",
            ),
            unsafe_allow_html=True,
        )
        add_person(people, save_contacts)
        return

    # Gentle family connection reminder note
    ideas = [
        ("Ask what they ate today.", "पूछें, आज क्या खाया?", "पूछो, आज कांई जीम्या?"),
        ("Ask how their day was.", "पूछें, दिन कैसा रहा?", "पूछो, दिन कस्यो रह्यो?"),
        ("Tell them one old memory.", "एक पुरानी याद सुनाएँ।", "एक जूनी याद सुणावो।"),
    ]
    due_calls = [h for h in fn.upcoming_highlights(people, events) if h["kind"] == "call"]
    note_msg = due_calls[0]["text"] if due_calls else tr(*ideas[date.today().toordinal() % len(ideas)])
    st.markdown(
        sb.sticky_note_html(
            status_label=tr("A little reminder", "एक प्यारी याद", "एक प्यारी याद"),
            title=note_msg,
            tone="butter" if due_calls else "sage",
        ),
        unsafe_allow_html=True,
    )

    first = fn.next_person_to_call(people)
    for i in sorted(range(len(people)), key=lambda idx: idx != first):
        p = people[i]
        bday_lbl = _match_upcoming_event(p.get("name", ""), events)
        st.markdown(
            sb.contact_card_html(
                contact=p,
                is_star=(i == first),
                birthday_label=bday_lbl,
                has_pending_text=str(p.get("pending") or ""),
            ),
            unsafe_allow_html=True,
        )
        digits = re.sub(r"\D", "", p["phone"])
        if len(digits) >= 10:
            tel = f"tel:{'+' if p['phone'].startswith('+') else ''}{digits}"
            wa = digits if len(digits) > 10 else "91" + digits
            c_call, c_voice = st.columns(2)
            with c_call:
                st.link_button(tr("📞 Call", "📞 फ़ोन करें", "📞 फोन करो"), tel, type="primary", width="stretch")
            with c_voice:
                if on_voice_shortcut is not None:
                    st.button(
                        tr("💌 Voice note", "💌 आवाज़ संदेश", "💌 बोली संदेसो"),
                        key=f"voice_short_{i}",
                        width="stretch",
                        on_click=on_voice_shortcut,
                    )
                else:
                    st.link_button(tr("💬 WhatsApp", "💬 व्हाट्सऐप", "💬 व्हाट्सऐप"), f"https://wa.me/{wa}", width="stretch")
            b_wa, b_done = st.columns(2)
            with b_wa:
                st.link_button(tr("💬 WhatsApp", "💬 व्हाट्सऐप", "💬 व्हाट्सऐप"), f"https://wa.me/{wa}", width="stretch")
            with b_done:
                if st.button(tr("✅ We talked", "✅ बात हो गई", "✅ बात व्हेगी"), key=f"done_{i}", width="stretch"):
                    p["last_called"] = date.today().isoformat()
                    save_contacts(people)
                    st.rerun()
        else:
            st.warning(tr("The phone number is not complete.", "फ़ोन नंबर पूरा नहीं है।", "फोन नंबर पूरो कोनी।"))
            if st.button(tr("✅ We talked", "✅ बात हो गई", "✅ बात व्हेगी"), key=f"done_{i}", width="stretch"):
                p["last_called"] = date.today().isoformat()
                save_contacts(people)
                st.rerun()

        if not st.toggle(tr("More", "और देखें", "और देखो"), key=f"more_{i}"):
            continue

        with st.container(border=True):
            rel_idx = (
                sb.RELATIONSHIPS.index(p.get("relationship"))
                if p.get("relationship") in sb.RELATIONSHIPS
                else 0
            )
            e_col1, e_col2 = st.columns(2)
            with e_col1:
                new_rel = st.selectbox("Relationship", sb.RELATIONSHIPS, index=rel_idx, key=f"rel_{i}")
            with e_col2:
                new_nick = st.text_input(
                    "Personal label",
                    value=p.get("nickname", ""),
                    placeholder="e.g., My little sunshine",
                    key=f"nick_{i}",
                )
            if st.button("Save details", key=f"save_meta_{i}", width="stretch"):
                p["relationship"] = new_rel
                p["nickname"] = new_nick.strip()
                save_contacts(people)
                st.success("Saved!")
                st.rerun()

            with st.popover("📷 Add or change photo"):
                pic = st.file_uploader("Their photo", type=["png", "jpg", "jpeg"], key=f"pic_{i}")
                if pic is not None and st.button("Use photo", key=f"usepic_{i}"):
                    try:
                        p["photo"] = memories.shrink_photo(pic.getvalue(), 200)
                        save_contacts(people)
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))

            if st.button("💡 What can we talk about?", key=f"talk_{i}", width="stretch"):
                st.session_state[f"ideas_{i}"] = starters(p, api_key)
            for idea in st.session_state.get(f"ideas_{i}", []):
                st.markdown(f"- {html.escape(idea)}")
            if st.session_state.get(f"ideas_{i}") and st.button("🔊 Read these aloud", key=f"say_{i}"):
                speak(" ".join(st.session_state[f"ideas_{i}"]))
            with st.expander("📝 What did you talk about?"):
                capture(i, p, api_key, save_contacts)

    add_person(people, save_contacts)


def add_person(people, save_contacts):
    with st.expander("➕ Add a family member", expanded=not people):
        with st.form("add_person", clear_on_submit=False):
            c1, c2 = st.columns(2)
            with c1:
                name = st.text_input("Name · नाम", placeholder="e.g., Anusha")
                relationship = st.selectbox("Relationship · रिश्ता", sb.RELATIONSHIPS, index=1)
            with c2:
                phone = st.text_input("Phone with country code · फ़ोन", placeholder="98XXXXXXXX")
                nickname = st.text_input("Sweet label (optional)", placeholder="e.g., My little sunshine")
            if st.form_submit_button("✅ Save · सेव करें", type="primary", width="stretch"):
                if not name.strip() or len(re.sub(r"\D", "", phone)) < 10:
                    st.error("Please write the name and all 10 digits. नाम और पूरे 10 अंक लिखें।")
                    return
                people.append({
                    "name": name.strip(),
                    "phone": phone.strip(),
                    "relationship": relationship,
                    "nickname": nickname.strip(),
                    "memory_note": "",
                    "cadence": "Every week",
                    "last_called": "",
                })
                save_contacts(people)
                st.rerun()


def capture(i, person, api_key, save_contacts):
    """Optional note after a call. The user records it; calls are never recorded."""
    key = f"note_{i}"
    clip = st.audio_input("Say it (optional)", key=f"clip_{i}")
    if clip is not None and st.session_state.get(f"sig_{i}") != uh.audio_signature(clip.getvalue()):
        try:
            with st.spinner("Writing it down..."):
                st.session_state[key] = sc.dictate_message(audio_bytes=clip.getvalue(), language_code="hi-IN", api_key=api_key)["text"]
            st.session_state[f"sig_{i}"] = uh.audio_signature(clip.getvalue())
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
    """A relative's voice message: keep the original, show as a vintage postcard in my language."""
    st.markdown(
        sb.chapter_banner_html(
            "incoming postcard",
            "Listen to a voice message you received",
            "Upload a short voice clip (about 30 seconds or less) and we will turn it into a clear postcard in your language.",
        ),
        unsafe_allow_html=True,
    )
    up = st.file_uploader("Upload their voice message", type=["wav", "mp3", "m4a", "ogg", "opus"])
    people = st.session_state.family_contacts
    c_from, c_lang = st.columns(2)
    with c_from:
        sender = st.selectbox("Who sent it?", range(len(people)), format_func=lambda i: people[i]["name"]) if people else None
    with c_lang:
        mine = st.selectbox("I want to hear it in", list(LANGS), key="in_lang")
    if up is None:
        return

    sender_name = people[sender]["name"] if sender is not None else "Family"
    sender_avatar = sb.contact_photo_or_avatar_uri(people[sender]) if sender is not None else sb.relationship_avatar_uri("Family")

    st.markdown(
        sb.audio_banner_html(f"Original voice postcard from {sender_name}", "Tap Play below to hear their real voice"),
        unsafe_allow_html=True,
    )
    st.audio(up.getvalue(), format=up.type)

    if sender is not None and st.button("⏳ Remind me to reply", width="stretch"):
        people[sender]["pending"] = f"voice message received {date.today():%d %b}"
        save_contacts(people)
        st.success("Added as a postcard reminder on Home.")
    if st.button("💌 Open & Translate This Postcard", type="primary", width="stretch"):
        try:
            with st.spinner("Listening carefully and preparing your postcard..."):
                heard = sc.transcribe_audio(up.getvalue(), filename=up.name, mime_type=up.type, mode="transcribe", api_key=api_key)
                original = heard["transcript"] if isinstance(heard, dict) else heard
                translated = sc.translate_text(original, LANGS[mine], "auto", api_key=api_key)
            st.markdown(
                sb.postcard_html(
                    badge="Received voice postcard",
                    headline=f"Message in {mine}",
                    body_text=translated,
                    sender_name=sender_name,
                    sender_avatar_uri=sender_avatar,
                    lang_tag=mine,
                    footer_note=f"Original words: {original}",
                    stamp_label="HEAR",
                    stamp_tint="#294D68",
                ),
                unsafe_allow_html=True,
            )
            st.markdown(
                sb.audio_banner_html(f"Hear it slowly in {mine}", "Warm, clear playback"),
                unsafe_allow_html=True,
            )
            speak(translated, LANGS[mine])
        except sc.SarvamError as exc:
            st.error(f"{exc} Please play the original above.")
