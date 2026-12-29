"""Help Me Do This: a spoken request becomes a clearly tracked family note, prepared by a Cowork agent."""

import html
import json
import re
from datetime import date
from urllib.parse import quote

import streamlit as st

import sarvam_client as sc
import scrapbook as sb
import ui_helpers as uh

STATUS = {
    "new": ("🟡 Not sent yet", "🟡 अभी भेजा नहीं", "🟡 हाल भेज्यो कोनी"),
    "asked": ("🟠 Waiting for family", "🟠 परिवार का इंतज़ार", "🟠 घरवाळां री बाट"),
    "done": ("✅ Done", "✅ हो गया", "✅ व्हेग्यो"),
}
URGENT = r"chest pain|cannot breathe|can't breathe|fell down|bleeding|unconscious|सीने में दर्द|साँस नहीं|सांस नहीं|गिर गया|गिर गई|खून|बेहोश"
INSTRUCTIONS = (
    "A grandparent needs help. Do not contact anyone, buy, pay or book anything. Only prepare the request for a "
    'family member. Reply with JSON only: {"title": "...", "message": "...", "steps": ["..."]}. '
    "title is under 8 words, message is a short polite note from the grandparent to family, steps are at most 3 "
    "things the family member should do. Use the grandparent's language. Never add facts they did not say."
)


def parse_plan(reply, request):
    """Read the agent's JSON. Anything unreadable falls back to the person's own words."""
    plan = {"title": request[:60], "message": request, "steps": []}
    try:
        data = json.loads(reply[reply.index("{"): reply.rindex("}") + 1])
        plan["title"] = str(data.get("title") or plan["title"])[:80]
        plan["message"] = str(data.get("message") or request)[:700]
        plan["steps"] = [str(x)[:150] for x in data.get("steps") or []][:3]
    except (ValueError, TypeError, AttributeError):
        pass
    return plan


def _texts(node):
    if isinstance(node, dict):
        if isinstance(node.get("text"), str):
            yield node["text"]
        for value in node.values():
            yield from _texts(value)
    elif isinstance(node, list):
        for value in node:
            yield from _texts(value)


def ask_cowork(agent_id, request, api_key):
    """Run one turn of the family's Cowork agent and return its reply text."""
    try:
        from sarvam_managed_agents import SarvamManagedAgents

        client = SarvamManagedAgents(api_key=sc.get_api_key(api_key))
        session = client.agents.sessions.create(agent_id=agent_id, title="GharSaathi help request")
        turn = client.agents.sessions.turns.create(
            id=session.id, input=f"{INSTRUCTIONS}\n\nRequest: {request}", wait=True, max_wait=90
        )
        if str(turn.status) != "completed":
            raise sc.SarvamError(f"Cowork stopped with status: {turn.status}")
        detail = client.agents.sessions.turns.get(session.id, turn.id)
        return "".join(_texts(detail.model_dump(mode="json").get("output")))
    except sc.SarvamError:
        raise
    except Exception as exc:  # the SDK raises many types; the request must never be lost
        raise sc.SarvamError(f"Cowork could not be reached ({type(exc).__name__}).") from exc


def clean_requests(items):
    """Validate requests read back from the phone."""
    out = []
    for r in items if isinstance(items, list) else []:
        if isinstance(r, dict) and r.get("message"):
            out.append({
                "title": str(r.get("title") or "")[:80], "message": str(r["message"])[:700],
                "steps": [str(x)[:150] for x in r.get("steps") or []][:3],
                "status": r.get("status") if r.get("status") in STATUS else "new",
                "date": str(r.get("date") or "")[:10],
            })
    return out[-10:]


