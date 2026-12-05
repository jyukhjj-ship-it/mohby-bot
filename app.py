import os
import requests
from flask import Flask, request

app = Flask(__name__)

TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
CHANNEL_ID = os.environ.get("CHANNEL_ID")
URL = f"https://api.telegram.org/bot{TOKEN}/"
WEBHOOK_URL = "https://mohby-bot.onrender.com/webhook"

last_deal_id = None
last_deal_text = ""

@app.route("/")
def home():
    return "Bot is running!"

# 1. هذا الرابط حق تريدنج فيو
@app.route("/tradingview", methods=["POST"])
def tradingview():
    global last_deal_id, last_deal_text
    raw = request.get_data(as_text=True) or ""
    data = request.get_json(force=True, silent=True) or {}
    
    # اذا وصل JSON كامل
    if isinstance(data, dict) and data.get("symbol"):
        symbol = data.get("symbol", "")
        action = data.get("action", "")
        entry = data.get("entry", "")
        tp1 = data.get("tp1", "")
        tp2 = data.get("tp2", "")
        tp3 = data.get("tp3", "")
        tp4 = data.get("tp4", "")
        sl = data.get("sl", "")
        deal_text = (
            f"📊 صفقة جديدة - {symbol}\n\n"
            f"{'🟢 شراء' if action.upper() == 'BUY' else '🔴 بيع'} {symbol}\n\n"
            f"💰 الدخول: {entry}\n\n"
            f"🎯 الأهداف:\n"
            f"هدف 1: {tp1}\n"
            f"هدف 2: {tp2}\n"
            f"هدف 3: {tp3}\n"
            f"هدف 4: {tp4}\n\n"
            f"🛑 الستوب: {sl}"
        )
    else:
        # اذا وصل نص عادي من {{alert_message}} ارسله مثل ما هو
        deal_text = raw.strip() if raw.strip() else "وصل تنبيه من تريدنج فيو بدون نص"

    last_deal_text = deal_text

    sent = requests.post(URL + "sendMessage", json={
        "chat_id": CHANNEL_ID,
        "text": deal_text
    }).json()

    if "result" in sent:
        last_deal_id = sent["result"]["message_id"]

    requests.post(URL + "sendMessage", json={
        "chat_id": CHAT_ID,
        "text": f"📢 صفقة جديدة من تريدنج فيو نزلت في القناة:\n\n{deal_text}\n\nاذا جابت هدف ارسل: /هدف1 او /هدف2 او /هدف3 او /هدف4 او /ستوب"
    })
    return "ok"

# 2. هذا حق ردودك انت بالخاص
@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json(force=True, silent=True) or {}
    if "message" in data:
        msg = data["message"]
        chat_id = msg["chat"]["id"]
        text = msg.get("text", "").strip().lower()

        if text == "/start":
            welcome_text = """━━━━━━━━━━━━━━━
😍🔥 هلا فيك نورت بوت محبي 🔥😍
━━━━━━━━━━━━━━━

🤖 أنا بوت صفقات محبي
أرسل لك صفقات التداول أول بأول من تريدنج فيو

🎯 4 أهداف واضحة
🛡️ ستوب لوس يحمي راس مالك
⚡ صفقات دقيقة وسريعة
💪 بدون لف ودوران

━━━━━━━━━━━━━━━
📢 تابع كل جديد في قناتنا 👇
https://t.me/+Nvwy_6yPjEVjZDY8

💬 للتواصل والاستفسار والاشتراك:
@Lovers6777
━━━━━━━━━━━━━━━

❤️ حياك الله يا بطل، وبالتوفيق لنا جميعاً 🚀"""
            requests.post(URL + "sendMessage", json={"chat_id": chat_id, "text": welcome_text})

        elif text in ["/هدف1", "/هدف2", "/هدف3", "/هدف4", "/ستوب"]:
            if last_deal_id and CHANNEL_ID:
                if "ستوب" in text:
                    report = f"❌ تقرير الصفقة\n\n{last_deal_text}\n\nالنتيجة: ضرب الستوب 🛑"
                else:
                    report = f"✅ تقرير الصفقة\n\n{last_deal_text}\n\nالنتيجة: الصفقة جابت {text} 🎯🔥"
                requests.post(URL + "sendMessage", json={"chat_id": CHANNEL_ID, "text": report, "reply_to_message_id": last_deal_id})
                requests.post(URL + "sendMessage", json={"chat_id": chat_id, "text": "تم ✅ نزل التقرير في القناة"})
    return "ok"

with app.app_context():
    try:
        requests.post(URL + "setWebhook", json={"url": WEBHOOK_URL})
    except:
        pass
