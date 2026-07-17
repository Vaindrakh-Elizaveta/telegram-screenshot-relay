import hmac
import os

import requests
from flask import Flask, jsonify, request


app = Flask(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHAT_ID = os.environ.get("CHAT_ID", "").strip()
RELAY_SECRET = os.environ.get("RELAY_SECRET", "").strip()


@app.get("/")
def index():
    return jsonify({
        "ok": True,
        "service": "telegram-screenshot-relay"
    })


@app.get("/health")
def health():
    missing = []

    if not BOT_TOKEN:
        missing.append("BOT_TOKEN")

    if not CHAT_ID:
        missing.append("CHAT_ID")

    if not RELAY_SECRET:
        missing.append("RELAY_SECRET")

    if missing:
        return jsonify({
            "ok": False,
            "missing": missing
        }), 500

    return jsonify({
        "ok": True
    })


@app.post("/upload")
def upload():
    try:
        supplied_secret = request.headers.get(
            "X-Relay-Secret",
            ""
        )

        if not hmac.compare_digest(
            supplied_secret,
            RELAY_SECRET
        ):
            return jsonify({
                "ok": False,
                "error": "unauthorized"
            }), 401

        image = request.files.get("image")

        if image is None:
            return jsonify({
                "ok": False,
                "error": "image_missing"
            }), 400

        image_data = image.read()

        if not image_data:
            return jsonify({
                "ok": False,
                "error": "empty_image"
            }), 400

        telegram_response = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto",
            data={
                "chat_id": CHAT_ID
            },
            files={
                "photo": (
                    "screenshot.png",
                    image_data,
                    "image/png"
                )
            },
            timeout=60
        )

        try:
            result = telegram_response.json()

        except ValueError:
            result = {
                "ok": False,
                "error": "telegram_non_json",
                "telegram_status":
                    telegram_response.status_code,
                "telegram_response":
                    telegram_response.text[:1000]
            }

        return (
            jsonify(result),
            telegram_response.status_code
        )

    except requests.RequestException as error:
        print(
            f"TELEGRAM REQUEST ERROR: "
            f"{type(error).name}: {error}",
            flush=True
        )

        return jsonify({
            "ok": False,
            "error": type(error).name,
            "details": str(error)
        }), 502

    except Exception as error:
        print(
            f"UPLOAD ERROR: "
            f"{type(error).name}: {error}",
            flush=True
        )

        return jsonify({
            "ok": False,
            "error": type(error).name,
            "details": str(error)
        }), 500
