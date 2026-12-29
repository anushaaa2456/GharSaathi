# 🏡 GharSaathi

**A helper for grandparents: it reads confusing papers aloud, warns about scams, keeps family memories and makes calling home easy.**

[Live app](https://gharsaathi.streamlit.app/) · [Demo video](https://drive.google.com/drive/folders/1SrQCJW_FkwWofoF8bEKV_fsyjpGnZMyt) · Sarvam Year-End Hackathon 2026 · Track 6: Call Family More

| Home | Family memories |
|---|---|
| <img src="docs/home.png" width="280" alt="Home screen with call promise"> | <img src="docs/memories.png" width="280" alt="Memory wall"> |

## The 2027 resolution: call family more
The home screen puts first whoever has waited longest, what to talk about, a one-tap call button and this week's progress. It can read all of that aloud.

## Why I built it
My grandparents speak Mewari, but prescriptions, bills and bank messages arrive in tiny English print. GharSaathi explains them in large text and a slow, clear voice.

## Made for grandparents
One big Call button per person, main actions in Hindi or Mewari, and a **How do I use this?** button that reads the steps aloud.

## Help me do this
A grandparent says what they need. A Cowork agent turns it into a short family note with next steps. It stays "Waiting for family" until a person confirms it is done. The app never orders, pays or books anything.

Setup: create an agent in Cowork named "GharSaathi Helper" with **no connectors** (anyone using the app can send it text), then add its ID as `SARVAM_COWORK_AGENT_ID` in your secrets. Without it, the grandparent's own words are saved and can still be sent.

## Story of the day
One gentle question each day. A grandparent answers by voice, can turn it into a storybook page, hears it back, keeps it and sends it to family in their language.

## The loop: remember, reach out, connect, remember again
| Section | What happens |
|---|---|
| 🏡 **Home** | Who to call, one-tap call or WhatsApp, conversation ideas, and a note after you talk |
| 💌 **Voice Bridge** | Speak a message and translate it, or upload theirs and hear it in your language |
| 🖼️ **Our Memories** | Photos, stories, original voice and search |
| 🤝 **Everyday Help** | Read papers, spot scams, ask for help |

## Try it in one minute
1. Open the live app and tap **Everyday Help**, open **Try an example** and pick **Medicine Slip**.
2. Tap **Explain Clearly & Read Aloud**.
3. Try **Fake Bank Scam** to see the warning.
4. Open **Our Memories**, add a photo and tap **Hear this memory**.

## For family members
- **Settings:** API key, family voice, Voice Agent and Cowork tools appear only at `https://gharsaathi.streamlit.app/?setup=1`. This hides them from grandparents; it is not a password.
- **One-time setup:** add a person on the home screen. Names, numbers and dates stay in this phone's browser.
- **Memories:** add photos and their stories (type or speak), then **Save album**. Photos are not kept after the page closes, so open the album file next time.
- **Contacts and voice:** add `?setup=1` to the app address to open the sidebar, where you can add a family voice (only with that person's permission).
- **Privacy:** photos are not saved by the app. Text and audio you ask it to read or write down are sent to Sarvam.

## Run it yourself
```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env           # Windows: copy. Then add your Sarvam API key
streamlit run app.py
```
Get a key at https://indus.sarvam.ai/key-management. Tests: `python -m unittest discover -s tests`. Live API check: `python test_sarvam.py`. Test a phone call: `python test_call.py +91XXXXXXXXXX`.

## How Sarvam is used
| Product | Job in GharSaathi |
|---|---|
| Document AI | Reads photos and PDFs |
| Sarvam Prism | Scores scam risk and urgency |
| Mayura Translate | Translates papers and letters |
| Sarvam 105B | Explains in simple words, including Mewari (experimental) |
| Token Factory | Lets you compare explanation styles (Gemma 4, Qwen) |
| Saaras | Understands spoken questions |
| Dictate | Cleans up voice letters and memory stories |
| Bulbul | Reads everything aloud, slowly |
| Content Studio | Speaks in a family member's voice |
| Voice Agents | Rings an approved phone (needs setup, see `integrations/voice_agent_prompt.md`) |
| Cowork | Manual step: download a reminder task and paste it into Cowork |

## How a paper flows
```mermaid
flowchart LR
  A[Photo] --> B[Document AI] --> C[Prism scam check] --> D[Mayura] --> E[Sarvam 105B] --> F[Bulbul voice]
  G[Spoken question] --> H[Saaras] --> E
```

## Good to know
- Mewari is not a supported API language. The app adapts Hindi into Mewari, so check the Hindi copy if unsure.
- Explanations can be wrong. Confirm medicines with a doctor and money matters with family.

## Project files
`app.py` (screens), `sarvam_client.py` (API calls), `memories.py` (photo album), `family_notebook.py` (reminders), `ui_helpers.py` (samples and styling).
