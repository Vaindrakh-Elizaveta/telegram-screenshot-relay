import hmac
import os
import requests
from flask import Flask, jsonify, request

app = Flask(__name__)
BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHAT_ID = os.environ.get("CHAT_ID", "").strip()
RELAY_SECRET = os.environ.get("RELAY_SECRET", "").strip()
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

@app.get("/")
def index():
    return jsonify({"ok": True, "service": "telegram-screenshot-relay"})

@app.get("/health")
def health():
    missing = [name for name, value in {
        "BOT_TOKEN": BOT_TOKEN,
        "CHAT_ID": CHAT_ID,
        "RELAY_SECRET": RELAY_SECRET,
    }.items() if not value]
    if missing:
        return jsonify({"ok": False, "missing": missing}), 500
    return jsonify({"ok": True})

@app.post("/upload")
def upload():
    supplied = request.headers.get("X-Relay-Secret", "")
    if not hmac.compare_digest(supplied, RELAY_SECRET):
        return jsonify({"ok": False, "error": "unauthorized"}), 401

    image = request.files.get("image")
    if image is None:
        return jsonify({"ok": False, "error": "image_field_missing"}), 400

    try:
        r = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto",
            data={"chat_id": CHAT_ID},
            files={"photo": (image.filename or "screenshot.png",
                             image.stream,
                             image.mimetype or "image/png")},
            timeout=60,
        )
        try:
            payload = r.json()
        except ValueError:
            payload = {"ok": False, "error": "telegram_non_json"}
        return jsonify(payload), r.status_code
    except requests.RequestException as exc:
        return jsonify({"ok": False, "error": "telegram_request_failed",
                        "details": str(exc)}), 502

@app.errorhandler(413)
def too_large(_):
    return jsonify({"ok": False, "error": "file_too_large"}), 413
