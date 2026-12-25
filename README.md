# GharSaathi 🏡

> **Snap any confusing English prescription, electricity bill, or bank letter. Hear it explained warmly in Mewari or any Indian language, and keep family in the loop.**

Built for **Track 6: Call Family More** at the **Sarvam Year-End Hackathon 2026**.

## Why I Built This
My grandparents speak **Mewari**, while almost every medical prescription, electricity bill, lab report, and pension SMS arrives in tiny English print. **GharSaathi** turns those papers into calm, large-print, spoken explanations, and creates a one-tap **WhatsApp summary** so kids and grandkids stay in the loop.

## Note on Mewari Support
Sarvam's Translate, STT, and TTS APIs currently cover English + India's 22 scheduled languages (`hi-IN`, `gu-IN`, etc.) and do not yet have a native `mewari` language code. **GharSaathi** bridges that honestly:
1. Translates the document to **Hindi (`hi-IN`)** via **Mayura (`mayura:v1`)**
2. Adapts it into warm, everyday **Mewari (Devanagari script)** via **Sarvam 105B**, while strictly preserving numbers, dates, dosages, and rupee amounts
3. Reads it aloud slowly (`pace=0.85`) via **Bulbul (`bulbul:v3`)** using `hi-IN`
4. Includes a **Hindi backup** toggle so family can double-check easily

## All 6 Sarvam AI Products Used
- **Document AI (`Sarvam Vision`)**: Extracts text from uploaded PDFs or photos (`/doc-ai/v1/job/parse`)
- **Sarvam Prism (`sarvam-prism`)**: Scam/phishing risk, urgency level & family-alert probability shield (`/v2/systemone`)
- **Mayura (`mayura:v1`)**: Translates into Hindi or 10 other Indian languages (`/translate`)
- **Sarvam 105B (`sarvam-105b`)**: Simplifies jargon, adapts to Mewari, answers follow-up questions, drafts WhatsApp family summary (`/v2/chat/completions`)
- **Bulbul (`bulbul:v3`)**: Slow, warm text-to-speech playback for elders (`/text-to-speech`)
- **Saaras (`saaras:v4`)**: Voice question transcription in code-mixed / Indian languages (`/speech-to-text`)

## Quick Setup
```bash
# 1. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate   # macOS/Linux: source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Add your Sarvam API key
copy .env.example .env   # macOS/Linux: cp .env.example .env
# Edit .env with your key from https://indus.sarvam.ai/key-management

# 4. (Optional) Test the APIs from CLI
python test_sarvam.py

# 5. Launch GharSaathi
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

## Roadmap
- [x] **Day 1:** Full 6-product pipeline + Mewari mode + Scam Shield + grandparent-friendly UI + one-tap Call/WhatsApp Family helper
- [ ] **Day 2:** Test with real photos & tune Mewari prompts with my grandparents' feedback
- [ ] **Day 3:** Voice-to-family-note reply & accessibility polish
- [ ] **Day 4:** Deploy live link + record 60–90s demo video
- [ ] **Day 5:** Final submission & Sarvam product feedback on dialect support
