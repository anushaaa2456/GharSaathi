"""Scrapbook design system for GharSaathi.

Provides a unified vintage family-scrapbook palette, handcrafted vector
illustrations (encoded as data URIs for safe rendering in Streamlit),
reusable card builders, and the main elderly-friendly CSS stylesheet.

Every user-provided string is escaped with html.escape() before rendering.
"""

from __future__ import annotations

import base64
import html
import re
from typing import Any

# Soft vintage scrapbook colour palette (high-contrast inks for older eyes)
PALETTE = {
    "cream": "#FAF3E6",
    "ivory": "#FFFDF8",
    "paper": "#F5EBDA",
    "paper_deep": "#EADBC2",
    "dusty_pink": "#E9C8CB",
    "rose_ink": "#6B2737",
    "peach": "#F5D9C4",
    "terracotta": "#B85D43",
    "terracotta_dark": "#8E3E2A",
    "sage": "#C9D7C2",
    "sage_deep": "#4A6447",
    "olive": "#6B7254",
    "lavender": "#E1DAEB",
    "lavender_ink": "#4A3A63",
    "powder_blue": "#CEE0EC",
    "blue_ink": "#294D68",
    "butter": "#F8E8BA",
    "brown": "#3B261C",
    "brown_soft": "#62463A",
    "burgundy": "#6B2737",
    "border": "#DFCCB0",
    "danger_bg": "#FDF2F2",
    "danger_border": "#B91C1C",
    "danger_ink": "#7F1D1D",
    "safe_bg": "#EFF6EE",
    "safe_border": "#4A7C49",
    "safe_ink": "#1E4620",
    "amber_bg": "#FEF7E1",
    "amber_border": "#C27803",
    "amber_ink": "#6C3E00",
}

RELATIONSHIPS = [
    "Family",
    "Daughter",
    "Son",
    "Granddaughter",
    "Grandson",
    "Sister",
    "Brother",
    "Spouse",
    "Niece / Nephew",
    "Friend",
]


def _svg_data_uri(svg: str) -> str:
    """Encode a clean SVG string as a base64 data URI for safe <img> embedding."""
    compact = re.sub(r"\s+", " ", svg.strip())
    encoded = base64.b64encode(compact.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def _relationship_style(relationship: str, seed_text: str) -> tuple[str, str, str]:
    """Pick muted pastel circle background, stroke colour, and tiny motif icon."""
    rel = (relationship or "").lower()
    if any(k in rel for k in ("daughter", "beti", "sister", "behen", "nani", "dadi", "mother", "mom", "mausi", "bua", "niece")):
        return PALETTE["dusty_pink"], PALETTE["burgundy"], "flower"
    if any(k in rel for k in ("grand", "pota", "poti", "naati", "kid", "child")):
        return PALETTE["butter"], "#8A5A10", "star"
    if any(k in rel for k in ("son", "beta", "brother", "bhai", "father", "papa", "nephew", "uncle", "mama", "chacha")):
        return PALETTE["powder_blue"], PALETTE["blue_ink"], "leaf"
    if any(k in rel for k in ("spouse", "wife", "husband", "partner")):
        return PALETTE["peach"], PALETTE["terracotta_dark"], "heart"
    if "friend" in rel:
        return PALETTE["sage"], PALETTE["sage_deep"], "tea"
    # Deterministic gentle pastel fallback based on name
    choices = [
        (PALETTE["peach"], PALETTE["terracotta_dark"], "heart"),
        (PALETTE["sage"], PALETTE["sage_deep"], "leaf"),
        (PALETTE["dusty_pink"], PALETTE["burgundy"], "flower"),
        (PALETTE["lavender"], PALETTE["lavender_ink"], "star"),
        (PALETTE["powder_blue"], PALETTE["blue_ink"], "tea"),
    ]
    idx = sum(ord(ch) for ch in (seed_text or "F")) % len(choices)
    return choices[idx]


def relationship_initials(name: str) -> str:
    """Return 1 or 2 clean uppercase initials without inventing appearance."""
    parts = [p for p in re.split(r"\s+", (name or "").strip()) if p]
    if not parts:
        return "F"
    if len(parts) == 1:
        return parts[0][:1].upper()
    return (parts[0][:1] + parts[-1][:1]).upper()


def relationship_icon(relationship: str) -> str:
    """Small friendly icon cue paired with relationship text."""
    rel = (relationship or "").lower()
    if any(k in rel for k in ("daughter", "granddaughter", "sister", "mother", "mausi", "bua", "niece")):
        return "🌸"
    if any(k in rel for k in ("son", "grandson", "brother", "father", "mama", "chacha", "nephew")):
        return "🌿"
    if any(k in rel for k in ("spouse", "wife", "husband")):
        return "💗"
    if "friend" in rel:
        return "☕"
    return "💛"


def relationship_avatar_uri(name: str, relationship: str = "") -> str:
    """Generate a soft illustrated vintage circular avatar placeholder (no invented faces)."""
    bg, ink, motif = _relationship_style(relationship, name)
    initials = html.escape(relationship_initials(name))
    motif_svg = {
        "flower": (
            f'<g transform="translate(80,26)" fill="{ink}" opacity="0.65">'
            '<circle cx="0" cy="-6" r="4"/><circle cx="6" cy="0" r="4"/>'
            '<circle cx="0" cy="6" r="4"/><circle cx="-6" cy="0" r="4"/>'
            '<circle cx="0" cy="0" r="3" fill="#FFFDF8"/></g>'
        ),
        "heart": (
            f'<path transform="translate(74,20) scale(0.85)" d="M10 18s-8-5.1-8-10.5C2 4.4 4.5 2 7.2 2'
            f'c1.6 0 2.8.9 2.8.9S11.2 2 12.8 2C15.5 2 18 4.4 18 7.5 18 12.9 10 18 10 18z" '
            f'fill="{ink}" opacity="0.6"/>'
        ),
        "star": (
            f'<path transform="translate(72,18) scale(0.9)" d="M10 1l2.6 5.6L19 7.5l-4.5 4.2 1.1 6.3L10 14.9'
            f' 4.4 18l1.1-6.3L1 7.5l6.4-.9L10 1z" fill="{ink}" opacity="0.6"/>'
        ),
        "leaf": (
            f'<g transform="translate(73,19)" fill="none" stroke="{ink}" stroke-width="2" opacity="0.65">'
            '<path d="M2 16C2 7 9 2 17 2c0 8-5 15-15 14z"/><path d="M2 16L13 6"/></g>'
        ),
        "tea": (
            f'<g transform="translate(72,20)" fill="none" stroke="{ink}" stroke-width="2" stroke-linecap="round" opacity="0.65">'
            '<rect x="2" y="6" width="12" height="9" rx="2"/><path d="M14 8h2a2 2 0 010 4h-2"/>'
            '<path d="M6 3v2M10 2v3"/></g>'
        ),
    }.get(motif, "")
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 110 110" width="110" height="110">'
        f'<circle cx="55" cy="55" r="52" fill="{bg}" stroke="#FFFDF8" stroke-width="5"/>'
        f'<circle cx="55" cy="55" r="46" fill="none" stroke="{ink}" stroke-width="1.4" stroke-dasharray="4 4" opacity="0.45"/>'
        f'<text x="55" y="66" text-anchor="middle" font-family="Fraunces, Georgia, serif" '
        f'font-size="36" font-weight="700" fill="{ink}">{initials}</text>'
        f'{motif_svg}'
        f'</svg>'
    )
    return _svg_data_uri(svg)


def contact_photo_or_avatar_uri(contact: dict[str, Any]) -> str:
    """Return the contact's uploaded photo data URI, or a soft illustrated avatar."""
    photo = str(contact.get("photo") or "")
    if photo.startswith("/9j/") and re.fullmatch(r"[A-Za-z0-9+/=]+", photo):
        return f"data:image/jpeg;base64,{photo}"
    return relationship_avatar_uri(str(contact.get("name") or ""), str(contact.get("relationship") or ""))


def postage_stamp_uri(label: str = "LOVE", sub: str = "POST", tint: str = "#B85D43") -> str:
    """Small perforated vintage postage stamp illustration."""
    safe_label = html.escape(label[:8])
    safe_sub = html.escape(sub[:8])
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 88 104" width="88" height="104">'
        '<rect x="4" y="4" width="80" height="96" rx="4" fill="#FFFDF8" stroke="#DFCCB0" stroke-width="2" stroke-dasharray="5 3"/>'
        f'<rect x="11" y="11" width="66" height="82" rx="2" fill="#FAF3E6" stroke="{tint}" stroke-width="1.8"/>'
        f'<circle cx="44" cy="46" r="18" fill="{tint}" opacity="0.16"/>'
        f'<path d="M44 58s-12-7.6-12-15.4C32 38 35.6 35 39.4 35c2.2 0 3.9 1.2 4.6 2.4.7-1.2 2.4-2.4 4.6-2.4C52.4 35 56 38 56 42.6 56 50.4 44 58 44 58z" fill="{tint}" opacity="0.88"/>'
        f'<text x="44" y="75" text-anchor="middle" font-family="Nunito, sans-serif" font-size="10.5" font-weight="800" fill="{tint}" letter-spacing="1">{safe_label}</text>'
        f'<text x="44" y="87" text-anchor="middle" font-family="Georgia, serif" font-size="8.5" fill="#62463A" letter-spacing="1.2">{safe_sub}</text>'
        '</svg>'
    )
    return _svg_data_uri(svg)


