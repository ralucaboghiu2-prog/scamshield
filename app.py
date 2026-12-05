import os
import json
import requests
from flask import Flask, request, jsonify, render_template, Response

app = Flask(__name__, template_folder=".")

GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
ELEVEN_KEY = os.environ.get("ELEVENLABS_API_KEY", "")
ELEVEN_VOICE = os.environ.get("ELEVEN_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")

PROMPT = """You are ScamShield, a fraud analyst who protects non-technical people.
Analyze the message below. Reply in the SAME language as the message.
Return ONLY JSON with exactly these keys:
- "verdict": one of "SCAM", "SUSPICIOUS", "LOOKS SAFE"
- "risk": integer 0-100
- "summary": one plain sentence explaining the verdict
- "red_flags": list of up to 5 short strings, each naming a specific warning sign found in the message (empty if none)
- "what_to_do": list of up to 4 short, concrete next steps
- "spoken": 2-3 calm, simple sentences to read aloud to an elderly person
Never invent details that are not in the message.

MESSAGE:
"""


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/analyze", methods=["POST"])
def analyze():
    text = (request.get_json(silent=True) or {}).get("text", "").strip()
    if not text:
        return jsonify(error="Paste a message first."), 400
    if len(text) > 4000:
        return jsonify(error="Message is too long (4000 characters max)."), 400
    if not GEMINI_KEY:
        return jsonify(error="Server is missing GEMINI_API_KEY."), 500

    models = [m for m in [GEMINI_MODEL, "gemini-3.8-flash", "gemini-2.5-flash", "gemini-flash-latest"] if m]
    body = {
        "contents": [{"parts": [{"text": PROMPT + text}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
    }
    last = ""
    for model in dict.fromkeys(models):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        try:
            r = requests.post(url, headers={"x-goog-api-key": GEMINI_KEY}, json=body, timeout=40)
            if r.status_code != 200:
                last = f"{model}: HTTP {r.status_code} {r.text[:300]}"
                app.logger.error(last)
                continue
            raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            data = json.loads(raw.replace("```json", "").replace("```", "").strip())
            return jsonify(data)
        except Exception as e:
            last = f"{model}: {type(e).__name__} {e}"
            app.logger.exception("analyze failed")
    return jsonify(error="Analysis failed. Details: " + last[:400]), 502


@app.route("/api/speak", methods=["POST"])
def speak():
    text = (request.get_json(silent=True) or {}).get("text", "").strip()[:800]
    if not text:
        return jsonify(error="Nothing to read."), 400
    if not ELEVEN_KEY:
        return jsonify(error="Server is missing ELEVENLABS_API_KEY."), 500
    try:
        r = requests.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVEN_VOICE}",
            headers={"xi-api-key": ELEVEN_KEY, "Content-Type": "application/json"},
            json={"text": text, "model_id": "eleven_multilingual_v2"},
            timeout=40,
        )
        if r.status_code != 200:
            app.logger.error("elevenlabs %s %s", r.status_code, r.text[:300])
            return jsonify(error=f"ElevenLabs HTTP {r.status_code}: {r.text[:250]}"), 502
        return Response(r.content, mimetype="audio/mpeg")
    except Exception as e:
        app.logger.exception("speak failed")
        return jsonify(error=f"{type(e).__name__}: {e}"), 502


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)), debug=True)
