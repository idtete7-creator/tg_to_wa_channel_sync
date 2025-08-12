
# Telegram → WhatsApp Channel Sync (Non‑official WA Web API)

This minimal service listens to your Telegram bot webhook and forwards messages to a WhatsApp Channel (a.k.a. Newsletter) using a WhatsApp Web‑based gateway (third‑party or self‑hosted).

> ⚠️ WhatsApp Cloud/Official API does **not** support posting to Channel. This project uses a WhatsApp Web gateway (scan‑to‑login). Use at your own risk.

## 1) What you need
- A server (Ubuntu/Debian recommended), public HTTPS endpoint (ngrok/Cloudflare Tunnel also OK for testing).
- Telegram Bot Token.
- WhatsApp Web gateway (third‑party like whapi.cloud / Wassenger, or self‑hosted WAHA/Baileys). Get:
  - **API Base URL** (e.g., `https://api.example.com`)
  - **Auth token / API key**
  - **Target WhatsApp Channel/Newsletter ID** (from your gateway panel/API)

## 2) Install
```bash
sudo apt update && sudo apt install -y python3-pip
cd tg_to_wa_channel_sync
pip3 install -r requirements.txt
```

## 3) Configure
Fill your values in `.env` (copy from `.env.example`) and in `channel_map.json`.

- `channel_map.json` maps Telegram (chat_id + thread_id) → your WhatsApp Channel ID.
  - If a message has **no** thread_id, the code falls back to the `chat_id` key.
  - Example:
    ```json
    {
      "-1002704690371:142": "CH_xxx_VPLAY88",
      "-1002704690371:5":   "CH_xxx_811C",
      "-1002704690371:157": "CH_xxx_128CUCI",
      "-1002704690371:4":   "CH_xxx_GSLOT16",
      "-1002704690371":     "CH_default_for_whole_group"
    }
    ```

## 4) Run
```bash
# Load env
set -a; source .env; set +a

# Start
gunicorn -b 0.0.0.0:8000 app:app
```

## 5) Set Telegram webhook
```bash
curl -X POST "https://api.telegram.org/bot${TG_BOT_TOKEN}/setWebhook"   -d "url=https://YOUR_DOMAIN_OR_IP/telegram_webhook"
```

## 6) Systemd (optional)
```bash
sudo cp deploy/tgwa.service /etc/systemd/system/tgwa.service
sudo systemctl daemon-reload
sudo systemctl enable tgwa --now
sudo systemctl status tgwa
```

## 7) How it works (high‑level)
1. Telegram bot receives messages (text, photo, video, document) → webhook → this service.
2. Service maps source `chat_id + thread_id` → target WhatsApp Channel ID.
3. For text: send directly.
4. For media: get Telegram file direct link → send via gateway (either by direct URL or by pre‑upload then send).

## 8) Notes
- This is a **minimal working** example. Different gateways have slightly different payloads and endpoints:
  - Some accept direct media link (as shown).
  - Some require uploading media first, get a `media_id`, then send the message with that id.
- Adjust `wa_send_media()` in `app.py` to your gateway if needed.
- Add rate limiting/retry/duplicate‑prevention as you scale.

## 9) Security
- Keep your API keys private.
- Restrict webhook exposure (e.g., allow‑list Telegram IPs or add a secret path).
