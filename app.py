import os, re, requests
from flask import Flask, request, jsonify

app = Flask(__name__)

TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID", "")
CHANNEL_ID = os.environ.get("CHANNEL_ID", "")
CHANNEL_IDS = [c.strip() for c in CHANNEL_ID.split(",") if c.strip()]
URL = f"https://api.telegram.org/bot{TOKEN}/"

# نخزن كل صفقة: ID -> { channel_id: message_id }
deals = {}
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

def get_deal_id(text):
    m = re.search(r"\[ID:([^\]]+)\]", text)
    return m.group(1) if m else None

def is_update(text):
    # رسالة تحديث مو دخول
    return any(x in text for x in ["TP1 تحقق", "TP2 تحقق", "TP3 تحقق", "TP4 تحقق", "ضرب الستوب", "STOP", "بوممم", "فول مارك"])

@app.route("/webhook", methods=["POST"])
def webhook():
    global last_deal_text, last_deal_ids
    raw = request.get_data(as_text=True) or ""

    # === 1. تجاهل تحديثات تليجرام نفسها - هذي اللي كانت تسبب رسايل JSON الطوال ===
    # اذا الرسالة جاية من تليجرام فيها update_id او channel_post، لا ترسلها للقناة
    if '"update_id"' in raw or '"channel_post"' in raw or '"edited_channel_post"' in raw:
        data = request.get_json(force=True, silent=True) or {}
        # بس نسمح بأوامر /هدف من الخاص
        msg = data.get("message", {})
        text = msg.get("text", "").strip()
        chat_id = str(msg.get("chat", {}).get("id", ""))
        if text in ["/هدف1", "/هدف2", "/هدف3", "/هدف4", "/ستوب"]:
            # نفس منطق الاوامر القديم، بس مختصر
            if last_deal_text and CHANNEL_IDS:
                deal_id = get_deal_id(last_deal_text) or ""
                symbol = ""
                parts = deal_id.split("-")
                if len(parts) >= 2:
                    symbol = parts[1]
                if "ستوب" in text:
                    m2 = re.search(r"SL.*?:\s*([0-9.]+)", last_deal_text)
                    tp_price = m2.group(1) if m2 else ""
                    report = f"[{deal_id}]\n🟥⬜⬜⬜ 0%\n________________\n🔥 ضرب الستوب 🛑\n💰 {tp_price} | {symbol}\n________________\n🔥 معوضين خير، القادم أقوى"
                else:
                    num = text.replace("/هدف", "")
                    m2 = re.search(rf"TP{num}.*?:\s*([0-9.]+)", last_deal_text)
                    tp_price = m2.group(1) if m2 else ""
                    bottoms = {"1": "🔥 بداية الغيث، اللي برا راح عليه\n👀 تابع القادم أقوى", "2": "🍾 من دخل معنا كسب\n🚀 باقي هدفين، لا تفوتك", "3": "🔥 قريبا نخلص، اللي ما دخل ندمان\n🚀 باقي هدف", "4": "🔥 قريبا نخلص، اللي ما دخل ندمان\n🚀 باقي هدف"}
                    bars = {"1": ("🟩⬜⬜⬜", "25%"), "2": ("🟩🟩⬜⬜", "50%"), "3": ("🟩🟩🟩⬜", "75%"), "4": ("🟩🟩🟩🟩", "100%")}
                    bar, pct = bars[num]
                    report = f"[{deal_id}]\n{bar} {pct}\n________________\n🔥 بوممم 🎯 TP{num} تحقق ✅ 🔥\n💰 {tp_price} | {symbol}\n________________\n{bottoms[num]}"
                send_to_all_channels(report, reply_to_map=last_deal_ids)
                requests.post(URL + "sendMessage", json={"chat_id": chat_id, "text": "تم ✅"})
        return jsonify({"ok": True})

    # === 2. رسايل TradingView - تجي نص خام، مو JSON ===
    text = raw.strip()
    if not text:
        return jsonify({"ok": True})

    deal_id = get_deal_id(text)

    if deal_id and is_update(text):
        # تحديث TP / SL -> رد على رسالة الدخول
        reply_map = deals.get(deal_id, last_deal_ids)
        send_to_all_channels(text, reply_to_map=reply_map)
    elif deal_id:
        # دخول جديد -> ارسلها وحفظ رقمها عشان نرد عليها بعدين
        last_deal_text = text
        last_deal_ids = send_to_all_channels(text)
        deals[deal_id] = last_deal_ids
    else:
        # رسالة بدون ID
        send_to_all_channels(text)

    return jsonify({"ok": True})

@app.route("/", methods=["GET"])
def home():
    return "Bot is running"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
