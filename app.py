
import os, json, requests
from flask import Flask, request, jsonify
from dotenv import load_dotenv

# Load .env if present
load_dotenv()

# === Required environment variables ===
TG_BOT_TOKEN = os.getenv("TG_BOT_TOKEN")
WA_GATEWAY_BASE = os.getenv("WA_GATEWAY_BASE")
WA_GATEWAY_AUTH = os.getenv("WA_GATEWAY_AUTH")
CHANNEL_MAP_PATH = os.getenv("CHANNEL_MAP_JSON", "channel_map.json")

if not TG_BOT_TOKEN or not WA_GATEWAY_BASE or not WA_GATEWAY_AUTH:
    raise RuntimeError("Missing env: TG_BOT_TOKEN / WA_GATEWAY_BASE / WA_GATEWAY_AUTH")

with open(CHANNEL_MAP_PATH, "r", encoding="utf-8") as f:
    CHANNEL_MAP = json.load(f)

app = Flask(__name__)

def tg_get_file_url(file_id):
    """Get a direct download URL for a Telegram file_id."""
    r = requests.get(
        "https://api.telegram.org/bot{}/getFile".format(TG_BOT_TOKEN),
        params={"file_id": file_id},
        timeout=20
    )
    r.raise_for_status()
    file_path = r.json()["result"]["file_path"]
    return "https://api.telegram.org/file/bot{}/{}".format(TG_BOT_TOKEN, file_path)

def map_to_channel(chat_id, thread_id):
    """Resolve Telegram chat/thread to a WhatsApp Channel ID using CHANNEL_MAP."""
    key_with_thread = "{}:{}".format(chat_id, thread_id) if thread_id is not None else None
    key_chat = "{}".format(chat_id)
    if key_with_thread and key_with_thread in CHANNEL_MAP:
        return CHANNEL_MAP.get(key_with_thread)
    return CHANNEL_MAP.get(key_chat)

def wa_headers():
    return {"Authorization": "Bearer {}".format(WA_GATEWAY_AUTH)}

def wa_send_text(channel_id, text):
    """
    Send a text message to the WhatsApp Channel/Newsletter.
    Adjust payload fields according to your gateway spec.
    """
    url = "{}/messages".format(WA_GATEWAY_BASE.rstrip("/"))
    payload = {
        "to": channel_id,
        "type": "text",
        "text": {"body": text}
    }
    r = requests.post(url, json=payload, headers=wa_headers(), timeout=30)
    r.raise_for_status()
    return r.json()

def wa_send_media(channel_id, media_url, media_type, caption=None):
    """
    Send media to the WhatsApp Channel/Newsletter via direct URL.
    For gateways requiring pre-upload, add an upload step here to obtain media_id.
    media_type: 'image' | 'video' | 'document'
    """
    url = "{}/messages".format(WA_GATEWAY_BASE.rstrip("/"))
    body = { "link": media_url }
    if caption:
        body["caption"] = caption
    payload = {
        "to": channel_id,
        "type": media_type,
        media_type: body
    }
    r = requests.post(url, json=payload, headers=wa_headers(), timeout=60)
    r.raise_for_status()
    return r.json()

@app.post("/telegram_webhook")
def telegram_webhook():
    upd = request.get_json(force=True, silent=True) or {}
    msg = upd.get("message") or upd.get("channel_post") or {}
    if not msg:
        return "ok"

    chat_id = msg["chat"]["id"]
    thread_id = msg.get("message_thread_id")

    # Find mapping
    channel_id = map_to_channel(chat_id, thread_id)
    if not channel_id:
        return jsonify({"skip": "no-mapping", "chat_id": chat_id, "thread_id": thread_id})

    # Text
    if "text" in msg and msg["text"]:
        text = msg["text"].strip()
        if text:
            wa_send_text(channel_id, text)
            return jsonify({"ok": True, "type": "text"})

    # Photo (choose the largest size)
    if "photo" in msg and msg["photo"]:
        sizes = msg["photo"]
        file_id = sizes[-1]["file_id"]
        url = tg_get_file_url(file_id)
        caption = msg.get("caption")
        wa_send_media(channel_id, url, "image", caption)
        return jsonify({"ok": True, "type": "image"})

    # Video
    if "video" in msg and msg["video"]:
        file_id = msg["video"]["file_id"]
        url = tg_get_file_url(file_id)
        caption = msg.get("caption")
        wa_send_media(channel_id, url, "video", caption)
        return jsonify({"ok": True, "type": "video"})

    # Document (PDF/ZIP/etc.)
    if "document" in msg and msg["document"]:
        file_id = msg["document"]["file_id"]
        url = tg_get_file_url(file_id)
        caption = msg.get("caption")
        wa_send_media(channel_id, url, "document", caption)
        return jsonify({"ok": True, "type": "document"})

    # Unsupported message types can be added here (audio, sticker, etc.)
    return jsonify({"skip": "unsupported"})