def flower_sprig_uri() -> str:
    """Delicate terracotta + sage floral corner doodle."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 90 90" width="90" height="90">'
        '<g fill="none" stroke="#557153" stroke-width="2.4" stroke-linecap="round">'
        '<path d="M18 76 C28 56, 44 38, 66 20"/>'
        '<path d="M34 56 C24 52, 20 44, 24 38 C31 40, 36 47, 34 56z" fill="#C9D7C2"/>'
        '<path d="M46 44 C56 44, 62 49, 60 56 C52 56, 46 50, 46 44z" fill="#C9D7C2"/>'
        '</g>'
        '<g transform="translate(65,20)">'
        '<circle cx="0" cy="-9" r="7" fill="#E9C8CB"/>'
        '<circle cx="9" cy="-2" r="7" fill="#E9C8CB"/>'
        '<circle cx="6" cy="8" r="7" fill="#F5D9C4"/>'
        '<circle cx="-6" cy="8" r="7" fill="#F5D9C4"/>'
        '<circle cx="-9" cy="-2" r="7" fill="#E9C8CB"/>'
        '<circle cx="0" cy="0" r="5" fill="#B85D43"/>'
        '</g>'
        '<circle cx="24" cy="24" r="4.5" fill="#F8E8BA" stroke="#C27803" stroke-width="1.2"/>'
        '</svg>'
    )
    return _svg_data_uri(svg)


def home_illustration_uri() -> str:
    """Cozy handcrafted SVG illustration for the Home opening scrapbook page.

    Depicts a sunlit table with two framed keepsake photos, a steaming cup
    of chai, a sealed airmail envelope, a marigold blossom, and tiny hearts.
    """
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 190" width="560" height="190">'
        '<defs>'
        '<linearGradient id="desk" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#FAF3E6"/><stop offset="100%" stop-color="#F2E4CE"/></linearGradient>'
        '</defs>'
        '<rect width="560" height="190" rx="18" fill="url(#desk)"/>'
        # Soft sunlit window rays
        '<circle cx="465" cy="48" r="68" fill="#F8E8BA" opacity="0.45"/>'
        '<circle cx="110" cy="40" r="48" fill="#E9C8CB" opacity="0.28"/>'
        '<circle cx="300" cy="175" r="95" fill="#C9D7C2" opacity="0.22"/>'
        # Botanical sprig left
        '<g fill="none" stroke="#557153" stroke-width="2.5" stroke-linecap="round">'
        '<path d="M40 164 C52 132, 66 102, 82 62"/>'
        '<path d="M54 134 C38 128, 34 114, 42 106 C50 112, 56 122, 54 134z" fill="#C9D7C2"/>'
        '<path d="M64 108 C82 108, 90 118, 84 126 C74 126, 66 118, 64 108z" fill="#C9D7C2"/>'
        '<path d="M72 84 C58 76, 56 64, 64 58 C72 64, 76 74, 72 84z" fill="#C9D7C2"/>'
        '</g>'
        '<g transform="translate(83,56)">'
        '<circle cx="0" cy="-9" r="7" fill="#E9C8CB"/><circle cx="9" cy="-2" r="7" fill="#F5D9C4"/>'
        '<circle cx="6" cy="8" r="7" fill="#E9C8CB"/><circle cx="-6" cy="8" r="7" fill="#F5D9C4"/>'
        '<circle cx="-9" cy="-2" r="7" fill="#E9C8CB"/><circle cx="0" cy="0" r="5" fill="#B85D43"/>'
        '</g>'
        # Left tilted Polaroid keepsake
        '<g transform="translate(115,34) rotate(-6)">'
        '<rect x="0" y="0" width="96" height="114" rx="4" fill="#FFFDF8" stroke="#DFCCB0" stroke-width="2"/>'
        '<rect x="9" y="9" width="78" height="72" rx="2" fill="#CEE0EC"/>'
        '<path d="M9 66 Q30 44 50 60 T87 54 L87 81 L9 81 Z" fill="#9BB696"/>'
        '<circle cx="66" cy="28" r="10" fill="#F8E8BA"/>'
        '<rect x="26" y="-8" width="44" height="14" rx="2" fill="#E9C8CB" opacity="0.82"/>'
        '<path d="M48 99s-7-4.5-7-9c0-2.5 2-4.2 4-4.2 1.3 0 2.4.7 3 1.5.6-.8 1.7-1.5 3-1.5 2 0 4 1.7 4 4.2 0 4.5-7 9-7 9z" fill="#B85D43" opacity="0.75"/>'
        '</g>'
        # Center upright vintage envelope / postcard
        '<g transform="translate(228,48) rotate(3)">'
        '<rect x="0" y="0" width="128" height="86" rx="6" fill="#FFFDF8" stroke="#DFCCB0" stroke-width="2"/>'
        '<rect x="5" y="5" width="118" height="76" rx="4" fill="none" stroke="#B85D43" stroke-width="1.5" stroke-dasharray="6 5" opacity="0.45"/>'
        '<path d="M4 6 L64 52 L124 6" fill="#F5D9C4" opacity="0.55"/>'
        '<path d="M4 6 L64 52 L124 6" fill="none" stroke="#DFCCB0" stroke-width="2"/>'
        '<circle cx="64" cy="48" r="12" fill="#B85D43"/>'
        '<path d="M64 54s-6-3.8-6-7.6c0-2 1.6-3.4 3.3-3.4 1.1 0 2 .6 2.7 1.3.7-.7 1.6-1.3 2.7-1.3 1.7 0 3.3 1.4 3.3 3.4 0 3.8-6 7.6-6 7.6z" fill="#FFFDF8"/>'
        '<rect x="96" y="13" width="20" height="24" rx="2" fill="#E1DAEB" stroke="#4A3A63" stroke-width="1" stroke-dasharray="2 2"/>'
        '</g>'
        # Small teacup on right
        '<g transform="translate(392,76)">'
        '<ellipse cx="42" cy="70" rx="52" ry="12" fill="#FFFDF8" stroke="#DFCCB0" stroke-width="2"/>'
        '<path d="M12 24 h58 v26 c0 16 -13 24 -29 24 s-29 -8 -29 -24 z" fill="#FFFDF8" stroke="#B85D43" stroke-width="2.5"/>'
        '<ellipse cx="41" cy="24" rx="29" ry="7" fill="#C2845A"/>'
        '<path d="M70 32 h8 c9 0 11 18 0 20 h-9" fill="none" stroke="#B85D43" stroke-width="2.5"/>'
        '<path d="M24 44 c6 6 28 6 34 0" fill="none" stroke="#E9C8CB" stroke-width="3" stroke-linecap="round"/>'
        # Gentle steam curls
        '<path d="M30 12 c-4 -8 4 -12 0 -20" fill="none" stroke="#B85D43" stroke-width="2" stroke-linecap="round" opacity="0.5"/>'
        '<path d="M44 10 c-4 -8 4 -12 0 -20" fill="none" stroke="#B85D43" stroke-width="2" stroke-linecap="round" opacity="0.45"/>'
        '<path d="M58 13 c-4 -7 4 -11 0 -18" fill="none" stroke="#B85D43" stroke-width="2" stroke-linecap="round" opacity="0.4"/>'
        '</g>'
        # Scattered little heart and blossom accents
        '<path d="M206 38s-5-3.2-5-6.2c0-1.7 1.3-2.9 2.7-2.9.9 0 1.8.5 2.3 1.1.5-.6 1.4-1.1 2.3-1.1 1.4 0 2.7 1.2 2.7 2.9 0 3-5 6.2-5 6.2z" fill="#C47B84" opacity="0.8"/>'
        '<circle cx="372" cy="40" r="6" fill="#F5D9C4"/><circle cx="372" cy="40" r="2.2" fill="#B85D43"/>'
        '<circle cx="514" cy="144" r="7" fill="#E9C8CB"/><circle cx="514" cy="144" r="2.5" fill="#6B2737"/>'
        '<path d="M180 158 Q280 172 380 156" fill="none" stroke="#B85D43" stroke-width="1.6" stroke-dasharray="4 6" opacity="0.45"/>'
        # Little handwritten flourish line under shelf
        '<rect x="26" y="164" width="508" height="4" rx="2" fill="#DFCCB0" opacity="0.6"/>'
        '</svg>'
    )
    return _svg_data_uri(svg)


def memory_category(tags: str = "", title: str = "") -> tuple[str, str]:
    """Return a cute illustrated icon + short category label for a memory card."""
    hay = f"{tags} {title}".lower()
    if any(k in hay for k in ("wedding", "shaadi", "byaw", "anniversary", "marriage", "ब्याव", "शादी")):
        return "💍", "Wedding & Love"
    if any(k in hay for k in ("diwali", "holi", "festival", "eid", "rakhi", "christmas", "puja", "त्योहार", "दिवाली")):
        return "🪔", "Festival"
    if any(k in hay for k in ("childhood", "school", "village", "bachpan", "बचपन", "गाँव")):
        return "🌼", "Childhood"
    if any(k in hay for k in ("story", "वात", "कहानी")):
        return "📖", "Today's Story"
    if any(k in hay for k in ("birthday", "cake", "janamdin", "जन्मदिन")):
        return "🎂", "Birthday"
    if any(k in hay for k in ("trip", "travel", "train", "yatra", "journey")):
        return "🧳", "Journey"
    return "💛", "Family Memory"


def hero_html(lang_short: str, subtitle_text: str) -> str:
    """Opening scrapbook album cover header."""
    stamp_uri = postage_stamp_uri("HOME", "FAMILY", PALETTE["terracotta"])
    sprig_uri = flower_sprig_uri()
    return (
        '<div class="sb-hero">'
        f'<img class="sb-hero-sprig" src="{sprig_uri}" alt="" />'
        f'<img class="sb-hero-stamp" src="{stamp_uri}" alt="" />'
        '<div class="sb-corner sb-corner-tl"></div>'
        '<div class="sb-corner sb-corner-tr"></div>'
        '<div class="sb-corner sb-corner-bl"></div>'
        '<div class="sb-corner sb-corner-br"></div>'
        '<div class="sb-hero-kicker">a little family scrapbook &bull; made with love</div>'
        '<h1>🏡 GharSaathi</h1>'
        f'<p>{html.escape(subtitle_text)} <strong>{html.escape(lang_short)}</strong>.</p>'
        '</div>'
    )


def chapter_banner_html(kicker: str, heading: str, hint: str = "") -> str:
    """Consistent scrapbook chapter header with washi-tape label."""
    hint_block = f'<p class="sb-chapter-hint">{html.escape(hint)}</p>' if hint else ""
    return (
        '<div class="sb-chapter">'
        f'<span class="sb-tape-pill">{html.escape(kicker)}</span>'
        f'<h2 class="sb-chapter-title">{html.escape(heading)}</h2>'
        f'{hint_block}'
        '</div>'
    )


def home_welcome_html(
    greeting: str,
    greeting_icon: str,
    called_week: int,
    total_people: int,
    waiting_reqs: int,
    upcoming_birthdays: int,
    pending_msgs: int,
    tr_corner: str,
) -> str:
    """Opening scrapbook Home showcase with warm illustration and family snapshot."""
    ill_uri = home_illustration_uri()
    chips = []
    if total_people:
        chips.append(f'<span class="sb-mini-chip sb-chip-sage">📞 {called_week} talked this week</span>')
    if upcoming_birthdays:
        chips.append(f'<span class="sb-mini-chip sb-chip-peach">🎂 {upcoming_birthdays} special date{"s" if upcoming_birthdays != 1 else ""} soon</span>')
    if pending_msgs:
        chips.append(f'<span class="sb-mini-chip sb-chip-pink">💌 {pending_msgs} postcard{"s" if pending_msgs != 1 else ""} waiting</span>')
    if waiting_reqs:
        chips.append(f'<span class="sb-mini-chip sb-chip-butter">📌 {waiting_reqs} open request{"s" if waiting_reqs != 1 else ""}</span>')
    chips_html = f'<div class="sb-mini-chips">{"".join(chips)}</div>' if chips else ""
    return (
        '<div class="sb-home-cover">'
        '<div class="sb-tape sb-tape-pink"></div>'
        f'<div class="sb-hand-kicker">{html.escape(tr_corner)}</div>'
        f'<h2 class="sb-home-greeting">{greeting_icon} {html.escape(greeting)}</h2>'
        f'<div class="sb-home-frame"><img src="{ill_uri}" alt="Warm family desk with keepsake photos, a cup of chai, a sealed letter, and a marigold sprig" /></div>'
        f'{chips_html}'
        '</div>'
    )


def contact_card_html(
    contact: dict[str, Any],
    is_star: bool = False,
    birthday_label: str = "",
    has_pending_text: str = "",
) -> str:
    """Personalised scrapbook photo card for a family member."""
    name = str(contact.get("name") or "Family")
    rel = str(contact.get("relationship") or "").strip()
    nickname = str(contact.get("nickname") or "").strip()
    memory_note = str(contact.get("memory_note") or "").strip()
    last_called = str(contact.get("last_called") or "").strip()
    avatar_uri = contact_photo_or_avatar_uri(contact)

    rel_badge = (
        f'<span class="sb-rel-pill">{relationship_icon(rel)} {html.escape(rel)}</span>'
        if rel
        else ""
    )
    star_sticker = (
        '<span class="sb-miss-sticker">⭐ Someone misses you</span>'
        if is_star
        else ""
    )
    hand_label = nickname or memory_note
    hand_html = (
        f'<div class="sb-contact-hand">“{html.escape(hand_label)}”</div>'
        if hand_label
        else ""
    )
    extra_note = (
        f'<div class="sb-contact-note">Remember: {html.escape(memory_note)}</div>'
        if nickname and memory_note
        else ""
    )
    last_html = (
        f'<span class="sb-stamp-date">Last talked: {html.escape(last_called)}</span>'
        if last_called
        else '<span class="sb-stamp-date sb-stamp-soft">Ready for a hello</span>'
    )
    bday_html = (
        f'<span class="sb-occasion-pill">🎂 {html.escape(birthday_label)}</span>'
        if birthday_label
        else ""
    )
    pending_html = (
        f'<div class="sb-pending-ribbon">💌 Waiting for your reply: {html.escape(has_pending_text)}</div>'
        if has_pending_text
        else ""
    )
    tilt_class = "sb-card-star" if is_star else ""
    return (
        f'<div class="sb-contact-card {tilt_class}">'
        '<div class="sb-tape sb-tape-sage"></div>'
        f'{star_sticker}'
        '<div class="sb-contact-top">'
        f'<div class="sb-avatar-frame"><img src="{avatar_uri}" alt="{html.escape(name)}" /></div>'
        '<div class="sb-contact-info">'
        f'<div class="sb-contact-name">{html.escape(name)}</div>'
        f'<div class="sb-pill-row">{rel_badge}{bday_html}</div>'
        f'{hand_html}'
        '</div>'
        '</div>'
        f'{extra_note}'
        f'<div class="sb-contact-meta">{last_html}</div>'
        f'{pending_html}'
        '</div>'
    )


def birthday_note_html(
    event_type: str,
    person: str,
    date_label: str,
    when_label: str,
    note: str = "",
    avatar_uri: str = "",
) -> str:
    """Little calendar-note card pinned for birthdays and anniversaries."""
    is_today = "TODAY" in when_label.upper() or "Today" in when_label
    today_cls = " sb-cal-today" if is_today else ""
    parts = date_label.split(" ", 1)
    cal_month = html.escape(parts[0][:3].upper()) if parts else "DAY"
    cal_day = html.escape(parts[1]) if len(parts) > 1 else ""
    avatar_html = (
        f'<img class="sb-cal-avatar" src="{avatar_uri}" alt="{html.escape(person)}" />'
        if avatar_uri
        else ""
    )
    note_html = f'<div class="sb-cal-note">“{html.escape(note)}”</div>' if note else ""
    return (
        f'<div class="sb-cal-card{today_cls}">'
        '<div class="sb-cal-holes"><span></span><span></span></div>'
        '<div class="sb-cal-row">'
        f'<div class="sb-cal-badge"><div class="sb-cal-mon">{cal_month}</div><div class="sb-cal-day">{cal_day}</div></div>'
        '<div class="sb-cal-body">'
        f'<div class="sb-cal-title">{html.escape(event_type)}: {html.escape(person)}</div>'
        f'<div class="sb-cal-when">{html.escape(when_label)}</div>'
        f'{note_html}'
        '</div>'
        f'{avatar_html}'
        '</div>'
        '</div>'
    )


def postcard_html(
    badge: str,
    headline: str,
    body_text: str,
    sender_name: str = "",
    sender_avatar_uri: str = "",
    lang_tag: str = "",
    footer_note: str = "",
    stamp_label: str = "VOICE",
    stamp_tint: str = "#B85D43",
) -> str:
    """Vintage airmail postcard for Voice Bridge messages & voice letters."""
    stamp_uri = postage_stamp_uri(stamp_label, "POST", stamp_tint)
    sender_block = ""
    if sender_name:
        av = f'<img src="{sender_avatar_uri}" alt="{html.escape(sender_name)}" />' if sender_avatar_uri else ""
        sender_block = (
            f'<div class="sb-pc-sender">{av}'
            f'<div><div class="sb-pc-from">From</div>'
            f'<div class="sb-pc-name">{html.escape(sender_name)}</div></div></div>'
        )
    lang_pill = f'<span class="sb-lang-pill">🗣️ {html.escape(lang_tag)}</span>' if lang_tag else ""
    footer_html = f'<div class="sb-pc-footer">{html.escape(footer_note)}</div>' if footer_note else ""
    return (
        '<div class="sb-postcard">'
        '<div class="sb-pc-stripe"></div>'
        '<div class="sb-pc-inner">'
        f'<img class="sb-pc-stamp" src="{stamp_uri}" alt="" />'
        '<div class="sb-pc-top">'
        f'<span class="sb-hand-tag">{html.escape(badge)}</span>'
        f'{lang_pill}'
        '</div>'
        f'{sender_block}'
        f'<div class="sb-pc-headline">{html.escape(headline)}</div>'
        f'<div class="sb-pc-body">{html.escape(body_text)}</div>'
        f'{footer_html}'
        '</div>'
        '</div>'
    )


def audio_banner_html(label: str, sublabel: str = "") -> str:
    """Warm listening banner with subtle CSS waveform bars."""
    sub = f'<div class="sb-audio-sub">{html.escape(sublabel)}</div>' if sublabel else ""
    bars = "".join('<span class="sb-wave-bar"></span>' for _ in range(9))
    return (
        '<div class="sb-audio-banner">'
        f'<div class="sb-waveform" aria-hidden="true">{bars}</div>'
        f'<div class="sb-audio-copy"><div class="sb-audio-label">{html.escape(label)}</div>{sub}</div>'
        '</div>'
    )


def polaroid_html(
    image_b64: str,
    title: str,
    year: str = "",
    story: str = "",
    tags: str = "",
    index: int = 0,
    compact: bool = True,
) -> str:
    """Polaroid photo frame with subtle alternating tilt, washi tape, and handwritten caption."""
    tilts = ["sb-tilt-l", "sb-tilt-r", "sb-tilt-s", "sb-tilt-r2"]
    tapes = ["sb-tape-pink", "sb-tape-sage", "sb-tape-blue", "sb-tape-butter"]
    tilt_cls = tilts[index % len(tilts)]
    tape_cls = tapes[index % len(tapes)]
    cat_icon, cat_label = memory_category(tags, title)
    year_html = f'<span class="sb-pol-year">{html.escape(year)}</span>' if year else ""
    snippet = story[:140] + ("..." if compact and len(story) > 140 else "")
    story_html = f'<p class="sb-pol-story">{html.escape(snippet)}</p>' if snippet else ""
    return (
        f'<div class="sb-polaroid {tilt_cls}">'
        f'<div class="sb-tape {tape_cls}"></div>'
        f'<div class="sb-pol-img-wrap"><img src="data:image/jpeg;base64,{image_b64}" alt="{html.escape(title)}" /></div>'
        '<div class="sb-pol-meta">'
        f'<span class="sb-cat-pill">{cat_icon} {html.escape(cat_label)}</span>'
        f'{year_html}'
        '</div>'
        f'<div class="sb-pol-caption">{html.escape(title)}</div>'
        f'{story_html}'
        '</div>'
    )


def memory_detail_html(mem: dict[str, Any]) -> str:
    """Expanded open-scrapbook view for a selected memory."""
    cat_icon, cat_label = memory_category(str(mem.get("tags") or ""), str(mem.get("title") or ""))
    year_html = f'<span class="sb-stamp-date">📅 {html.escape(str(mem["year"]))}</span>' if mem.get("year") else ""
    tags_html = f'<div class="sb-mem-tags">🏷️ {html.escape(str(mem["tags"]))}</div>' if mem.get("tags") else ""
    story_html = (
        f'<div class="sb-mem-story">{html.escape(str(mem["story"]))}</div>'
        if mem.get("story")
        else '<div class="sb-mem-story sb-muted">No story written yet. You can add one anytime.</div>'
    )
    return (
        '<div class="sb-mem-detail">'
        '<div class="sb-tape sb-tape-peach"></div>'
        '<div class="sb-hand-kicker">a memory to cherish</div>'
        f'<div class="sb-mem-detail-img"><img src="data:image/jpeg;base64,{mem["image"]}" alt="{html.escape(str(mem.get("title") or "Memory"))}" /></div>'
        f'<div class="sb-pill-row"><span class="sb-cat-pill">{cat_icon} {html.escape(cat_label)}</span>{year_html}</div>'
        f'<h3 class="sb-mem-detail-title">{html.escape(str(mem.get("title") or "A memory"))}</h3>'
        f'{story_html}'
        f'{tags_html}'
        '</div>'
    )


def sticky_note_html(
    status_label: str,
    title: str,
    message: str = "",
    steps: list[str] | None = None,
    tone: str = "butter",
    date_str: str = "",
    done: bool = False,
) -> str:
    """Post-it / pinned paper note card for reminders and Help Me Do This items."""
    tone_cls = f"sb-note-{tone}" + (" sb-note-done" if done else "")
    date_html = f'<span class="sb-stamp-date">{html.escape(date_str)}</span>' if date_str else ""
    msg_html = f'<p class="sb-note-msg">{html.escape(message)}</p>' if message and not done else ""
    steps_html = ""
    if steps and not done:
        li = "".join(f'<li>{html.escape(str(s))}</li>' for s in steps)
        steps_html = f'<ul class="sb-note-steps">{li}</ul>'
    return (
        f'<div class="sb-sticky {tone_cls}">'
        '<div class="sb-clip" aria-hidden="true"></div>'
        '<div class="sb-sticky-top">'
        f'<span class="sb-sticky-status">{html.escape(status_label)}</span>'
        f'{date_html}'
        '</div>'
        f'<div class="sb-sticky-title">{html.escape(title)}</div>'
        f'{msg_html}'
        f'{steps_html}'
        '</div>'
    )


def paper_sheet_html(doc_type: str, headline: str, points: list[str], kicker: str = "desk note") -> str:
    """Lined desk paper sheet for Everyday Help document explanations."""
    pts_html = "".join(f'<div class="gs-point">• {html.escape(p)}</div>' for p in points)
    return (
        '<div class="gs-cream-card">'
        '<div class="sb-tape sb-tape-blue"></div>'
        f'<div class="sb-paper-top"><span class="gs-badge">{html.escape(doc_type)}</span>'
        f'<span class="sb-margin-note">{html.escape(kicker)}</span></div>'
        f'<div class="gs-headline">{html.escape(headline)}</div>'
        f'{pts_html}'
        '</div>'
    )


def caution_note_html(
    title_html: str,
    body_html: str = "",
    items: list[str] | None = None,
    level: str = "danger",
) -> str:
    """Unambiguous safety note (never softened by decoration)."""
    cls = {"danger": "gs-warn-banner", "amber": "gs-amber-banner", "safe": "gs-safe-banner"}.get(level, "gs-amber-banner")
    items_html = ""
    if items:
        items_html = (
            '<div class="sb-flag-heading">Warning signs found:</div>'
            + "".join(f'<div class="sb-flag-item">• {html.escape(str(x))}</div>' for x in items)
        )
    return f'<div class="{cls}" role="alert"><div class="sb-caution-title">{title_html}</div>{body_html}{items_html}</div>'


def schedule_slot_html(title: str, items: list[str], tone: str = "peach") -> str:
    """Pastel desk sticky-note card for medicine timing slots."""
    body_html = (
        "".join(f"<div>• {html.escape(m)}</div>" for m in items)
        if items
        else '<div style="opacity:0.6;">None</div>'
    )
    return f'<div class="gs-sched-card sb-slot-{tone}"><div class="gs-sched-title">{html.escape(title)}</div>{body_html}</div>'


def family_bridge_card_html(heading: str, sub: str) -> str:
    """Dusty-pink scrapbook card inviting elders to reach out to family."""
    return (
        '<div class="gs-family-card">'
        '<div class="sb-tape sb-tape-peach"></div>'
        '<div class="sb-hand-kicker">always here for you</div>'
        f'<h3>{html.escape(heading)}</h3>'
        f'<p>{html.escape(sub)}</p>'
        '</div>'
    )


def scrapbook_divider_html(label: str = "") -> str:
    """Delicate stitched scrapbook divider with optional tiny handwritten label."""
    if not label:
        return '<div class="sb-divider"></div>'
    return f'<div class="sb-divider-labeled"><span>{html.escape(label)}</span></div>'


def build_theme_css(sizes: dict[str, str]) -> str:
    """Return the complete cohesive GharSaathi scrapbook stylesheet."""
    p = PALETTE
    return f"""
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Caveat:wght@600;700&family=Fraunces:opsz,wght@9..144,600;9..144,700;9..144,800&family=Noto+Sans+Devanagari:wght@400;600;700&family=Noto+Serif+Devanagari:wght@600;700&family=Nunito:wght@500;600;700;800&display=swap" rel="stylesheet">
    <style>
    /* 1. Base paper canvas and typography */
    html, body, .stApp, [class*="css"] {{
        font-family: 'Nunito', 'Noto Sans Devanagari', sans-serif !important;
        color: {p["brown"]};
    }}
    .stApp {{
        background-color: {p["cream"]} !important;
        background-image:
            radial-gradient(rgba(184, 148, 110, 0.22) 1px, transparent 1px),
            radial-gradient(rgba(233, 200, 203, 0.16) 1px, transparent 1px);
        background-size: 24px 24px, 48px 48px;
        background-position: 0 0, 12px 12px;
        line-height: 1.6;
    }}
    [data-testid="stHeader"] {{
        background: transparent !important;
    }}
    .block-container {{
        max-width: 800px;
        padding-top: 2.8rem !important;
        padding-bottom: 3.5rem !important;
    }}
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li,
    input, textarea {{
        font-size: {sizes["body"]} !important;
        font-family: 'Nunito', 'Noto Sans Devanagari', sans-serif !important;
        color: {p["brown"]};
    }}
    h1, h2, h3, .gs-step {{
        font-family: 'Fraunces', 'Noto Serif Devanagari', Georgia, serif !important;
        color: {p["burgundy"]};
    }}
    h3, .gs-step {{
        font-size: {sizes["section"]} !important;
        font-weight: 700;
        line-height: 1.32;
        margin: 1.1rem 0 0.4rem 0;
    }}
    .gs-hint {{
        font-size: calc({sizes["body"]} - 2px);
        color: {p["brown_soft"]};
        margin-bottom: 0.75rem;
        line-height: 1.5;
    }}

    /* Accessible visible focus rings */
    button:focus-visible, a:focus-visible, input:focus-visible, textarea:focus-visible, [tabindex]:focus-visible {{
        outline: 3px solid {p["terracotta_dark"]} !important;
        outline-offset: 2px !important;
    }}

    /* 2. Scrapbook hero cover */
    .sb-hero {{
        position: relative;
        background: {p["ivory"]};
        background-image:
            linear-gradient(135deg, rgba(245, 217, 196, 0.42) 0%, rgba(255, 253, 248, 0.96) 55%, rgba(233, 200, 203, 0.34) 100%);
        border: 2px solid {p["border"]};
        border-radius: 22px;
        padding: 1.65rem 1.85rem 1.45rem;
        margin: 0.5rem 0 1.2rem 0;
        box-shadow: 0 10px 26px rgba(59, 38, 28, 0.09), 0 2px 0 rgba(255,253,248,0.9) inset;
        overflow: hidden;
    }}
    .sb-hero-kicker {{
        font-family: 'Caveat', 'Noto Sans Devanagari', cursive !important;
        font-size: 1.55rem;
        font-weight: 700;
        color: {p["terracotta_dark"]};
        margin-bottom: 0.1rem;
        letter-spacing: 0.01em;
    }}
    .sb-hero h1 {{
        font-family: 'Fraunces', 'Noto Serif Devanagari', serif !important;
        font-size: 2.55rem;
        font-weight: 800;
        color: {p["burgundy"]};
        margin: 0;
        letter-spacing: -0.02em;
        line-height: 1.18;
    }}
    .sb-hero p {{
        margin: 0.45rem 0 0 0;
        max-width: 82%;
        font-size: calc({sizes["body"]} - 1px) !important;
        line-height: 1.5;
        color: {p["brown_soft"]};
    }}
    .sb-hero-stamp {{
        position: absolute;
        top: 14px;
        right: 16px;
        width: 68px;
        transform: rotate(7deg);
        opacity: 0.92;
        pointer-events: none;
        filter: drop-shadow(0 2px 4px rgba(59, 38, 28, 0.12));
    }}
    .sb-hero-sprig {{
        position: absolute;
        bottom: -6px;
        right: 6px;
        width: 78px;
        opacity: 0.85;
        pointer-events: none;
    }}
    /* Subtle photo corner mounts */
    .sb-corner {{
        position: absolute;
        width: 18px;
        height: 18px;
        border-color: {p["terracotta"]};
        border-style: solid;
        opacity: 0.48;
        pointer-events: none;
    }}
    .sb-corner-tl {{ top: 9px; left: 9px; border-width: 3px 0 0 3px; border-top-left-radius: 5px; }}
    .sb-corner-tr {{ top: 9px; right: 9px; border-width: 3px 3px 0 0; border-top-right-radius: 5px; }}
    .sb-corner-bl {{ bottom: 9px; left: 9px; border-width: 0 0 3px 3px; border-bottom-left-radius: 5px; }}
    .sb-corner-br {{ bottom: 9px; right: 9px; border-width: 0 3px 3px 0; border-bottom-right-radius: 5px; }}

    /* 3. Decorative tape, clips, hand labels, dividers */
    .sb-tape {{
        position: absolute;
        top: -11px;
        left: 50%;
        width: 78px;
        height: 22px;
        transform: translateX(-50%) rotate(-2deg);
        border-radius: 3px;
        opacity: 0.82;
        box-shadow: 0 2px 5px rgba(59, 38, 28, 0.10);
        pointer-events: none;
    }}
    .sb-tape-pink {{ background: repeating-linear-gradient(45deg, #E9C8CB, #E9C8CB 6px, #F2DADD 6px, #F2DADD 12px); }}
    .sb-tape-sage {{ background: repeating-linear-gradient(-45deg, #C9D7C2, #C9D7C2 6px, #DBE5D5 6px, #DBE5D5 12px); transform: translateX(-50%) rotate(2deg); }}
    .sb-tape-blue {{ background: repeating-linear-gradient(45deg, #CEE0EC, #CEE0EC 6px, #DFEBF3 6px, #DFEBF3 12px); transform: translateX(-50%) rotate(-1.5deg); }}
    .sb-tape-butter {{ background: repeating-linear-gradient(45deg, #F8E8BA, #F8E8BA 6px, #FBF0CF 6px, #FBF0CF 12px); transform: translateX(-50%) rotate(1.5deg); }}
    .sb-tape-peach {{ background: repeating-linear-gradient(-45deg, #F5D9C4, #F5D9C4 6px, #FAE7D8 6px, #FAE7D8 12px); }}

    .sb-clip {{
        position: absolute;
        top: -12px;
        right: 22px;
        width: 18px;
        height: 36px;
        border: 3px solid #9B8A7E;
        border-radius: 10px;
        background: transparent;
        box-shadow: 0 1px 2px rgba(59, 38, 28, 0.15);
        pointer-events: none;
        transform: rotate(8deg);
    }}
    .sb-clip::after {{
        content: "";
        position: absolute;
        top: 5px;
        left: 3px;
        right: 3px;
        bottom: 6px;
        border: 2px solid #9B8A7E;
        border-radius: 6px;
    }}

    .sb-hand-kicker {{
        font-family: 'Caveat', 'Noto Sans Devanagari', cursive !important;
        font-size: 1.48rem;
        font-weight: 700;
        color: {p["terracotta_dark"]};
        line-height: 1.1;
        margin-bottom: 0.18rem;
    }}
    .sb-hand-tag {{
        display: inline-block;
        font-family: 'Caveat', 'Noto Sans Devanagari', cursive !important;
        font-size: 1.4rem;
        font-weight: 700;
        color: {p["burgundy"]};
        background: {p["dusty_pink"]};
        padding: 0.1rem 0.75rem;
        border-radius: 999px;
    }}
    .sb-tape-pill {{
        display: inline-block;
        font-family: 'Caveat', 'Noto Sans Devanagari', cursive !important;
        font-size: 1.38rem;
        font-weight: 700;
        color: {p["brown"]};
        background: {p["butter"]};
        padding: 0.12rem 0.85rem;
        border-radius: 4px;
        box-shadow: 0 2px 4px rgba(59, 38, 28, 0.08);
        transform: rotate(-1.2deg);
        margin-bottom: 0.35rem;
    }}
    .sb-divider {{
        height: 0;
        border-top: 2px dashed {p["border"]};
        margin: 1.35rem 0;
    }}
    .sb-divider-labeled {{
        display: flex;
        align-items: center;
        text-align: center;
        margin: 1.4rem 0 0.9rem;
        color: {p["brown_soft"]};
        font-family: 'Caveat', 'Noto Sans Devanagari', cursive !important;
        font-size: 1.45rem;
        font-weight: 700;
    }}
    .sb-divider-labeled::before, .sb-divider-labeled::after {{
        content: "";
        flex: 1;
        border-bottom: 2px dashed {p["border"]};
    }}
    .sb-divider-labeled span {{
        padding: 0 0.75rem;
    }}

    /* 4. Chapter banners */
    .sb-chapter {{
        margin: 0.9rem 0 0.85rem 0;
    }}
    .sb-chapter-title {{
        font-family: 'Fraunces', 'Noto Serif Devanagari', serif !important;
        font-size: {sizes["section"]} !important;
        font-weight: 800;
        color: {p["burgundy"]};
        margin: 0.15rem 0 0.2rem 0 !important;
        line-height: 1.28;
    }}
    .sb-chapter-hint {{
        font-size: calc({sizes["body"]} - 2px) !important;
        color: {p["brown_soft"]};
        margin: 0.15rem 0 0 0 !important;
        line-height: 1.5;
    }}

    /* 5. Home opening scrapbook cover */
    .sb-home-cover {{
        position: relative;
        background: {p["ivory"]};
        border: 2px solid {p["border"]};
        border-radius: 22px;
        padding: 1.45rem 1.35rem 1.2rem;
        margin: 1.1rem 0 1.2rem 0;
        box-shadow: 0 8px 24px rgba(59, 38, 28, 0.08);
        text-align: center;
    }}
    .sb-home-greeting {{
        font-family: 'Fraunces', 'Noto Serif Devanagari', serif !important;
        font-size: {sizes["headline"]} !important;
        font-weight: 800;
        color: {p["burgundy"]};
        margin: 0.1rem 0 0.75rem 0 !important;
    }}
    .sb-home-frame {{
        background: {p["ivory"]};
        border: 1.5px solid {p["paper_deep"]};
        border-radius: 14px;
        padding: 0.45rem;
        box-shadow: 0 4px 14px rgba(59, 38, 28, 0.08);
    }}
    .sb-home-frame img {{
        width: 100%;
        height: auto;
        display: block;
        border-radius: 10px;
    }}
    .sb-mini-chips {{
        display: flex;
        flex-wrap: wrap;
        justify-content: center;
        gap: 0.5rem;
        margin-top: 0.85rem;
    }}
    .sb-mini-chip {{
        display: inline-block;
        padding: 0.3rem 0.8rem;
        border-radius: 999px;
        font-size: 0.98rem;
        font-weight: 700;
        border: 1.5px solid transparent;
    }}
    .sb-chip-sage {{ background: #E9F0E6; color: #2E4A2C; border-color: #B6C9AF; }}
    .sb-chip-peach {{ background: #FBE9DC; color: #7C3821; border-color: #EBC3AA; }}
    .sb-chip-pink {{ background: #F6E2E4; color: {p["burgundy"]}; border-color: #E1B7BC; }}
    .sb-chip-butter {{ background: #FCF2D2; color: #6C4B08; border-color: #E8CE82; }}

    /* 6. Personalised scrapbook contact cards */
    .sb-contact-card {{
        position: relative;
        background: {p["ivory"]};
        background-image: linear-gradient(180deg, #FFFDF8 0%, #FBF3E7 100%);
        border: 2px solid {p["border"]};
        border-radius: 20px;
        padding: 1.25rem 1.25rem 1rem;
        margin: 0.95rem 0 0.45rem;
        box-shadow: 0 7px 18px rgba(59, 38, 28, 0.08);
    }}
    .sb-card-star {{
        border-color: #D49A6A;
        background-image: linear-gradient(180deg, #FFFDF8 0%, #FDF2E6 100%);
        box-shadow: 0 9px 22px rgba(142, 62, 42, 0.12);
    }}
    .sb-miss-sticker {{
        display: inline-block;
        margin-bottom: 0.55rem;
        padding: 0.2rem 0.72rem;
        border-radius: 999px;
        background: {p["butter"]};
        color: #6B4400;
        border: 1.5px solid #D9B15F;
        font-weight: 800;
        font-size: 0.92rem;
    }}
    .sb-contact-top {{
        display: flex;
        align-items: center;
        gap: 1rem;
    }}
    .sb-avatar-frame {{
        flex: 0 0 88px;
        width: 88px;
        height: 88px;
        border-radius: 50%;
        padding: 4px;
        background: {p["ivory"]};
        border: 2px solid {p["border"]};
        box-shadow: 0 4px 10px rgba(59, 38, 28, 0.12);
    }}
    .sb-avatar-frame img {{
        width: 100%;
        height: 100%;
        object-fit: cover;
        border-radius: 50%;
        display: block;
    }}
    .sb-contact-info {{
        min-width: 0;
        flex: 1;
    }}
    .sb-contact-name {{
        font-family: 'Fraunces', 'Noto Serif Devanagari', serif !important;
        font-size: 1.48rem;
        font-weight: 800;
        color: {p["brown"]};
        line-height: 1.2;
    }}
    .sb-pill-row {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
        margin: 0.35rem 0 0.25rem;
    }}
    .sb-rel-pill {{
        display: inline-block;
        background: {p["dusty_pink"]};
        color: {p["burgundy"]};
        border-radius: 999px;
        padding: 0.15rem 0.65rem;
        font-size: 0.92rem;
        font-weight: 700;
    }}
    .sb-occasion-pill {{
        display: inline-block;
        background: {p["butter"]};
        color: #6B4400;
        border-radius: 999px;
        padding: 0.15rem 0.65rem;
        font-size: 0.92rem;
        font-weight: 700;
    }}
    .sb-contact-hand {{
        font-family: 'Caveat', 'Noto Sans Devanagari', cursive !important;
        font-size: 1.48rem;
        font-weight: 700;
        color: {p["terracotta_dark"]};
        line-height: 1.25;
        margin-top: 0.15rem;
    }}
    .sb-contact-note {{
        font-size: calc({sizes["body"]} - 3px);
        color: {p["brown_soft"]};
        margin-top: 0.55rem;
        padding-top: 0.45rem;
        border-top: 1px dashed {p["border"]};
    }}
    .sb-contact-meta {{
        margin-top: 0.5rem;
    }}
    .sb-stamp-date {{
        display: inline-block;
        padding: 0.14rem 0.6rem;
        border: 1.5px dashed #BFA78A;
        border-radius: 6px;
        font-size: 0.9rem;
        font-weight: 700;
        color: {p["brown_soft"]};
        background: rgba(255, 253, 248, 0.7);
    }}
    .sb-stamp-soft {{
        color: {p["sage_deep"]};
        border-color: #9BB597;
        background: #EFF5EE;
    }}
    .sb-pending-ribbon {{
        margin-top: 0.6rem;
        padding: 0.45rem 0.8rem;
        border-radius: 10px;
        background: {p["amber_bg"]};
        border: 1.5px solid {p["amber_border"]};
        color: {p["amber_ink"]};
        font-weight: 700;
        font-size: 0.98rem;
    }}

    /* 7. Calendar birthday notes */
    .sb-cal-card {{
        background: {p["ivory"]};
        border: 2px solid {p["border"]};
        border-radius: 16px;
        padding: 0.55rem 1rem 0.95rem;
        margin: 0.65rem 0;
        box-shadow: 0 5px 14px rgba(59, 38, 28, 0.07);
    }}
    .sb-cal-today {{
        border-color: {p["terracotta"]};
        background: #FFF6EE;
    }}
    .sb-cal-holes {{
        display: flex;
        justify-content: space-around;
        margin-bottom: 0.45rem;
    }}
    .sb-cal-holes span {{
        width: 11px;
        height: 11px;
        border-radius: 50%;
        background: {p["cream"]};
        border: 2px solid {p["border"]};
    }}
    .sb-cal-row {{
        display: flex;
        align-items: center;
        gap: 0.9rem;
    }}
    .sb-cal-badge {{
        flex: 0 0 60px;
        text-align: center;
        border-radius: 12px;
        overflow: hidden;
        border: 1.5px solid {p["border"]};
        background: #FFFDF8;
    }}
    .sb-cal-mon {{
        background: {p["terracotta"]};
        color: #FFFDF8;
        font-size: 0.82rem;
        font-weight: 800;
        padding: 0.14rem 0;
        letter-spacing: 0.06em;
    }}
    .sb-cal-day {{
        font-family: 'Fraunces', serif;
        font-size: 1.55rem;
        font-weight: 800;
        color: {p["brown"]};
        padding: 0.15rem 0;
    }}
    .sb-cal-body {{ flex: 1; min-width: 0; }}
    .sb-cal-title {{ font-weight: 800; font-size: calc({sizes["body"]} - 1px); color: {p["brown"]}; }}
    .sb-cal-when {{ font-weight: 700; font-size: 0.96rem; color: {p["terracotta_dark"]}; }}
    .sb-cal-note {{
        font-family: 'Caveat', 'Noto Sans Devanagari', cursive !important;
        font-size: 1.38rem;
        font-weight: 700;
        color: {p["brown_soft"]};
        line-height: 1.2;
    }}
    .sb-cal-avatar {{
        flex: 0 0 54px;
        width: 54px;
        height: 54px;
        border-radius: 50%;
        object-fit: cover;
        border: 2px solid {p["border"]};
    }}

    /* 8. Vintage airmail postcard (Voice Bridge) */
    .sb-postcard {{
        position: relative;
        background: {p["ivory"]};
        border: 2px solid {p["border"]};
        border-radius: 18px;
        overflow: hidden;
        margin: 0.85rem 0;
        box-shadow: 0 8px 22px rgba(59, 38, 28, 0.10);
    }}
    .sb-pc-stripe {{
        height: 8px;
        background: repeating-linear-gradient(
            -45deg,
            {p["terracotta"]}, {p["terracotta"]} 14px,
            #FFFDF8 14px, #FFFDF8 24px,
            #7BA0B8 24px, #7BA0B8 38px,
            #FFFDF8 38px, #FFFDF8 48px
        );
        opacity: 0.8;
    }}
    .sb-pc-inner {{
        position: relative;
        padding: 1.15rem 1.3rem 1.25rem;
    }}
    .sb-pc-stamp {{
        position: absolute;
        top: 12px;
        right: 12px;
        width: 58px;
        transform: rotate(5deg);
        opacity: 0.92;
        pointer-events: none;
    }}
    .sb-pc-top {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
        align-items: center;
        padding-right: 68px;
        margin-bottom: 0.55rem;
    }}
    .sb-lang-pill {{
        display: inline-block;
        background: {p["powder_blue"]};
        color: {p["blue_ink"]};
        padding: 0.18rem 0.7rem;
        border-radius: 999px;
        font-size: 0.9rem;
        font-weight: 700;
    }}
    .sb-pc-sender {{
        display: flex;
        align-items: center;
        gap: 0.65rem;
        margin-bottom: 0.55rem;
    }}
    .sb-pc-sender img {{
        width: 48px;
        height: 48px;
        border-radius: 50%;
        object-fit: cover;
        border: 2px solid {p["border"]};
    }}
    .sb-pc-from {{
        font-family: 'Caveat', cursive;
        font-size: 1.15rem;
        color: {p["brown_soft"]};
        line-height: 1;
    }}
    .sb-pc-name {{ font-weight: 800; color: {p["brown"]}; }}
    .sb-pc-headline {{
        font-family: 'Fraunces', 'Noto Serif Devanagari', serif !important;
        font-size: calc({sizes["headline"]} - 3px);
        font-weight: 700;
        color: {p["burgundy"]};
        padding-right: 60px;
        margin-bottom: 0.45rem;
    }}
    .sb-pc-body {{
        font-size: {sizes["body"]};
        line-height: 1.65;
        color: {p["brown"]};
        background: repeating-linear-gradient(transparent, transparent 34px, rgba(223,204,176,0.45) 35px);
        padding: 0.35rem 0.25rem;
    }}
    .sb-pc-footer {{
        margin-top: 0.6rem;
        font-family: 'Caveat', 'Noto Sans Devanagari', cursive !important;
        font-size: 1.32rem;
        color: {p["brown_soft"]};
    }}

    /* 9. Friendly audio playback banner with subtle waveform */
    .sb-audio-banner {{
        display: flex;
        align-items: center;
        gap: 0.9rem;
        background: #EEF4F8;
        color: {p["blue_ink"]};
        border: 2px solid #9CBAD0;
        border-radius: 16px;
        padding: 0.7rem 1rem;
        margin: 0.6rem 0 0.45rem;
    }}
    .sb-waveform {{
        display: flex;
        align-items: center;
        gap: 3px;
        height: 26px;
        flex: 0 0 auto;
    }}
    .sb-wave-bar {{
        width: 4px;
        border-radius: 3px;
        background: {p["blue_ink"]};
        opacity: 0.75;
    }}
    .sb-wave-bar:nth-child(1), .sb-wave-bar:nth-child(9) {{ height: 8px; }}
    .sb-wave-bar:nth-child(2), .sb-wave-bar:nth-child(8) {{ height: 15px; }}
    .sb-wave-bar:nth-child(3), .sb-wave-bar:nth-child(7) {{ height: 22px; }}
    .sb-wave-bar:nth-child(4), .sb-wave-bar:nth-child(6) {{ height: 14px; }}
    .sb-wave-bar:nth-child(5) {{ height: 26px; }}
    .sb-audio-label {{
        font-weight: 800;
        font-size: calc({sizes["body"]} - 1px);
        line-height: 1.25;
    }}
    .sb-audio-sub {{
        font-size: 0.92rem;
        color: #3E607A;
    }}
    @media (prefers-reduced-motion: no-preference) {{
        @keyframes sbPulse {{
            0%, 100% {{ transform: scaleY(0.75); }}
            50% {{ transform: scaleY(1.05); }}
        }}
        .sb-wave-bar {{ animation: sbPulse 1.8s ease-in-out infinite; transform-origin: center; }}
        .sb-wave-bar:nth-child(even) {{ animation-delay: 0.35s; }}
    }}

    /* 10. Polaroid gallery & memory detail view */
    .sb-polaroid {{
        position: relative;
        background: #FFFDF9;
        border: 1.5px solid {p["paper_deep"]};
        padding: 0.75rem 0.75rem 1.05rem;
        margin: 0.95rem 0 0.45rem;
        border-radius: 4px;
        box-shadow: 0 9px 22px rgba(59, 38, 28, 0.14);
        transition: transform 0.2s ease;
    }}
    .sb-tilt-l {{ transform: rotate(-1.3deg); }}
    .sb-tilt-r {{ transform: rotate(1.1deg); }}
    .sb-tilt-s {{ transform: rotate(-0.6deg); }}
    .sb-tilt-r2 {{ transform: rotate(0.9deg); }}
    .sb-polaroid:hover {{ transform: rotate(0deg) scale(1.01); }}
    .sb-pol-img-wrap {{
        background: {p["paper"]};
        border-radius: 2px;
        overflow: hidden;
        aspect-ratio: 4 / 3;
    }}
    .sb-pol-img-wrap img {{
        width: 100%;
        height: 100%;
        object-fit: cover;
        display: block;
    }}
    .sb-pol-meta {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 0.3rem;
        margin-top: 0.55rem;
    }}
    .sb-cat-pill {{
        display: inline-block;
        background: {p["lavender"]};
        color: {p["lavender_ink"]};
        border-radius: 999px;
        padding: 0.1rem 0.58rem;
        font-size: 0.86rem;
        font-weight: 700;
    }}
    .sb-pol-year {{
        font-family: 'Caveat', cursive;
        font-size: 1.25rem;
        font-weight: 700;
        color: {p["terracotta_dark"]};
    }}
    .sb-pol-caption {{
        font-family: 'Caveat', 'Noto Sans Devanagari', cursive !important;
        font-size: 1.62rem;
        font-weight: 700;
        color: {p["brown"]};
        line-height: 1.2;
        margin-top: 0.3rem;
    }}
    .sb-pol-story {{
        font-size: 0.98rem !important;
        color: {p["brown_soft"]};
        line-height: 1.45;
        margin: 0.3rem 0 0 0;
    }}
    .sb-mem-detail {{
        position: relative;
        background: {p["ivory"]};
        border: 2px solid {p["border"]};
        border-radius: 20px;
        padding: 1.35rem 1.35rem 1.2rem;
        margin: 0.8rem 0 0.7rem;
        box-shadow: 0 10px 26px rgba(59, 38, 28, 0.12);
    }}
    .sb-mem-detail-img {{
        background: {p["ivory"]};
        border: 1.5px solid {p["paper_deep"]};
        padding: 0.45rem;
        border-radius: 6px;
        box-shadow: 0 6px 16px rgba(59, 38, 28, 0.12);
        margin: 0.5rem 0 0.85rem;
    }}
    .sb-mem-detail-img img {{
        width: 100%;
        display: block;
        border-radius: 3px;
    }}
    .sb-mem-detail-title {{
        font-family: 'Fraunces', 'Noto Serif Devanagari', serif !important;
        font-size: {sizes["headline"]} !important;
        color: {p["burgundy"]};
        margin: 0.45rem 0 0.5rem !important;
    }}
    .sb-mem-story {{
        font-size: {sizes["body"]};
        line-height: 1.7;
        color: {p["brown"]};
        background: repeating-linear-gradient(transparent, transparent 34px, rgba(223,204,176,0.38) 35px);
        padding: 0.25rem 0.15rem;
    }}
    .sb-mem-tags {{
        margin-top: 0.65rem;
        font-size: 0.96rem;
        font-weight: 700;
        color: {p["brown_soft"]};
    }}
    .sb-muted {{ opacity: 0.72; font-style: italic; }}

    /* 11. Sticky note / Post-it cards (Reminders & Help Me Do This) */
    .sb-sticky {{
        position: relative;
        border-radius: 14px 14px 18px 14px;
        padding: 1rem 1.2rem;
        margin: 0.85rem 0 0.45rem;
        border: 2px solid {p["border"]};
        box-shadow: 0 6px 16px rgba(59, 38, 28, 0.08);
    }}
    .sb-note-butter {{ background: #FDF4D7; border-color: #E5CD84; }}
    .sb-note-peach {{ background: #FCEADE; border-color: #E9C1A7; }}
    .sb-note-sage {{ background: #EDF3EA; border-color: #B4C8AE; }}
    .sb-note-pink {{ background: #F9EAEB; border-color: #E2B8BC; }}
    .sb-note-done {{ opacity: 0.86; background: #EFF5EE; border-color: #9BB597; }}
    .sb-sticky-top {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 0.4rem;
        padding-right: 30px;
        margin-bottom: 0.3rem;
    }}
    .sb-sticky-status {{
        font-weight: 800;
        font-size: 0.96rem;
        color: {p["brown"]};
    }}
    .sb-sticky-title {{
        font-family: 'Fraunces', 'Noto Serif Devanagari', serif !important;
        font-size: 1.25rem;
        font-weight: 700;
        color: {p["burgundy"]};
        margin-bottom: 0.25rem;
    }}
    .sb-note-msg {{
        font-size: {sizes["body"]};
        color: {p["brown"]};
        margin: 0.2rem 0 0.35rem;
    }}
    .sb-note-steps {{
        margin: 0.2rem 0 0 1.2rem;
        padding: 0;
        color: {p["brown_soft"]};
    }}

    /* 12. Everyday Help paper sheets, caution notes, schedule notes */
    .gs-cream-card {{
        position: relative;
        background: {p["ivory"]};
        background-image: repeating-linear-gradient(transparent, transparent 36px, rgba(223, 204, 176, 0.34) 37px);
        color: {p["brown"]};
        border: 2px solid {p["border"]};
        border-radius: 18px;
        padding: 1.45rem 1.55rem;
        margin: 0.95rem 0 1rem 0;
        box-shadow: 0 8px 20px rgba(59, 38, 28, 0.08);
    }}
    .sb-paper-top {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 0.4rem;
        margin-bottom: 0.55rem;
    }}
    .sb-margin-note {{
        font-family: 'Caveat', 'Noto Sans Devanagari', cursive !important;
        font-size: 1.32rem;
        font-weight: 700;
        color: {p["terracotta_dark"]};
    }}
    .gs-badge {{
        display: inline-block;
        padding: 0.22rem 0.85rem;
        border-radius: 999px;
        background: {p["peach"]};
        color: {p["brown"]};
        font-size: 0.92rem;
        font-weight: 800;
    }}
    .gs-headline {{
        font-family: 'Fraunces', 'Noto Serif Devanagari', serif !important;
        font-size: {sizes["headline"]};
        font-weight: 800;
        color: {p["burgundy"]};
        line-height: 1.34;
        margin-bottom: 0.65rem;
    }}
    .gs-point {{
        font-size: {sizes["body"]};
        color: {p["brown"]};
        line-height: 1.65;
        margin: 0.45rem 0;
    }}
    .gs-dates-box {{
        background: #FDF4D7;
        color: #4A3106;
        border: 2px solid #D9B15F;
        border-left: 7px solid #C27803;
        border-radius: 14px;
        padding: 1rem 1.25rem;
        margin: 0.85rem 0;
        font-size: {sizes["body"]};
        line-height: 1.6;
    }}
    /* Safety warnings stay high-contrast and unmistakable */
    .gs-warn-banner {{
        background: {p["danger_bg"]};
        color: {p["danger_ink"]};
        border: 3px solid {p["danger_border"]};
        border-left: 10px solid {p["danger_border"]};
        border-radius: 14px;
        padding: 1.15rem 1.3rem;
        font-size: {sizes["body"]};
        font-weight: 800;
        line-height: 1.55;
        margin: 0.85rem 0;
        box-shadow: 0 5px 14px rgba(185, 28, 28, 0.12);
    }}
    .sb-caution-title {{ font-weight: 800; }}
    .sb-flag-heading {{ margin-top: 0.55rem; font-weight: 800; }}
    .sb-flag-item {{ font-weight: 600; margin-top: 0.15rem; }}
    .gs-amber-banner {{
        background: {p["amber_bg"]};
        color: {p["amber_ink"]};
        border: 2.5px solid {p["amber_border"]};
        border-left: 8px solid {p["amber_border"]};
        border-radius: 14px;
        padding: 1rem 1.25rem;
        font-size: {sizes["body"]};
        font-weight: 700;
        margin: 0.85rem 0;
    }}
    .gs-safe-banner {{
        background: {p["safe_bg"]};
        color: {p["safe_ink"]};
        border: 2px solid {p["safe_border"]};
        border-left: 8px solid {p["safe_border"]};
        border-radius: 14px;
        padding: 1rem 1.25rem;
        font-size: {sizes["body"]};
        font-weight: 700;
        margin: 0.85rem 0;
    }}
    .gs-answer-card {{
        background: #EFF5EE;
        color: {p["safe_ink"]};
        border: 1.5px solid #9BB597;
        border-left: 6px solid {p["sage_deep"]};
        border-radius: 14px;
        padding: 1.05rem 1.25rem;
        font-size: {sizes["body"]};
        line-height: 1.65;
        margin: 0.65rem 0;
    }}
    .gs-sched-card {{
        color: {p["brown"]};
        border: 2px solid {p["border"]};
        border-radius: 14px;
        padding: 0.9rem 1rem;
        margin: 0.35rem 0;
        font-size: calc({sizes["body"]} - 2px);
        line-height: 1.55;
        height: 100%;
        box-shadow: 0 4px 10px rgba(59, 38, 28, 0.06);
    }}
    .sb-slot-peach {{ background: #FCEADE; border-color: #E7BC9F; }}
    .sb-slot-butter {{ background: #FDF4D7; border-color: #E5CD84; }}
    .sb-slot-blue {{ background: #EAF2F8; border-color: #B6CFE0; }}
    .sb-slot-sage {{ background: #EDF3EA; border-color: #B4C8AE; }}
    .gs-sched-title {{
        font-family: 'Fraunces', 'Noto Serif Devanagari', serif !important;
        font-weight: 700;
        font-size: 1.08rem;
        color: {p["burgundy"]};
        margin-bottom: 0.35rem;
    }}
    .gs-family-card {{
        position: relative;
        background: #F9EAEB;
        color: {p["burgundy"]};
        border: 2px solid #DFB0B5;
        border-radius: 20px;
        padding: 1.3rem 1.4rem 1.15rem;
        margin: 1rem 0 0.85rem;
        box-shadow: 0 6px 16px rgba(107, 39, 55, 0.08);
    }}
    .gs-family-card h3 {{
        margin: 0 0 0.3rem 0 !important;
        color: {p["burgundy"]} !important;
    }}
    .gs-family-card p {{
        margin: 0 !important;
        color: #542230 !important;
    }}
    .gs-story {{
        position: relative;
        background: {p["ivory"]};
        border: 2px solid {p["border"]};
        border-left: 8px solid {p["terracotta"]};
        border-radius: 18px;
        padding: 1.25rem 1.35rem;
        margin: 0.7rem 0;
        font-family: 'Fraunces', 'Noto Serif Devanagari', Georgia, serif !important;
        font-size: {sizes["headline"]};
        line-height: 1.5;
        color: {p["brown"]};
        box-shadow: 0 7px 18px rgba(59, 38, 28, 0.08);
    }}

    /* 13. Native Streamlit controls styled as scrapbook tabs & tactile buttons */
    .stButton > button,
    .stLinkButton > a,
    .stDownloadButton > button,
    [data-testid="stFormSubmitButton"] button {{
        font-family: 'Nunito', 'Noto Sans Devanagari', sans-serif !important;
        min-height: 58px !important;
        border-radius: 16px !important;
        font-weight: 800 !important;
        border: 2px solid {p["border"]} !important;
        background: {p["ivory"]} !important;
        color: {p["brown"]} !important;
        box-shadow: 0 3px 0 rgba(180, 152, 120, 0.35), 0 4px 12px rgba(59, 38, 28, 0.06);
        transition: transform 0.12s ease, background-color 0.15s ease;
    }}
    .stButton > button:hover,
    .stLinkButton > a:hover,
    .stDownloadButton > button:hover {{
        background: #F6ECE0 !important;
        border-color: {p["terracotta"]} !important;
        transform: translateY(-1px);
    }}
    .stButton button p,
    .stLinkButton a p,
    .stDownloadButton button p,
    [data-testid="stFormSubmitButton"] button p {{
        font-size: {sizes["body"]} !important;
        line-height: 1.25 !important;
        color: inherit !important;
    }}
    button[kind="primary"],
    a[kind="primary"],
    [data-testid="stFormSubmitButton"] button[kind="primary"] {{
        background: {p["terracotta"]} !important;
        border-color: {p["terracotta_dark"]} !important;
        color: #FFFDF8 !important;
        box-shadow: 0 3px 0 {p["terracotta_dark"]}, 0 6px 14px rgba(142, 62, 42, 0.22) !important;
    }}
    button[kind="primary"]:hover,
    a[kind="primary"]:hover {{
        background: {p["terracotta_dark"]} !important;
    }}
    button[kind="primary"] *, a[kind="primary"] * {{
        color: #FFFDF8 !important;
    }}

    /* Scrapbook index-tab navigation */
    .st-key-menu button {{
        min-height: 74px !important;
        padding: 0.45rem 0.55rem !important;
        border-radius: 16px !important;
    }}
    .st-key-menu button * {{
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
    }}
    .st-key-btn_home button[kind="secondary"] {{ background: #FAF0DF !important; border-color: #D8B994 !important; }}
    .st-key-btn_voice_letter button[kind="secondary"] {{ background: #F8E5E7 !important; color: {p["burgundy"]} !important; border-color: #DCACB2 !important; }}
    .st-key-btn_memories button[kind="secondary"] {{ background: #E9F0F6 !important; color: {p["blue_ink"]} !important; border-color: #ACC4D8 !important; }}
    .st-key-btn_paper button[kind="secondary"] {{ background: #ECF2E9 !important; color: {p["sage_deep"]} !important; border-color: #AEC4A8 !important; }}
    .stApp .st-key-menu .stButton button[kind="primary"] {{
        background: {p["burgundy"]} !important;
        border-color: #4E1B27 !important;
        color: #FFFDF8 !important;
        box-shadow: 0 3px 0 #4E1B27 !important;
    }}
    .st-key-btn_reminders button {{
        background: #EDF3EA !important;
        color: {p["sage_deep"]} !important;
        border-color: #9FB99A !important;
    }}
    .st-key-btn_story button {{
        background: #FBF1DF !important;
        color: {p["burgundy"]} !important;
        border-color: #DFBE96 !important;
    }}
    .st-key-btn_help_me button {{
        background: #EFEBF5 !important;
        color: {p["lavender_ink"]} !important;
        border-color: #C3B5D8 !important;
    }}
    .st-key-btn_other_help button {{
        background: #FDF4D7 !important;
        color: #6B4400 !important;
        border-color: #DCBE6C !important;
    }}
    .st-key-back button {{
        background: {p["paper"]} !important;
        color: {p["brown"]} !important;
        border-color: {p["border"]} !important;
    }}
    .st-key-btn_call_someone button {{
        background: {p["sage_deep"]} !important;
        border-color: #364B34 !important;
        color: #FFFDF8 !important;
    }}
    .st-key-btn_call_someone button * {{
        color: #FFFDF8 !important;
    }}

    /* Clean paper containers, expanders, inputs, tabs */
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: {p["ivory"]};
        border: 1.5px solid {p["border"]} !important;
        border-radius: 18px !important;
        box-shadow: 0 5px 14px rgba(59, 38, 28, 0.06);
    }}
    [data-testid="stExpander"] {{
        background: {p["ivory"]};
        border: 1.5px solid {p["border"]};
        border-radius: 16px;
    }}
    [data-testid="stWidgetLabel"] p,
    [data-testid="stExpander"] summary p {{
        font-size: calc({sizes["body"]} - 1px) !important;
        font-weight: 700 !important;
        color: {p["brown"]} !important;
    }}
    [data-testid="stCaptionContainer"] p {{
        font-size: 0.98rem !important;
        color: {p["brown_soft"]} !important;
    }}
    textarea, input {{
        background-color: #FFFDFB !important;
        color: {p["brown"]} !important;
        border: 1.5px solid {p["border"]} !important;
        border-radius: 12px !important;
    }}
    [data-testid="stSidebar"] {{
        background-color: {p["paper"]} !important;
        border-right: 2px dashed {p["border"]};
    }}
    .stTabs [data-baseweb="tab-list"] {{
        gap: 0.4rem;
    }}
    .stTabs [data-baseweb="tab"] {{
        background: {p["paper"]};
        border: 1.5px solid {p["border"]};
        border-radius: 14px 14px 4px 4px;
        padding: 0.55rem 0.9rem;
        font-weight: 700;
        color: {p["brown"]};
        min-height: 48px;
    }}
    .stTabs [aria-selected="true"] {{
        background: {p["ivory"]} !important;
        color: {p["burgundy"]} !important;
        border-bottom-color: {p["ivory"]} !important;
    }}

    /* Footer note */
    .sb-footer {{
        text-align: center;
        font-family: 'Caveat', 'Noto Sans Devanagari', cursive !important;
        font-size: 1.5rem;
        font-weight: 700;
        color: {p["brown_soft"]};
        padding: 0.4rem 0 0.2rem;
    }}

    /* 14. Responsive mobile tuning */
    @media (max-width: 640px) {{
        .block-container {{
            padding-top: 2rem !important;
            padding-left: 0.85rem !important;
            padding-right: 0.85rem !important;
        }}
        .sb-hero {{
            padding: 1.2rem 1.15rem 1.05rem;
            border-radius: 18px;
        }}
        .sb-hero h1 {{ font-size: 1.95rem; }}
        .sb-hero p {{ max-width: 100%; font-size: 1rem !important; }}
        .sb-hero-stamp {{ width: 52px; top: 10px; right: 10px; }}
        .sb-hero-sprig {{ display: none; }}
        .sb-polaroid {{ transform: none !important; }}
        .sb-contact-top {{ gap: 0.75rem; }}
        .sb-avatar-frame {{ flex: 0 0 72px; width: 72px; height: 72px; }}
        .st-key-menu [data-testid="stHorizontalBlock"] {{ flex-direction: row; flex-wrap: wrap; gap: 0.55rem; }}
        .st-key-menu [data-testid="stColumn"] {{ min-width: calc(50% - 0.35rem) !important; flex: 1 1 calc(50% - 0.35rem) !important; }}
    }}
    </style>
    """
