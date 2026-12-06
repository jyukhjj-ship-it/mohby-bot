import os, re, requests
from flask import Flask, request, jsonify

app = Flask(__name__)

TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID", "")
CHANNEL_ID = os.environ.get("CHANNEL_ID", "")
CHANNEL_IDS = [c.strip() for c in CHANNEL_ID.split(",") if c.strip()]
WEBHOOK_URL = "https://mohby-bot.onrender.com/webhook"
URL = f"https://api.telegram.org/bot{TOKEN}/"

last_deal_text = ""
last_deal_ids = {}

def send_to_all_channels(text, reply_to_map=None):
    ids = {}
    for ch in CHANNEL_IDS:
        payload = {"chat_id": ch, "text": text}
        if reply_to_map and ch in reply_to_map:
            payload["reply_to_message_id"] = reply_to_map[ch]
        try:
            r = requests.post(URL + "sendMessage", json=payload, timeout=10).json()
            if r.get("ok"):
                ids[ch] = r["result"]["message_id"]
        except:
            pass
    return ids

@app.route("/webhook", methods=["POST"])
def webhook():
    global last_deal_text, last_deal_ids
    data = request.get_json(force=True, silent=True)
    if not isinstance(data, dict):
        data = {}
    raw = request.get_data(as_text=True)
    if "text" not in data and raw:
        data = {"text": raw}

    if "text" in data and "message" not in data:
        text = data.get("text", "")
        if "[ID:" in text:
            last_deal_text = text
            last_deal_ids = send_to_all_channels(text)
        else:
            send_to_all_channels(text)
        return jsonify({"ok": True})

    msg = data.get("message", {})
    text = msg.get("text", "").strip()
    chat_id = str(msg.get("chat", {}).get("id", ""))

    if chat_id == CHAT_ID or CHAT_ID == "":
        if text in ["/هدف1", "/هدف2", "/هدف3", "/هدف4", "/ستوب"]:
            if last_deal_text and CHANNEL_IDS:
                deal_id = ""
                symbol = ""
                tp_price = ""
                m = re.search(r"\[(ID:[^\]]+)\]", last_deal_text)
                if m:
                    deal_id = m.group(1)
                    parts = deal_id.split("-")
                    if len(parts) >= 2:
                        symbol = parts[1]

                if "ستوب" in text:
                    m2 = re.search(r"SL.*?:\s*([0-9.]+)", last_deal_text)
                    if m2:
                        tp_price = m2.group(1)
                    report = (
                        f"[{deal_id}]\n"
                        f"🟥⬜⬜⬜ 0%\n"
                        f"________________\n"
                        f"🔥 ضرب الستوب 🛑\n"
                        f"💰 {tp_price} | {symbol}\n"
                        f"________________\n"
                        f"🔥 معوضين خير، القادم أقوى"
                    )
                else:
                    num = text.replace("/هدف", "")
                    m2 = re.search(rf"TP{num}.*?:\s*([0-9.]+)", last_deal_text)
                    if m2:
                        tp_price = m2.group(1)
                    bottoms = {
                        "1": "🔥 بداية الغيث، اللي برا راح عليه\n👀 تابع القادم أقوى",
                        "2": "🍾 من دخل معنا كسب\n🚀 باقي هدفين، لا تفوتك",
                        "3": "🔥 قريبا نخلص، اللي ما دخل ندمان\n🚀 باقي هدف",
                        "4": "🔥 قريبا نخلص، اللي ما دخل ندمان\n🚀 باقي هدف",
                    }
                    bars = {
                        "1": ("🟩⬜⬜⬜", "25%"),
                        "2": ("🟩🟩⬜⬜", "50%"),
                        "3": ("🟩🟩🟩⬜", "75%"),
                        "4": ("🟩🟩🟩🟩", "100%"),
                    }
                    bar, pct = bars[num]
                    report = (
                        f"[{deal_id}]\n"
                        f"{bar} {pct}\n"
                        f"________________\n"
                        f"🔥 بوممم 🎯 TP{num} تحقق ✅ 🔥\n"
                        f"💰 {tp_price} | {symbol}\n"
                        f"________________\n"
                        f"{bottoms[num]}"
                    )

                send_to_all_channels(report, reply_to_map=last_deal_ids)
                requests.post(URL + "sendMessage", json={"chat_id": chat_id, "text": "تم ✅"})

    return jsonify({"ok": True})

@app.route("/", methods=["GET"])
def home():
    return "Bot is running"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
