"""REST client for Sarvam AI APIs used by GharSaathi.

Sarvam ecosystem integration (11 of 11 products):
1. Document AI (Sarvam Vision)  - Parse PDFs / photos of prescriptions, bills, letters
2. Sarvam Prism (Decisions)     - Scam / phishing, urgency & family-alert shield with probabilities
3. Mayura (mayura:v1)           - Translate parsed English text into Indian languages
4. Sarvam 105B (sarvam-105b)    - Simplify jargon + Mewari dialect adaptation + Q&A + family summary
5. Token Factory                - Open-weight LLMs (Gemma 4 31B, Qwen 3.8 27B) via /v2/chat/completions
6. Saaras (saaras:v4)           - Speech-to-Text for grandparent voice questions
7. Dictate (dictate-v1)         - Clean, punctuated Voice Letters to family (removes fillers)
8. Bulbul (bulbul:v3)           - Slow, warm Text-to-Speech read-aloud for grandparents
9. Content Studio (Voice Clone) - Instant cloned family voice via /voices/create & /voices/clone
10. Voice Agents (Samvaad)      - App-authoring deployments API + ready phone-agent blueprint
11. Cowork (Indus Workspace)    - Exportable daily medicine/bill reminder agent spec & skill
"""

from __future__ import annotations

import base64
import json
import os
import re
import time
from typing import Any

import requests

BASE_URL = "https://api.sarvam.ai"

# Language options -> (Mayura/TTS/STT BCP-47 code, experimental dialect flag, prompt hint)
LANGUAGES: dict[str, dict[str, Any]] = {
    "Mewari (मेवाड़ी · Experimental)": {
        "code": "hi-IN",
        "dialect": "mewari",
        "prompt_hint": (
            "Write in warm, respectful, everyday Mewari (Rajasthani spoken around "
            "Udaipur, Chittorgarh, Bhilwara, Rajsamand) using Devanagari script. "
            "Address the elder warmly (e.g., 'बासा' / 'थे'). Use natural Mewari grammar "
            "and words (like 'थांने', 'अठे', 'इण', 'कदी', 'घणो', 'हुवै', 'राखजो', 'लेणो', "
            "'बिलास' avoided; keep numbers, dates, medicine names, and rupee amounts crystal "
            "clear!). Keep sentences very short and easy to understand.\n"
            "Follow these Mewari style examples (do NOT drift into plain Hindi):\n"
            "- Instead of 'यह गोली सुबह नाश्ते के बाद लें', write: "
            "'बासा, आ गोली हर रोज सवेरे नाश्ता पाछे एक लेणी है।'\n"
            "- Instead of 'अंतिम तिथि 5 जनवरी है, देर से भरने पर 75 रुपये अतिरिक्त लगेंगे', write: "
            "'इण बिल ने 5 जनवरी पेलां भर दीजो, नी तो 75 रुपया ज्यादा लागसी।'\n"
            "- Instead of 'यह संदेश नकली हो सकता है, OTP किसी को न बताएं', write: "
            "'ध्यान राखजो बासा, आ खबर नकली लाग री है। कोई ने भी थांरो OTP मत बताजो।'"
        ),
    },
    "Hindi (हिन्दी)": {
        "code": "hi-IN",
        "dialect": None,
        "prompt_hint": (
            "Write in very simple, warm, respectful Hindi (Devanagari script) using "
            "'आप'. Avoid English jargon except medicine names, rupee amounts, and dates."
        ),
    },
    "Gujarati (ગુજરાતી)": {
        "code": "gu-IN",
        "dialect": None,
        "prompt_hint": "Write in very simple, warm, respectful Gujarati.",
    },
    "Marathi (मराठी)": {
        "code": "mr-IN",
        "dialect": None,
        "prompt_hint": "Write in very simple, warm, respectful Marathi.",
    },
    "Tamil (தமிழ்)": {
        "code": "ta-IN",
        "dialect": None,
        "prompt_hint": "Write in very simple, warm, respectful Tamil.",
    },
    "Telugu (తెలుగు)": {
        "code": "te-IN",
        "dialect": None,
        "prompt_hint": "Write in very simple, warm, respectful Telugu.",
    },
    "Kannada (ಕನ್ನಡ)": {
        "code": "kn-IN",
        "dialect": None,
        "prompt_hint": "Write in very simple, warm, respectful Kannada.",
    },
    "Bengali (বাংলা)": {
        "code": "bn-IN",
        "dialect": None,
        "prompt_hint": "Write in very simple, warm, respectful Bengali.",
    },
    "Malayalam (മലയാളം)": {
        "code": "ml-IN",
        "dialect": None,
        "prompt_hint": "Write in very simple, warm, respectful Malayalam.",
    },
    "Punjabi (ਪੰਜਾਬੀ)": {
        "code": "pa-IN",
        "dialect": None,
        "prompt_hint": "Write in very simple, warm, respectful Punjabi.",
    },
    "Odia (ଓଡ଼ିଆ)": {
        "code": "od-IN",
        "dialect": None,
        "prompt_hint": "Write in very simple, warm, respectful Odia.",
    },
    "English (Simple)": {
        "code": "en-IN",
        "dialect": None,
        "prompt_hint": "Write in very simple, warm, large-print-friendly Indian English.",
    },
}

TTS_SPEAKERS = ["priya", "shubh", "ritu", "kavya", "simran", "aditya", "rahul"]

DEFAULT_MODEL_LABEL = "Best for Indian languages (Sarvam 105B)"