def render(api_key, agent_id, tr, speak, lang_code):
    st.markdown(
        sb.chapter_banner_html(
            tr("family helper note", "परिवार के लिए नोट", "घरवाळां सारू नोट"),
            tr("Help me do this", "यह काम करने में मदद करो", "आ काम करण में मदद करो"),
            tr(
                "Speak what you need. We pin a neat little note for your family and never pay, order, or book anything.",
                "बोलकर बताइए क्या चाहिए। हम परिवार के लिए एक साफ नोट रख देंगे।",
                "बोल'र बतावो कांई चावे। म्हे घरवाळां सारू साफ नोट राख देवांला।",
            ),
        ),
        unsafe_allow_html=True,
    )
    clip = st.audio_input(tr("🎤 Tell me what you need", "🎤 बताइए क्या चाहिए", "🎤 बतावो कांई चावे"))
    if clip is not None:
        sig = uh.audio_signature(clip.getvalue())
        if st.session_state.get("help_sig") != sig:
            try:
                with st.spinner(tr("Listening carefully...", "सुन रहे हैं...", "सुण रिया हां...")):
                    st.session_state.help_text = sc.dictate_message(audio_bytes=clip.getvalue(), language_code=lang_code, api_key=api_key)["text"]
                st.session_state.help_sig = sig
            except sc.SarvamError as exc:
                st.error(f"{exc} " + tr("You can type below.", "नीचे लिख सकते हैं।", "नीचे लिख सको।"))
    text = st.text_area(tr("Is this right?", "क्या यह सही है?", "कांई आ सही है?"), key="help_text", max_chars=500)
    if re.search(URGENT, text, flags=re.IGNORECASE):
        st.markdown(
            sb.caution_note_html(
                html.escape(tr("🚨 Emergency! If this is urgent, call now.", "🚨 आपात स्थिति! अभी फ़ोन करें।", "🚨 जरूरी बात! अबार फोन करो।")),
                body_html=html.escape(tr("Tap the button below to dial 112 right away.", "नीचे दबाकर तुरंत 112 मिलाएँ।", "नीचे दबा'र तुरंत 112 मिलावो।")),
                level="danger",
            ),
            unsafe_allow_html=True,
        )
        st.link_button("📞 112", "tel:112", type="primary", width="stretch")
    if text.strip() and st.button(tr("🙏 Yes, pin this note for family", "🙏 हाँ, परिवार के लिए नोट रखें", "🙏 हां, घरवाळां सारू नोट राखो"), type="primary", width="stretch"):
        reply = ""
        if agent_id:
            try:
                with st.spinner(tr("Getting your note ready...", "तैयार कर रहे हैं...", "त्यार कर रिया हां...")):
                    reply = ask_cowork(agent_id, text.strip(), api_key)
            except sc.SarvamError:
                st.warning(tr("I saved your own words. You can still send them.", "आपके शब्द रख लिए हैं। इन्हें भेज सकते हैं।", "थांरा सबद राख लीधा। अ भेज सको।"))
        plan = parse_plan(reply, text.strip())
        st.session_state.requests = (st.session_state.requests + [{**plan, "status": "new", "date": date.today().isoformat()}])[-10:]

    if st.session_state.requests:
        st.markdown(sb.scrapbook_divider_html(tr("Your pinned family notes", "आपके रखे हुए नोट", "थांरा राख्या नोट")), unsafe_allow_html=True)

    tone_by_status = {"new": "butter", "asked": "peach", "done": "sage"}
    for i in reversed(range(len(st.session_state.requests))):
        r = st.session_state.requests[i]
        is_done = r["status"] == "done"
        st.markdown(
            sb.sticky_note_html(
                status_label=tr(*STATUS[r["status"]]),
                title=r["title"],
                message=r["message"],
                steps=r["steps"],
                tone=tone_by_status.get(r["status"], "butter"),
                date_str=r.get("date", ""),
                done=is_done,
            ),
            unsafe_allow_html=True,
        )
        if is_done:
            continue
        col_a, col_b = st.columns(2)
        with col_a:
            if st.button(tr("🔊 Hear it", "🔊 सुनें", "🔊 सुणो"), key=f"req_hear_{i}", width="stretch"):
                speak(r["message"])
        with col_b:
            st.link_button(tr("💬 Send to family", "💬 परिवार को भेजें", "💬 घरवाळां ने भेजो"), "https://wa.me/?text=" + quote(r["message"]), width="stretch")
        col_c, col_d = st.columns(2)
        with col_c:
            if r["status"] == "new" and st.button(tr("I sent it", "मैंने भेज दिया", "म्हें भेज दीधो"), key=f"req_sent_{i}", width="stretch"):
                r["status"] = "asked"
                st.rerun()
        with col_d:
            if st.button(tr("✅ It is done", "✅ काम हो गया", "✅ काम व्हेग्यो"), key=f"req_done_{i}", width="stretch"):
                r["status"] = "done"
                st.rerun()
