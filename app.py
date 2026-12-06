import os
import requests
from flask import Flask, request

app = Flask(__name__)

TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
CHANNEL_ID = os.environ.get("CHANNEL_ID", "")
# يقسم الثلاث قنوات، ويمسح المسافات تلقائيا
CHANNEL_IDS = [x.strip() for x in CHANNEL_ID.split(",") if x.strip()]
URL = f"https://api.telegram.org/bot{TOKEN}/"
WEBHOOK_URL = "https://mohby-bot.onrender.com/webhook"

last_deal_id = None
last_deal_text = ""
# نحفظ رسالة كل قناة عشان الرد يروح صح
last_deal_ids = {}

def send_to_all_channels(text, reply_to_map=None):
    results = {}
    for cid in CHANNEL_IDS:
        payload = {"chat_id": cid, "text": text}
        if reply_to_map and cid in reply_to_map:
            payload["reply_to_message_id"] = reply_to_map[cid]
        try:
            r = requests.post(URL + "sendMessage", json=payload).json()
            if "result" in r:
                results[cid] = r["result"]["message_id"]
        except:
            pass
    return results

@app.route("/")
def home():
    return "Bot is running!"

# 1. هذا الرابط حق تريدنج فيو
@app.route("/tradingview", methods=["POST"])
def tradingview():
    global last_deal_id, last_deal_text, last_deal_ids
    raw = request.get_data(as_text=True) or ""
    
    # نرسل نص تريدنج فيو مثل ما هو بالضبط، بدون اي تعديل او اضافة
    deal_text = raw.strip() if raw.strip() else "وصل تنبيه من تريدنج فيو بدون نص"

    last_deal_text = deal_text

    # يرسل للثلاث قنوات كلهم - نظيف بدون زوايد
    last_deal_ids = send_to_all_channels(deal_text)
    if last_deal_ids:
        last_deal_id = list(last_deal_ids.values())[0]

    # رسالة الخاص عندك - نظيفة نفس القناة بالضبط
    if CHAT_ID:
        requests.post(URL + "sendMessage", json={
            "chat_id": CHAT_ID,
            "text": deal_text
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
            if last_deal_id and CHANNEL_IDS:
                if "ستوب" in text:
                    report = f"❌ تقرير الصفقة\n\n{last_deal_text}\n\nالنتيجة: ضرب الستوب 🛑"
                else:
                    report = f"✅ تقرير الصفقة\n\n{last_deal_text}\n\nالنتيجة: الصفقة جابت {text} 🎯🔥"
                send_to_all_channels(report, reply_to_map=last_deal_ids)
                requests.post(URL + "sendMessage", json={"chat_id": chat_id, "text": "تم ✅ نزل التقرير في القنوات"})
    return "ok"

with app.app_context():
    try:
        requests.post(URL + "setWebhook", json={"url": WEBHOOK_URL})
    except:
        pass
