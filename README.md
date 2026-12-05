# ScamShield

Paste a suspicious text or email. ScamShield says whether it's a scam, why, and what to do, then reads the answer aloud for people who struggle with screens. It also has a practice mode that trains people to spot scams.

## Built with
- Google Gemini API: analyzes the message and returns a structured verdict (JSON)
- ElevenLabs: reads the warning aloud in a natural voice
- Flask (Python), vanilla HTML/JS
- DigitalOcean App Platform: hosting

## Run locally
```
pip install -r requirements.txt
export GEMINI_API_KEY=...
export ELEVENLABS_API_KEY=...
python app.py
```
Open http://localhost:8080

## Deploy on DigitalOcean App Platform
Run command: `gunicorn app:app --bind 0.0.0.0:8080`
Add `GEMINI_API_KEY` and `ELEVENLABS_API_KEY` as encrypted environment variables.
