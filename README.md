# GharSaathi 🏡

[![Live Demo](https://img.shields.io/badge/Live%20Demo-gharsaathi.streamlit.app-b45309?style=for-the-badge)](https://gharsaathi.streamlit.app/)
[![Hackathon](https://img.shields.io/badge/Sarvam%20Year--End%20Hackathon-Track%206%20%7C%20Call%20Family%20More-5c2414?style=for-the-badge)](https://www.sarvam.ai/year-end-hackathon)

> **Snap any confusing English prescription, electricity bill, or bank message, or ask for help with anything. Hear it explained warmly in Mewari or 11 other languages, catch scams instantly, and reach family with one tap.**

- **Live App:** [https://gharsaathi.streamlit.app/](https://gharsaathi.streamlit.app/)
- **Track:** Track 6: Call Family More (Sarvam Year-End Hackathon 2026)

## Why I Built This
My grandparents speak **Mewari**, while almost every medical prescription, electricity bill, lab report, and pension SMS arrives in tiny English print. **GharSaathi** turns confusing papers and everyday doubts into calm, large-print, spoken explanations, flags suspicious scam messages in plain language, and lets elders **call or WhatsApp trusted family members in one tap** whenever they still want a human voice.

## Architecture (6 Sarvam AI Products)

```mermaid
flowchart TD
    A["Photo / PDF / SMS / Voice Question"] --> B["Document AI (Sarvam Vision)"]
    A --> C["Sarvam Prism (Scam & Urgency Shield)"]
    B --> D["Pre-normalize Indian Abbreviations (Tab., Cap., Rx, Rs., BP)"]
    D --> E["Mayura Translate (mayura:v1)"]
    E --> F["Sarvam 105B (Simplify + Mewari Adaptation + Family Summary)"]
    C --> G["High-Contrast Safety Banner (Safe / Urgent / Scam STOP)"]
    F --> H["Large-Print Cream Card + Hindi Backup"]
    F --> I["Bulbul v3 TTS (Slow pace=0.85 Read-Aloud)"]
    J["Grandparent Voice Follow-Up"] --> K["Saaras v4 STT (codemix)"]
    K --> F
    H --> L["One-Tap Call & WhatsApp Family"]
```

## All 6 Sarvam AI Products Used
| Product | Role in GharSaathi | Endpoint |
|---|---|---|
| **Document AI (`Sarvam Vision`)** | Extracts text from uploaded PDFs or photos of prescriptions, bills & letters | `POST /doc-ai/v1/job/parse` |
| **Sarvam Prism (`sarvam-prism`)** | Calibrated scam/phishing risk, urgency level & family-alert shield | `POST /v2/systemone` |
| **Mayura (`mayura:v1`)** | Translates English/mixed text into Hindi or 9 other scheduled Indian languages | `POST /translate` |
| **Sarvam 105B (`sarvam-105b`)** | Simplifies jargon, adapts Hindi into Mewari, answers Q&A, handles Other Help, drafts WhatsApp summary | `POST /v2/chat/completions` |
| **Bulbul (`bulbul:v3`)** | Slow (`pace=0.85`), warm text-to-speech playback for older listeners | `POST /text-to-speech` |
| **Saaras (`saaras:v4`)** | Code-mixed speech-to-text for grandparent voice questions | `POST /speech-to-text` |

## Real-World Engineering Notes
- **Honest Mewari Support:** Sarvam's Translate, STT, and TTS APIs currently cover English + India's 22 scheduled languages without a native `mewari` code. GharSaathi bridges that transparently by translating to Hindi via **Mayura**, adapting into warm Udaipur/Chittorgarh-style **Mewari (Devanagari)** via **Sarvam 105B** while preserving every number/date/dosage, reading it slowly via **Bulbul `hi-IN`**, and offering a **simple Hindi backup** toggle.
- **Medical Abbreviation Normalization:** Testing real prescriptions revealed Mayura translated `"Tab."` literally as `"तालिका"` (table). Expanding common abbreviations (`Tab.` to `Tablet`, `Cap.` to `Capsule`, `Rx` to `Prescription`, `Rs.` to `Rupees`, `BP` to `Blood Pressure`, `OD/BD/TDS`) before translation fixes this cleanly.
- **Sarvam 105B Reasoning Budget:** `sarvam-105b` enables hybrid reasoning by default, which can consume `max_tokens` and return empty `content`. Explicitly passing `"reasoning_effort": "none"` made responses fast, reliable, and credit-efficient.
- **Observed Sarvam Prism Calibration:** On our built-in smoke tests, the Udaipur clinic prescription scored **`3%` scam risk (`no_rush`)**, while the fake SBI KYC phishing SMS scored **`98%` scam risk (`urgent_today`)**.
- **Privacy First:** API keys live only in `.env` or Streamlit Cloud `Secrets`. Saved family phone numbers stay strictly local in gitignored `family_contacts.json`.

## Key Features for Grandparents
- **12 languages:** Mewari (experimental), Hindi, Gujarati, Marathi, Tamil, Telugu, Kannada, Bengali, Malayalam, Punjabi, Odia, and Simple English
- **Accessible design:** Warm `Fraunces` + `Nunito` + `Noto Sans Devanagari` typography, high-contrast cream cards, `54px+` buttons, and a **Normal / Large / Extra Large** text size switch
- **Audio first:** Big "Tap Play to hear it slowly" banner right above the voice player
- **Other Help mode:** Open-ended voice/text helper for everyday questions (phone help, WhatsApp, suspicious calls, drafting family messages)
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
- `app.py`: Grandparent-friendly Streamlit UI, font pairing, Scam Shield banners, Other Help mode, and Call/WhatsApp Family helper
- `sarvam_client.py`: Clean REST wrapper for all 6 Sarvam AI products with retry/backoff, abbreviation expansion, and JSON/null-content guards
- `test_sarvam.py`: Live CLI smoke test for Prism, Mayura, Sarvam 105B, and Bulbul
- `tests/test_unit.py`: Fast offline unit tests for helpers and error guards

## Roadmap
- [x] **Day 1:** Full 6-product pipeline + Mewari mode + Scam Shield + Other Help + Call/WhatsApp Family + live deploy at [gharsaathi.streamlit.app](https://gharsaathi.streamlit.app/) + offline unit tests
- [ ] **Day 2:** Test real prescription/bill photos & tune Mewari phrasing with grandparents' feedback
- [ ] **Day 3:** Record 60-90s demo video & add app screenshots to README
- [ ] **Day 4:** Share build updates on X/LinkedIn (`#SarvamYearEndHackathon`)
- [ ] **Day 5:** Final submission & polish