# Sarvam 105B + open-weight Token Factory models on /v2/chat/completions
TOKEN_FACTORY_MODELS: dict[str, dict[str, Any]] = {
    DEFAULT_MODEL_LABEL: {
        "id": "sarvam-105b",
        "disable_reasoning": True,
        "description": "Most natural for Mewari, Hindi, and regional languages.",
    },
    "Alternate simple style (Gemma 4)": {
        "id": "gemma4",
        "disable_reasoning": False,
        "description": "Helpful second opinion to compare phrasing.",
    },
    "Detailed check style (Qwen 3.8)": {
        "id": "qwen38-27b",
        "disable_reasoning": True,
        "description": "Good backup for double-checking tricky details.",
    },
}


def _build_chat_payload(
    model_label: str,
    system_prompt: str,
    user_content: str,
    temperature: float,
    max_tokens: int,
) -> dict[str, Any]:
    """Build a /v2/chat/completions payload for Sarvam 105B or Token Factory models."""
    cfg = TOKEN_FACTORY_MODELS.get(model_label, TOKEN_FACTORY_MODELS[DEFAULT_MODEL_LABEL])
    payload: dict[str, Any] = {
        "model": cfg["id"],
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if cfg.get("disable_reasoning"):
        payload["reasoning_effort"] = "none"
    return payload


class SarvamError(RuntimeError):
    """Raised when a Sarvam API request fails."""


def get_api_key(override: str | None = None) -> str:
    """Return the Sarvam API key from an explicit override or environment."""
    key = (override or os.getenv("SARVAM_API_KEY", "")).strip()
    if not key or key == "your_sarvam_api_key_here":
        raise SarvamError(
            "Missing SARVAM_API_KEY. Create one at "
            "https://indus.sarvam.ai/key-management and add it to .env or the sidebar."
        )
    return key


def _headers(api_key: str, json_content: bool = True) -> dict[str, str]:
    headers = {"api-subscription-key": api_key}
    if json_content:
        headers["Content-Type"] = "application/json"
    return headers


def _post_with_retry(
    url: str,
    *,
    retries: int = 2,
    backoff: float = 1.0,
    **kwargs: Any,
) -> requests.Response:
    """POST with lightweight retry on transient 429/5xx responses."""
    last_response: requests.Response | None = None
    for attempt in range(retries + 1):
        response = requests.post(url, **kwargs)
        if response.status_code not in {429, 502, 503, 504} or attempt == retries:
            return response
        last_response = response
        time.sleep(backoff * (attempt + 1))
    assert last_response is not None
    return last_response


_ABBREVIATION_PATTERNS: list[tuple[str, str]] = [
    (r"\bTab\.\s*", "Tablet "),
    (r"\bCap\.\s*", "Capsule "),
    (r"\bSyr\.\s*", "Syrup "),
    (r"\bInj\.\s*", "Injection "),
    (r"\bRx\s*:?", "Prescription:"),
    (r"\bDr\.\s*", "Doctor "),
    (r"\bRs\.\s*", "Rupees "),
    (r"\bA/c\b", "Account"),
    (r"\bBP\b", "Blood Pressure"),
    (r"\bOD\b", "once daily"),
    (r"\bBD\b", "twice daily"),
    (r"\bTDS\b", "three times daily"),
]


def plain_dashes(text: str) -> str:
    """Swap long dashes in model output for commas, which also read better aloud."""
    return re.sub(r"[ \t]*\u2014[ \t]*", ", ", text)


def expand_common_abbreviations(text: str) -> str:
    """Expand common Indian prescription/bill abbreviations before machine translation."""
    expanded = text
    for pattern, replacement in _ABBREVIATION_PATTERNS:
        expanded = re.sub(pattern, replacement, expanded)
    return expanded


def extract_keyterms(text: str, max_terms: int = 20) -> list[str]:
    """Extract distinct domain terms (medicines, acronyms, numbers, capitalized words) for Saaras v4."""
    if not text or not text.strip():
        return []
    candidates: list[str] = []
    # Capitalized brand/clinic/medicine names and acronyms (2+ letters)
    for match in re.findall(r"\b[A-Z][A-Za-z0-9\-]{1,40}\b", text):
        if match.lower() in {
            "the", "and", "for", "with", "only", "your", "dear", "note",
            "date", "time", "name", "from", "this", "that", "into", "after",
            "before", "will", "never", "please", "kindly", "visit", "bring",
        }:
            continue
        candidates.append(match)
    # Dosages / amounts like 40mg, 650mg, 184 kWh
    for match in re.findall(r"\b\d+\s?(?:mg|ml|mcg|kWh|Rs\.?)\b", text, flags=re.IGNORECASE):
        candidates.append(match.strip())

    seen: set[str] = set()
    unique: list[str] = []
    for term in candidates:
        clean = term.strip()[:64]
        key = clean.lower()
        if clean and key not in seen:
            seen.add(key)
            unique.append(clean)
        if len(unique) >= min(max_terms, 50):
            break
    return unique


def chunk_text(text: str, max_chars: int = 950, max_total: int = 2800) -> list[str]:
    """Split text cleanly at newline or word boundaries under API length limits."""
    cleaned = text.strip()[:max_total]
    if not cleaned:
        return []
    pieces: list[str] = []
    remaining = cleaned
    while remaining:
        if len(remaining) <= max_chars:
            pieces.append(remaining)
            break
        split_at = remaining.rfind("\n", 0, max_chars)
        if split_at == -1:
            split_at = remaining.rfind(" ", 0, max_chars)
        if split_at == -1:
            split_at = max_chars
        part = remaining[:split_at].strip()
        if part:
            pieces.append(part)
        remaining = remaining[split_at:].strip()
    return pieces


def _raise_for_api_error(response: requests.Response, service: str) -> None:
    if response.ok:
        return
    try:
        detail = response.json()
    except ValueError:
        detail = response.text.strip()[:400]
    raise SarvamError(f"{service} failed ({response.status_code}): {detail}")


def _extract_json(raw_text: str | None) -> dict[str, Any]:
    """Parse JSON safely even if wrapped in markdown fences."""
    if not raw_text or not str(raw_text).strip():
        raise SarvamError("Sarvam 105B returned empty content (try again or raise max_tokens).")
    cleaned = str(raw_text).strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise SarvamError(f"Could not parse JSON from Sarvam 105B: {cleaned[:400]}") from exc


def _extract_message_text(data: dict[str, Any]) -> str:
    """Pull text from a /v2/chat/completions response, guarding against null content."""
    try:
        choice = data["choices"][0]
        message = choice["message"]
    except (KeyError, IndexError, TypeError) as exc:
        raise SarvamError(f"Unexpected Sarvam 105B response shape: {data}") from exc

    content = message.get("content")
    if isinstance(content, str) and content.strip():
        return plain_dashes(content)

    finish_reason = choice.get("finish_reason")
    usage = data.get("usage") or {}
    if finish_reason == "length":
        raise SarvamError(
            "Sarvam 105B ran out of tokens before replying "
            f"(finish_reason=length, usage={usage})."
        )
    raise SarvamError(
        f"Sarvam 105B returned empty content (finish_reason={finish_reason}, usage={usage})."
    )


# ---------------------------------------------------------------------------
# 1. Document AI (Sarvam Vision)
# ---------------------------------------------------------------------------
def parse_document(
    file_bytes: bytes,
    filename: str,
    mime_type: str = "application/pdf",
    language: str = "en-IN",
    api_key: str | None = None,
    poll_interval: float = 2.0,
    max_wait: float = 90.0,
) -> str:
    """Upload a PDF/image to Sarvam Document AI, poll until done, return extracted text."""
    key = get_api_key(api_key)
    files = [("file", (filename, file_bytes, mime_type))]
    data = {"language": language, "output_format": "md"}

    submit = requests.post(
        f"{BASE_URL}/doc-ai/v1/job/parse",
        headers=_headers(key, json_content=False),
        files=files,
        data=data,
        timeout=60,
    )
    _raise_for_api_error(submit, "Document AI submit")
    job_id = submit.json().get("job_id")
    if not job_id:
        raise SarvamError(f"Document AI did not return a job_id: {submit.text[:300]}")

    deadline = time.monotonic() + max_wait
    status = "pending"
    while time.monotonic() < deadline:
        poll = requests.get(
            f"{BASE_URL}/doc-ai/v1/job/{job_id}/status",
            headers=_headers(key, json_content=False),
            timeout=30,
        )
        _raise_for_api_error(poll, "Document AI status")
        status = str(poll.json().get("status", "")).lower()
        if status in {"completed", "partially_completed"}:
            break
        if status in {"failed", "rejected"}:
            raise SarvamError(f"Document AI job {status}: {poll.text[:300]}")
        time.sleep(poll_interval)
    else:
        raise SarvamError("Document AI timed out. Try a smaller file or paste the text directly.")

    results = requests.get(
        f"{BASE_URL}/doc-ai/v1/job/{job_id}/results",
        headers=_headers(key, json_content=False),
        timeout=60,
    )
    _raise_for_api_error(results, "Document AI results")

    payload = results.json()
    chunks: list[str] = []
    for doc in payload.get("documents", []):
        for page in doc.get("pages", []):
            blocks = sorted(page.get("blocks", []), key=lambda b: b.get("reading_order", 0))
            for block in blocks:
                text = (block.get("text") or "").strip()
                if text:
                    chunks.append(text)
    extracted = "\n".join(chunks).strip()
    if not extracted:
        raise SarvamError("Document AI finished, but no readable text was found.")
    return extracted


# ---------------------------------------------------------------------------
# 2. Sarvam Prism (Decisions API): Scam & Urgency Shield
# ---------------------------------------------------------------------------
def assess_safety_and_urgency(
    document_text: str,
    api_key: str | None = None,
) -> dict[str, Any]:
    """Run Sarvam Prism to score scam risk, urgency, and whether to alert family."""
    key = get_api_key(api_key)
    payload = {
        "model": "sarvam-prism",
        "state": document_text.strip()[:3000],
        "questions": {
            "is_scam": {
                "type": "noul",
                "instructions": (
                    "Is this SMS, letter, or document likely a scam, phishing attempt, "
                    "fraudulent KYC warning, fake prize/refund, or asking for OTP/PIN/money "
                    "via a suspicious link or unknown phone number?"
                ),
            },
            "alert_family": {
                "type": "noul",
                "instructions": (
                    "Should an elderly grandparent share this document with their adult "
                    "children or family members for review or action?"
                ),
            },
            "urgency": {
                "type": "choice",
                "instructions": "How urgent is this document for the reader?",
                "criteria": {
                    "no_rush": "Informational only, no immediate deadline or threat.",
                    "this_week": "Normal action needed soon, such as paying a regular bill or visiting a doctor in days/weeks.",
                    "urgent_today": "High urgency, imminent deadline, medical warning, account block threat, or suspected scam.",
                },
            },
        },
    }
    response = _post_with_retry(
        f"{BASE_URL}/v2/systemone",
        headers=_headers(key),
        json=payload,
        timeout=45,
    )
    _raise_for_api_error(response, "Sarvam Prism")

    answers = response.json().get("answers") or {}
    scam_prob = float((answers.get("is_scam") or {}).get("noul", 0.0))
    family_prob = float((answers.get("alert_family") or {}).get("noul", 0.0))
    urgency_choice = str((answers.get("urgency") or {}).get("choice", "no_rush"))
    urgency_probs = (answers.get("urgency") or {}).get("probabilities") or {}

    return {
        "scam_prob": max(0.0, min(1.0, scam_prob)),
        "alert_family_prob": max(0.0, min(1.0, family_prob)),
        "urgency": urgency_choice,
        "urgency_probs": urgency_probs,
    }


# ---------------------------------------------------------------------------
# 3. Mayura Translation (mayura:v1)
# ---------------------------------------------------------------------------
_SCRIPT_RANGES: dict[str, tuple[str, str]] = {
    "hi-IN": ("\u0900", "\u097F"),  # Devanagari
    "bn-IN": ("\u0980", "\u09FF"),  # Bengali
    "pa-IN": ("\u0A00", "\u0A7F"),  # Gurmukhi
    "gu-IN": ("\u0A80", "\u0AFF"),  # Gujarati
    "od-IN": ("\u0B00", "\u0B7F"),  # Odia
    "ta-IN": ("\u0B80", "\u0BFF"),  # Tamil
    "te-IN": ("\u0C00", "\u0C7F"),  # Telugu
    "kn-IN": ("\u0C80", "\u0CFF"),  # Kannada
    "ml-IN": ("\u0D00", "\u0D7F"),  # Malayalam
}


def _is_already_target_language(text: str, source_code: str, target_code: str) -> bool:
    """Return True when translation via Mayura would be redundant."""
    if target_code == "en-IN" and source_code == "auto":
        return True
    if source_code != "auto" and source_code == target_code:
        return True
    script_range = _SCRIPT_RANGES.get(target_code)
    if script_range and source_code == "auto":
        low, high = script_range
        target_chars = sum(1 for ch in text if low <= ch <= high)
        latin_chars = sum(1 for ch in text if ch.isascii() and ch.isalpha())
        if target_chars >= 15 and target_chars > latin_chars * 2:
            return True
    return False


def translate_text(
    text: str,
    target_language_code: str = "hi-IN",
    source_language_code: str = "auto",
    api_key: str | None = None,
) -> str:
    """Expand abbreviations and translate text using Sarvam Mayura v1."""
    key = get_api_key(api_key)
    cleaned = expand_common_abbreviations(text.strip())
    if not cleaned:
        return ""
    if _is_already_target_language(cleaned, source_language_code, target_language_code):
        return cleaned

    pieces = chunk_text(cleaned, max_chars=950, max_total=2800)

    translated_parts: list[str] = []
    for chunk in pieces:
        payload = {
            "input": chunk,
            "source_language_code": source_language_code,
            "target_language_code": target_language_code,
            "model": "mayura:v1",
        }
        response = _post_with_retry(
            f"{BASE_URL}/translate",
            headers=_headers(key),
            json=payload,
            timeout=60,
        )
        _raise_for_api_error(response, "Mayura Translate")
        part = (response.json().get("translated_text") or "").strip()
        if part:
            translated_parts.append(part)

    return plain_dashes("\n".join(translated_parts))


# ---------------------------------------------------------------------------
# 4. Sarvam 105B: Simplify + Mewari Adaptation + Family Summary + Q&A
# ---------------------------------------------------------------------------
def explain_document_for_grandparents(
    original_text: str,
    translated_text: str,
    language_label: str = "Mewari (मेवाड़ी · Experimental)",
    model_label: str = DEFAULT_MODEL_LABEL,
    api_key: str | None = None,
) -> dict[str, Any]:
    """Turn a confusing document into warm, simple, large-print guidance + family summary."""
    key = get_api_key(api_key)
    lang_cfg = LANGUAGES.get(language_label, LANGUAGES["Hindi (हिन्दी)"])

    system_prompt = f"""You are GharSaathi, a kind, patient family helper explaining confusing documents (prescriptions, lab reports, electricity bills, bank/pension letters) to Indian grandparents.

Language rule: {lang_cfg["prompt_hint"]}

Important safety & clarity rules:
- Preserve EVERY number, date, dosage, time, and rupee amount EXACTLY from the original document. Never invent medical advice or change dosages.
- If it is a medical document, gently remind them to double-check with the doctor or family before changing any medicine.
- Avoid scary jargon. Use short, reassuring sentences.
- Also provide a crisp `hindi_backup` (simple Hindi in Devanagari) so family members or elders can double-check easily.
- Also provide a short `family_whatsapp_summary` in simple English (3-4 lines) so the elder can tap one button to keep their kids/grandkids updated.
- Write `spoken_summary` (3-4 short conversational sentences, plain text, no markdown/emojis/bullets) that sounds warm and clear when read aloud via TTS.
- If the document is a prescription or mentions medicine timings, populate `medicine_schedule` (`morning`, `afternoon`, `night`, `as_needed` arrays with crisp 1-line instructions like "Telma 40mg: 1 tablet after breakfast"). Otherwise leave those arrays empty `[]`.
- If the document looks suspicious or scam-like, list up to 4 plain-language `red_flags` explaining WHY (e.g., "Threatens to block account in 2 hours", "Asks for OTP or ATM PIN", "Uses a suspicious link"). Otherwise leave `red_flags` empty `[]`.

Return ONLY valid JSON matching this exact schema (no markdown fences):
{{
  "doc_type": "e.g., Medicine Prescription / Electricity Bill / Bank Letter / Lab Report / Scam Alert",
  "headline": "Short comforting 1-line summary in target language",
  "simple_points": ["Short point 1", "Short point 2", "Short point 3"],
  "important_dates_or_amounts": ["Key date/amount/dosage preserved accurately"],
  "medicine_schedule": {{
    "morning": ["Short morning dose or empty list"],
    "afternoon": ["Short afternoon dose or empty list"],
    "night": ["Short night dose or empty list"],
    "as_needed": ["Short conditional dose like fever medicine, or empty list"]
  }},
  "red_flags": ["Plain-language warning sign if suspicious, or empty list"],
  "safety_note": "Gentle reminder (e.g., check with doctor / pay before due date)",
  "hindi_backup": "Simple 2-3 sentence Hindi summary in Devanagari",
  "spoken_summary": "Warm 3-4 sentences to read aloud via TTS",
  "family_whatsapp_summary": "Short English summary ready to forward on WhatsApp"
}}"""

    user_content = (
        f"Original document text:\n{original_text.strip()[:3000]}\n\n"
        f"Initial translation (reference):\n{translated_text.strip()[:2500]}"
    )

    payload = _build_chat_payload(
        model_label=model_label,
        system_prompt=system_prompt,
        user_content=user_content,
        temperature=0.4,
        max_tokens=2500,
    )
    response = _post_with_retry(
        f"{BASE_URL}/v2/chat/completions",
        headers=_headers(key),
        json=payload,
        timeout=90,
    )
    _raise_for_api_error(response, f"{model_label}")

    data = response.json()
    content = _extract_message_text(data)
    parsed = _extract_json(content)
    raw_sched = parsed.get("medicine_schedule") if isinstance(parsed.get("medicine_schedule"), dict) else {}
    medicine_schedule = {
        slot: [str(x) for x in (raw_sched.get(slot) or []) if str(x).strip()]
        for slot in ("morning", "afternoon", "night", "as_needed")
    }
    return {
        "doc_type": str(parsed.get("doc_type") or "Document"),
        "headline": str(parsed.get("headline") or ""),
        "simple_points": [str(x) for x in (parsed.get("simple_points") or []) if str(x).strip()],
        "important_dates_or_amounts": [
            str(x) for x in (parsed.get("important_dates_or_amounts") or []) if str(x).strip()
        ],
        "medicine_schedule": medicine_schedule,
        "red_flags": [str(x) for x in (parsed.get("red_flags") or []) if str(x).strip()],
        "safety_note": str(parsed.get("safety_note") or ""),
        "hindi_backup": str(parsed.get("hindi_backup") or ""),
        "spoken_summary": str(parsed.get("spoken_summary") or parsed.get("headline") or ""),
        "family_whatsapp_summary": str(parsed.get("family_whatsapp_summary") or ""),
    }


def answer_followup_question(
    original_text: str,
    question: str,
    language_label: str = "Mewari (मेवाड़ी · Experimental)",
    model_label: str = DEFAULT_MODEL_LABEL,
    api_key: str | None = None,
) -> dict[str, str]:
    """Answer a grandparent's spoken/typed question strictly from the document."""
    key = get_api_key(api_key)
    lang_cfg = LANGUAGES.get(language_label, LANGUAGES["Hindi (हिन्दी)"])

    system_prompt = f"""You are GharSaathi, answering a grandparent's question about their own document.
Language rule: {lang_cfg["prompt_hint"]}

Rules:
- Answer ONLY using facts in the document. If something isn't mentioned, say kindly that it's not written in this paper and suggest asking the doctor or family.
- Preserve every number, date, dosage, and rupee amount accurately.
- Keep it warm, short (2-3 sentences), plain text (no markdown or emojis) so it reads aloud naturally via TTS.

Return ONLY valid JSON:
{{
  "answer": "Warm 2-3 sentence answer in the target language",
  "hindi_backup": "Short simple Hindi version in Devanagari"
}}"""

    payload = _build_chat_payload(
        model_label=model_label,
        system_prompt=system_prompt,
        user_content=f"Document:\n{original_text.strip()[:3000]}\n\nGrandparent's question: {question.strip()}",
        temperature=0.3,
        max_tokens=1200,
    )
    response = _post_with_retry(
        f"{BASE_URL}/v2/chat/completions",
        headers=_headers(key),
        json=payload,
        timeout=60,
    )
    _raise_for_api_error(response, f"{model_label} Q&A")

    content = _extract_message_text(response.json())
    parsed = _extract_json(content)
    return {
        "answer": str(parsed.get("answer") or ""),
        "hindi_backup": str(parsed.get("hindi_backup") or ""),
    }


def help_with_anything(
    user_request: str,
    language_label: str = "Mewari (मेवाड़ी · Experimental)",
    model_label: str = DEFAULT_MODEL_LABEL,
    api_key: str | None = None,
) -> dict[str, Any]:
    """Give a warm, simple, step-by-step answer to any everyday question from a grandparent."""
    key = get_api_key(api_key)
    lang_cfg = LANGUAGES.get(language_label, LANGUAGES["Hindi (हिन्दी)"])

    system_prompt = f"""You are GharSaathi, a kind, patient family helper assisting an Indian grandparent with whatever they need today (phone help, WhatsApp, health reminders, bank/scam doubts, writing a message to family, everyday questions).

Language rule: {lang_cfg["prompt_hint"]}

Important safety rules:
- Use very short, warm, easy-to-follow steps. No confusing technical words.
- Never diagnose medical conditions, prescribe medicines, or ask for OTP/PIN/passwords.
- If the request involves health symptoms, money, legal papers, or a suspicious caller, gently tell them to check with their doctor or family.
- Provide `hindi_backup` (simple 2-3 sentence Hindi summary in Devanagari).
- Provide `family_whatsapp_summary` (short English note ready to share with family if they want help).
- Provide `spoken_summary` (2-4 short, warm, plain-text sentences with no markdown or emojis, ready for slow TTS playback).

Return ONLY valid JSON matching this exact schema (no markdown fences):
{{
  "doc_type": "Short 2-3 word label like Phone Help / Daily Question / Family Message / Safety Check",
  "headline": "Warm, reassuring 1-line answer in target language",
  "simple_points": ["Short step or tip 1", "Short step or tip 2", "Short step or tip 3"],
  "safety_note": "Gentle reminder if relevant (or empty string)",
  "hindi_backup": "Simple 2-3 sentence Hindi version in Devanagari",
  "spoken_summary": "Warm 2-4 sentences to read aloud via TTS",
  "family_whatsapp_summary": "Short English note for family on WhatsApp"
}}"""

    payload = _build_chat_payload(
        model_label=model_label,
        system_prompt=system_prompt,
        user_content=f"Grandparent says: {user_request.strip()[:2000]}",
        temperature=0.4,
        max_tokens=1800,
    )
    response = _post_with_retry(
        f"{BASE_URL}/v2/chat/completions",
        headers=_headers(key),
        json=payload,
        timeout=90,
    )
    _raise_for_api_error(response, f"{model_label} Help")

    content = _extract_message_text(response.json())
    parsed = _extract_json(content)
    return {
        "doc_type": str(parsed.get("doc_type") or "Other Help"),
        "headline": str(parsed.get("headline") or ""),
        "simple_points": [str(x) for x in (parsed.get("simple_points") or []) if str(x).strip()],
        "important_dates_or_amounts": [],
        "safety_note": str(parsed.get("safety_note") or ""),
        "hindi_backup": str(parsed.get("hindi_backup") or ""),
        "spoken_summary": str(parsed.get("spoken_summary") or parsed.get("headline") or ""),
        "family_whatsapp_summary": str(parsed.get("family_whatsapp_summary") or ""),
    }


# ---------------------------------------------------------------------------
# 5. Saaras v4: Speech-to-Text
# ---------------------------------------------------------------------------
def transcribe_audio(
    audio_bytes: bytes,
    filename: str = "question.wav",
    mime_type: str = "audio/wav",
    language_code: str | None = None,
    mode: str = "codemix",
    keyterms: list[str] | None = None,
    api_key: str | None = None,
) -> dict[str, Any]:
    """Transcribe a grandparent's spoken question using Sarvam Saaras v4."""
    key = get_api_key(api_key)
    data: dict[str, str] = {"model": "saaras:v4", "mode": mode}
    if language_code:
        data["language_code"] = language_code
    if keyterms:
        clean_terms = [t.strip()[:64] for t in keyterms if str(t).strip()][:50]
        if clean_terms:
            data["keyterms"] = json.dumps(clean_terms, ensure_ascii=False)
    files = {"file": (filename, audio_bytes, mime_type)}

    response = _post_with_retry(
        f"{BASE_URL}/speech-to-text",
        headers=_headers(key, json_content=False),
        data=data,
        files=files,
        timeout=60,
    )
    _raise_for_api_error(response, "Saaras STT")
    return response.json()


# ---------------------------------------------------------------------------
# 6. Dictate (dictate-v1): Clean Voice Letters to Family
# ---------------------------------------------------------------------------
def _parse_dictate_response(data: dict[str, Any]) -> dict[str, Any]:
    """Normalize Dictate API response into raw transcript + cleaned text."""
    transcript = str(data.get("transcript") or "").strip()
    cleaned = str(data.get("text") or transcript).strip()
    return {
        "transcript": transcript,
        "text": plain_dashes(cleaned),
        "corrections": list(data.get("corrections") or []),
        "model": str(data.get("model") or "dictate-v1"),
    }


def dictate_message(
    audio_bytes: bytes,
    filename: str = "letter.wav",
    mime_type: str = "audio/wav",
    language_code: str = "hi-IN",
    mode: str = "codemix",
    api_key: str | None = None,
) -> dict[str, Any]:
    """Turn a grandparent's voice message into clean, punctuated text via Sarvam Dictate."""
    key = get_api_key(api_key)
    data: dict[str, str] = {
        "model": "dictate-v1",
        "language_code": language_code,
        "mode": mode,
    }
    files = {"file": (filename, audio_bytes, mime_type)}
    response = _post_with_retry(
        f"{BASE_URL}/v2/dictate",
        headers=_headers(key, json_content=False),
        data=data,
        files=files,
        timeout=60,
    )
    _raise_for_api_error(response, "Dictate")
    return _parse_dictate_response(response.json())


# ---------------------------------------------------------------------------
# 7. Bulbul v3: Slow, Warm Text-to-Speech
# ---------------------------------------------------------------------------
def synthesize_speech(
    text: str,
    language_code: str = "hi-IN",
    speaker: str = "priya",
    pace: float = 0.85,
    api_key: str | None = None,
) -> bytes:
    """Convert simplified text into slow, clear WAV audio bytes using Bulbul v3."""
    key = get_api_key(api_key)
    safe_text = text.strip()[:2400]
    if not safe_text:
        raise SarvamError("Nothing to read aloud.")

    payload = {
        "text": safe_text,
        "language_code": language_code,
        "model": "bulbul:v3",
        "speaker": speaker,
        "pace": pace,
    }
    response = _post_with_retry(
        f"{BASE_URL}/text-to-speech",
        headers=_headers(key),
        json=payload,
        timeout=60,
    )
    _raise_for_api_error(response, "Bulbul TTS")

    audios = response.json().get("audios") or []
    if not audios:
        raise SarvamError("Bulbul TTS returned no audio.")
    return base64.b64decode(audios[0])


# ---------------------------------------------------------------------------
# 8. Content Studio: Instant Family Voice Cloning (/voices/*)
# ---------------------------------------------------------------------------
def _extract_cloned_audio_bytes(response: requests.Response) -> bytes:
    """Handle either base64 JSON audio payload or raw binary audio from /voices/clone."""
    content_type = (response.headers.get("Content-Type") or "").lower()
    if "audio/" in content_type or "octet-stream" in content_type:
        if response.content:
            return response.content
    try:
        payload = response.json()
    except ValueError as exc:
        if response.content:
            return response.content
        raise SarvamError("Voice Clone returned an empty response.") from exc

    audio_b64 = payload.get("audio")
    if not audio_b64 and isinstance(payload.get("data"), dict):
        audio_b64 = payload["data"].get("audio")
    if not audio_b64 and isinstance(payload.get("audios"), list) and payload["audios"]:
        audio_b64 = payload["audios"][0]
    if not audio_b64:
        raise SarvamError(f"Voice Clone returned no audio field: {str(payload)[:250]}")
    return base64.b64decode(audio_b64)


def create_cloned_voice(
    audio_bytes: bytes,
    name: str,
    language_code: str = "hi-IN",
    filename: str = "family_voice.wav",
    mime_type: str = "audio/wav",
    remove_background_noise: bool = True,
    api_key: str | None = None,
) -> dict[str, Any]:
    """Create a saved family voice via Sarvam Content Studio Instant Voice Cloning."""
    key = get_api_key(api_key)
    clean_name = name.strip()[:100]
    if not clean_name:
        raise SarvamError("Please enter a name for the family voice.")

    files = {"file": (filename, audio_bytes, mime_type)}
    data = {
        "name": clean_name,
        "language": language_code,
        "remove_background_noise": "true" if remove_background_noise else "false",
    }
    response = _post_with_retry(
        f"{BASE_URL}/voices/create",
        headers=_headers(key, json_content=False),
        data=data,
        files=files,
        timeout=90,
    )
    _raise_for_api_error(response, "Content Studio Voice Create")
    payload = response.json()
    info = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    voice_id = str(info.get("voice_id") or "").strip()
    if not voice_id:
        raise SarvamError(f"Voice Create did not return a voice_id: {str(payload)[:250]}")
    return {
        "voice_id": voice_id,
        "name": str(info.get("name") or clean_name),
        "language": str(info.get("language") or language_code),
        "reference_text": str(info.get("reference_text") or ""),
        "sample_duration_seconds": info.get("sample_duration_seconds"),
    }


def list_cloned_voices(api_key: str | None = None) -> list[dict[str, str]]:
    """List cloned voices saved in the Sarvam workspace."""
    key = get_api_key(api_key)
    response = requests.get(
        f"{BASE_URL}/voices",
        headers=_headers(key, json_content=False),
        timeout=30,
    )
    _raise_for_api_error(response, "Content Studio List Voices")
    payload = response.json()
    raw_items = payload.get("data") or payload.get("voices") or []
    if isinstance(raw_items, dict):
        raw_items = raw_items.get("voices") or []
    voices: list[dict[str, str]] = []
    for item in raw_items:
        if isinstance(item, dict) and item.get("voice_id"):
            voices.append(
                {
                    "voice_id": str(item["voice_id"]),
                    "name": str(item.get("name") or item["voice_id"]),
                    "language": str(item.get("language") or ""),
                }
            )
    return voices


def synthesize_with_cloned_voice(
    text: str,
    voice_id: str,
    language_code: str = "hi-IN",
    api_key: str | None = None,
) -> bytes:
    """Synthesize speech in a saved family voice via Sarvam Content Studio."""
    key = get_api_key(api_key)
    safe_text = text.strip()[:980]
    if not safe_text:
        raise SarvamError("Nothing to speak.")

    data = {
        "voice_id": voice_id.strip(),
        "text": safe_text,
        "language_code": language_code,
    }
    response = _post_with_retry(
        f"{BASE_URL}/voices/clone",
        headers=_headers(key, json_content=False),
        data=data,
        timeout=60,
    )
    _raise_for_api_error(response, "Content Studio Voice Clone")
    return _extract_cloned_audio_bytes(response)


# ---------------------------------------------------------------------------
# 9. Voice Agents (Samvaad): App-Authoring Deployments API
# ---------------------------------------------------------------------------
APPS_BASE_URL = "https://apps.sarvam.ai/api/app-authoring"


def list_voice_agent_deployments(
    org_id: str,
    workspace_id: str,
    api_key: str | None = None,
) -> list[dict[str, Any]]:
    """List deployed Samvaad Voice Agents for a Sarvam org & workspace."""
    key = get_api_key(api_key)
    clean_org = org_id.strip()
    clean_ws = workspace_id.strip()
    if not clean_org or not clean_ws:
        raise SarvamError("Enter both Org ID and Workspace ID to check Voice Agent deployments.")

    url = f"{APPS_BASE_URL}/v1/orgs/{clean_org}/workspaces/{clean_ws}/deployments"
    response = requests.get(
        url,
        headers={"X-API-Key": key},
        timeout=30,
    )
    _raise_for_api_error(response, "Voice Agents Deployments")
    payload = response.json()
    if isinstance(payload, list):
        return payload
    for field in ("deployments", "data", "items"):
        value = payload.get(field)
        if isinstance(value, list):
            return value
    return []


OUTBOUND_BASE_URL = "https://apps.sarvam.ai/api/outbounds"

_AGENT_LANGUAGES = {
    "hi-IN": "Hindi", "gu-IN": "Gujarati", "mr-IN": "Marathi", "ta-IN": "Tamil",
    "te-IN": "Telugu", "kn-IN": "Kannada", "bn-IN": "Bengali", "ml-IN": "Malayalam",
    "pa-IN": "Punjabi", "od-IN": "Odia", "en-IN": "English",
}


def place_voice_agent_call(
    *,
    org_id: str,
    workspace_id: str,
    app_id: str,
    app_version: int,
    connection_id: str,
    agent_phone: str,
    user_phone: str,
    language_code: str = "hi-IN",
    paper_summary: str = "",
    api_key: str | None = None,
) -> str:
    """Ring a phone with a deployed Sarvam Voice Agent. Returns the attempt_id."""
    key = get_api_key(api_key)
    app_config: dict[str, Any] = {
        "app_id": app_id,
        "app_version": int(app_version),
        "connection_config": {
            "connection_id": connection_id,
            "agent_phone_number": agent_phone,
        },
        "app_overrides": {
            "initial_language_name": _AGENT_LANGUAGES.get(language_code, "Hindi")
        },
    }
    if paper_summary.strip():
        app_config["agent_variables"] = {"paper_summary": paper_summary.strip()[:1000]}

    # No retry here: a repeated POST could ring the same person twice.
    response = requests.post(
        f"{OUTBOUND_BASE_URL}/v1/orgs/{org_id}/workspaces/{workspace_id}/outbounds",
        headers={"X-API-Key": key, "Content-Type": "application/json"},
        json={"app_config": app_config, "user_config": {"user_phone_number": user_phone}},
        timeout=30,
    )
    _raise_for_api_error(response, "Voice Agents Call")
    attempt_id = str(response.json().get("attempt_id") or "")
    if not attempt_id:
        raise SarvamError("Voice Agents did not return an attempt_id.")
    return attempt_id


def build_cowork_task_brief(spec: dict[str, Any]) -> str:
    """Turn the agent spec into plain text that can be pasted into Sarvam Cowork."""
    contacts = "\n".join(f"- {c}" for c in spec["trusted_family_contacts"])
    skills = "\n".join(f"- {s}" for s in spec["skills"])
    return (
        f"# {spec['name']}\n\nSchedule: {spec['schedule']}\n\n"
        f"## What to do\n{spec['instructions']}\n\n## Tasks\n{skills}\n\n"
        f"## Family contacts\n{contacts}\n\n"
        f"## Latest paper\n{spec['latest_document_note']}\n"
    )


# ---------------------------------------------------------------------------
# 10. Cowork (Indus Agentic Workspace): Exportable Agent Spec Builder
# ---------------------------------------------------------------------------
def build_cowork_agent_spec(
    language_label: str = "Mewari (मेवाड़ी · Experimental)",
    contacts: list[dict[str, str]] | None = None,
    last_summary: str = "",
) -> dict[str, Any]:
    """Generate a ready-to-configure Sarvam Cowork agent spec for daily elder care."""
    family_lines = [
        f"{c['name']} ({c['phone']})" for c in (contacts or []) if c.get("name") and c.get("phone")
    ]
    return {
        "name": "GharSaathi Daily Family Helper",
        "workspace": "https://indus.sarvam.ai/indus",
        "language": language_label,
        "schedule": "Daily at 08:30 AM IST and 07:30 PM IST",
        "instructions": (
            f"You are GharSaathi, a kind family reminder helper speaking in {language_label}. "
            "Check upcoming bill due dates, doctor follow-up visits, and medicine schedules from "
            "the attached knowledge base. Send short, reassuring reminders. Never diagnose "
            "conditions or request OTP/PIN/passwords. If any message mentions account blocking, "
            "expired KYC, or urgent money transfer, flag it immediately for the family."
        ),
        "trusted_family_contacts": family_lines or ["Add family name & phone inside GharSaathi"],
        "latest_document_note": last_summary.strip() or "No document scanned yet.",
        "skills": [
            "Daily gentle medicine & follow-up check-in",
            "Electricity bill & pension Life Certificate deadline reminder",
            "Scam SMS sanity-check checklist for elders",
        ],
    }
