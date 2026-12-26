# GharSaathi 🏡

[![Live Demo](https://img.shields.io/badge/Live%20Demo-gharsaathi.streamlit.app-b45309?style=for-the-badge)](https://gharsaathi.streamlit.app/)
[![Hackathon](https://img.shields.io/badge/Sarvam%20Year--End%20Hackathon-Track%206%20%7C%20Call%20Family%20More-5c2414?style=for-the-badge)](https://www.sarvam.ai/year-end-hackathon)
[![Sarvam Products](https://img.shields.io/badge/Sarvam%20AI%20Products-11%20of%2011%20Integrated-d97706?style=for-the-badge)](https://docs.sarvam.ai/)

> **Snap any confusing English prescription, electricity bill, or bank message, ask for help with anything, or send a clean voice letter home. Hear warm explanations in Mewari or 11 other languages, optionally in a family member's own cloned voice, catch scams instantly, and reach family in one tap.**

- **Live App:** [https://gharsaathi.streamlit.app/](https://gharsaathi.streamlit.app/)
- **Track:** Track 6: Call Family More (Sarvam Year-End Hackathon 2026)

## Why I Built This
My grandparents speak **Mewari**, while almost every medical prescription, electricity bill, lab report, and pension SMS arrives in tiny English print. **GharSaathi** turns confusing papers and everyday doubts into calm, large-print, spoken explanations, flags suspicious scam messages in plain language, turns rambling voice updates into clean WhatsApp letters, and lets elders **call or WhatsApp trusted family members in one tap**.

## Architecture (All 11 Sarvam AI Products)

```mermaid
flowchart TD
    A["Photo / PDF / SMS / Question"] --> B["Document AI (Sarvam Vision)"]
    A --> C["Sarvam Prism (Scam & Urgency Shield)"]
    B --> D["Normalize Indian Abbreviations (Tab., Cap., Rx, Rs., BP)"]
    D --> E["Mayura Translate (mayura:v1)"]
    E --> F["Sarvam 105B / Token Factory (Gemma 4, Qwen 3.8)"]
    C --> G["Safety Banner (Safe / Urgent / Scam STOP)"]
    F --> H["Large-Print Cream Card + Save/Print Summary"]
    F --> I["Content Studio (Cloned Family Voice) or Bulbul v3 TTS"]
    J["Grandparent Voice Question"] --> K["Saaras v4 STT (codemix)"]
    K --> F
    L["Voice Letter to Family"] --> M["Dictate v1 (Clean + Punctuate)"]
    M --> E
    H --> N["One-Tap Call & WhatsApp Family"]
    H --> O["Voice Agents (Samvaad API + Phone Blueprint)"]
    H --> P["Cowork (Exportable Daily Reminder Agent Spec)"]
```

## All 11 Sarvam AI Products Used
| Product | Role in GharSaathi | Integration |
|---|---|---|
| **Document AI (`Sarvam Vision`)** | Extracts text from uploaded PDFs or photos of prescriptions, bills & letters | `POST /doc-ai/v1/job/parse` |
| **Sarvam Prism (`sarvam-prism`)** | Calibrated scam/phishing risk, urgency level & family-alert probability shield | `POST /v2/systemone` |
| **Mayura (`mayura:v1`)** | Translates English/Indian text for explanations and Voice Letter English copies | `POST /translate` |
| **Sarvam 105B (`sarvam-105b`)** | Simplifies jargon, adapts Hindi into Mewari, answers Q&A, handles Other Help | `POST /v2/chat/completions` |
| **Token Factory** | Family model switcher (`gemma4`, `qwen38-27b`) to compare Mewari phrasing quality | `POST /v2/chat/completions` |
| **Saaras (`saaras:v4`)** | Code-mixed speech-to-text for grandparent voice questions | `POST /speech-to-text` |
| **Dictate (`dictate-v1`)** | Turns spoken **Voice Letters to Family** into clean, punctuated text without filler words | `POST /v2/dictate` |
| **Bulbul (`bulbul:v3`)** | Slow (`pace=0.85`), warm text-to-speech playback (default & fallback voice) | `POST /text-to-speech` |
| **Content Studio (Voice Cloning)** | Clones a child/grandchild's voice from a 10 to 15s clip so papers sound familiar | `POST /voices/create` & `/voices/clone` |
| **Voice Agents (Samvaad)** | App-authoring deployments check + ready phone-call companion prompt blueprint | `GET /api/app-authoring/v1/.../deployments` + `integrations/voice_agent_prompt.md` |
| **Cowork (Indus Workspace)** | Generates a downloadable daily medicine/bill reminder agent spec & skill (no-code workspace) | `build_cowork_agent_spec()` + `integrations/cowork_skill.md` |

*(Transparency note: 9 products run as direct live API calls from GharSaathi; `Voice Agents` uses the Samvaad workspace deployments API plus a ready prompt blueprint, and `Cowork` is a no-code workspace on `indus.sarvam.ai/indus` so GharSaathi exports a ready-to-import agent JSON spec & skill.)*

## Real-World Engineering Notes
- **Honest Mewari Support:** Sarvam's Translate, STT, and TTS APIs currently cover English + India's 22 scheduled languages without a native `mewari` code. GharSaathi bridges that transparently with **few-shot Udaipur/Chittorgarh-style Mewari (Devanagari) examples** in **Sarvam 105B** (or **Token Factory** models) after **Mayura** Hindi translation, preserving every number/date/dosage, reading slowly via **Bulbul `hi-IN`** (or a cloned family voice), and offering a **simple Hindi backup** toggle.
- **Saaras v4 Keyterms & Prism Q&A Safety:** Voice follow-up questions automatically extract medicine names, clinics, and dosages from the scanned paper (`extract_keyterms()`) as `saaras:v4` `keyterms` JSON biasing, and **Sarvam Prism** checks follow-up questions for scam/urgency risk too.
- **Daily Medicine Schedule & Scam Red Flags:** Prescriptions render as a crisp **Morning / Afternoon / Night / Only If Needed** card, and suspicious messages list plain-language **warning signs** so grandparents learn to spot scams themselves.
- **Medical Abbreviation Normalization:** Testing real prescriptions revealed Mayura translated `"Tab."` literally as `"तालिका"` (table). Expanding common abbreviations (`Tab.` to `Tablet`, `Cap.` to `Capsule`, `Rx` to `Prescription`, `Rs.` to `Rupees`, `BP` to `Blood Pressure`, `OD/BD/TDS`) before translation fixes this cleanly.
- **Sarvam 105B Reasoning Budget:** `sarvam-105b` and `qwen38-27b` enable reasoning by default, which can consume `max_tokens` and return empty `content`. Explicitly passing `"reasoning_effort": "none"` (while omitting it for `gemma4`) keeps replies fast, reliable, and credit-efficient.
- **Observed Sarvam Prism Calibration:** On our built-in smoke tests, the Udaipur clinic prescription scored **`3%` scam risk (`no_rush`)**, while the fake SBI KYC phishing SMS scored **`98%` scam risk (`urgent_today`)**.
- **Spoken Scam Alerts & Graceful Fallbacks:** When scam risk is 50% or higher, TTS prepends a spoken warning before the summary. If Content Studio voice cloning or TTS ever hiccups, GharSaathi falls back cleanly without hiding the explanation card.
- **Privacy First:** API keys live only in `.env` or Streamlit Cloud `Secrets`. Saved family phone numbers stay strictly local in gitignored `family_contacts.json`.

## Key Features for Grandparents
- **12 languages:** Mewari (experimental), Hindi, Gujarati, Marathi, Tamil, Telugu, Kannada, Bengali, Malayalam, Punjabi, Odia, and Simple English
- **Accessible warm theme:** Forced cream light theme (`.streamlit/config.toml`), `Fraunces` + `Nunito` + `Noto Sans Devanagari` fonts, `54px+` buttons, and a **Normal / Large / Extra Large** text size switch
- **Voice Letter to Family (`Dictate`):** Speak naturally, strip filler words, keep an English copy for grandkids, send via WhatsApp in one tap
- **Family Memory & Call Reminder Notebook (`🎂 Birthdays & Calls`):** Remember every contact with a one-line note, log birthdays & anniversaries, set weekly/biweekly/monthly call reminders, mark calls done, generate warm AI wishes in Mewari/Hindi, export real phone-calendar **`.ics`** reminders, and keep a private JSON backup
- **Family Voice (`Content Studio`):** Record a 10 to 15s clip of a loved one so elders hear a familiar voice
- **Save / Print Summary:** Download a clean large-print `.txt` summary card
- **Still confused? Talk to your family:** One-tap `Call` (`tel:`) and `WhatsApp` buttons prefilled with the paper summary

## Quick Setup (Local)
```bash
# 1. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate   # macOS/Linux: source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Add your Sarvam API key
copy .env.example .env   # macOS/Linux: cp .env.example .env
# Edit .env with your key from https://indus.sarvam.ai/key-management

# 4. Run offline unit tests (no API credits used)
python -m unittest discover -s tests -v

# 5. (Optional) Run live API smoke test
python test_sarvam.py

# 6. Launch GharSaathi
streamlit run app.py
```

## Deploy Free on Streamlit Community Cloud
1. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub.
2. Click **Create app**, pick repository **`anushaaa2456/GharSaathi`**, branch **`main`**, main file **`app.py`**.
3. Open **Advanced settings > Secrets** and paste:
   ```toml
   SARVAM_API_KEY = "your_sarvam_api_key_here"
   ```
4. Click **Deploy**.

## Project Structure
- `app.py`: Streamlit UI flow, mode routing (Paper, Other Help, Voice Letter, Birthdays & Calls), side-by-side Token Factory comparison, and always-visible Call/WhatsApp Family
- `ui_helpers.py`: Sample documents, localized scam warnings & Q&A hints (12 languages), SHA-256 audio dedup, phone formatters, and theme CSS
- `family_notebook.py`: Pure-Python birthday/anniversary countdowns, recurring call reminder logic, RFC 5545 `.ics` calendar exporter, and printable HTML summary card generator
- `sarvam_client.py`: Clean REST wrapper for all 11 Sarvam AI ecosystem products (9 direct REST APIs, Samvaad deployments check, Cowork spec builder) with retry/backoff, abbreviation expansion, `saaras:v4` keyterms, and JSON/null-content guards
- `.streamlit/config.toml`: Warm cream light theme configuration
- `test_sarvam.py`: Live CLI smoke test for Prism, Mayura, Sarvam 105B, and Bulbul
- `tests/test_unit.py`: Fast offline unit tests covering helpers, parsers, retry logic, notebook, printable HTML, and localization
