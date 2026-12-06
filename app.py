import os, re, json, requests
from flask import Flask, request, jsonify

app = Flask(__name__)
TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID", "")
CHANNEL_ID = os.environ.get("CHANNEL_ID", "")
CHANNEL_IDS = [c.strip() for c in CHANNEL_ID.split(",") if c.strip()]
URL = f"https://api.telegram.org/bot{TOKEN}/"

deals = {}
deal_texts = {}
last_deal_text = ""
last_deal_ids = {}

def send_to_all_channels(text, reply_to_map=None):
    # اذا مافيه قنوات، اطبع في اللوج عشان تعرف
    if not CHANNEL_IDS:
        print("ERROR: CHANNEL_IDS EMPTY - Bot has no group to send to!")
        return {}
    ids = {}
    for ch in CHANNEL_IDS:
        payload = {"chat_id": ch, "text": text}
        if reply_to_map and ch in reply_to_map:
            payload["reply_to_message_id"] = reply_to_map[ch]
        try:
            r = requests.post(URL + "sendMessage", json=payload, timeout=10).json()
            print(f"Send to {ch}: {r}")
            if r.get("ok"):
                ids[ch] = r["result"]["message_id"]
        except Exception as e:
            print(f"Send failed {ch}: {e}")
    return ids

def send_msg(chat_id, text, reply_markup=None):
    payload = {"chat_id": str(chat_id), "text": text}
    if reply_markup: payload["reply_markup"] = reply_markup
    try: requests.post(URL + "sendMessage", json=payload, timeout=10)
    except: pass

def get_deal_id(text):
    m = re.search(r"\[ID:([^\]]+)\]", text)
    return m.group(1).strip() if m else None

def is_update(text):
    if "دخول" in text or "صفقة جديدة" in text:
        return False
    t = text.lower()
    if "ضرب الستوب" in text or "ضرب ستوب" in text:
        return True
    if re.search(r"tp\s*\d", t) and ("تحقق" in text or "بوم" in text or "boom" in t or "✅" in text):
        return True
    return False

def get_symbol(deal_id):
    # الاصلاح هنا: BTCUSDT-777777 -> يرجع BTCUSDT مو 777777
    if "-" in deal_id:
        return deal_id.split("-", 1)[0]
    return deal_id

def build_report(deal_id, entry_text, update_text):
    symbol = get_symbol(deal_id)
    if "ضرب الستوب" in update_text or "ضرب ستوب" in update_text:
        m2 = re.search(r"SL.*?:\s*([0-9.]+)", entry_text)
        tp_price = m2.group(1) if m2 else ""
        return f"[{deal_id}]\n🟥⬜⬜⬜ 0%\n________________\n🔥 ضرب الستوب 🛑\n💰 {tp_price} | {symbol}\n________________\n🔥 معوضين خير، القادم أقوى"
    m_tp = re.search(r"TP\s*(\d)", update_text, re.IGNORECASE)
    num = m_tp.group(1) if m_tp else "1"
    m2 = re.search(rf"TP{num}.*?:\s*([0-9.]+)", entry_text)
    tp_price = m2.group(1) if m2 else ""
    bottoms = {"1": "🔥 بداية الغيث، اللي برا راح عليه\n👀 تابع القادم أقوى", "2": "🍾 من دخل معنا كسب\n🚀 باقي هدفين، لا تفوتك", "3": "🔥 قريبا نخلص، اللي ما دخل ندمان\n🚀 باقي هدف", "4": "🔥 قريبا نخلص، اللي ما دخل ندمان\n🚀 باقي هدف"}
    bars = {"1": ("🟩⬜⬜⬜", "25%"), "2": ("🟩🟩⬜⬜", "50%"), "3": ("🟩🟩🟩⬜", "75%"), "4": ("🟩🟩🟩🟩", "100%")}
    bar, pct = bars.get(num, ("🟩⬜⬜⬜", "25%"))
    return f"[{deal_id}]\n{bar} {pct}\n________________\n🔥 بوممم 🎯 TP{num} تحقق ✅ 🔥\n💰 {tp_price} | {symbol}\n________________\n{bottoms.get(num, '')}"

def build_add_btn(command, chat_id, btn_text):
    return {"inline_keyboard": [[{"text": btn_text, "callback_data": json.dumps({"command": command, "id": str(chat_id)})}]]}

def handle_telegram_update(data):
    mcm = data.get("my_chat_member")
    if mcm:
        chat = mcm.get("chat", {}); new_member = mcm.get("new_chat_member", {}); status = new_member.get("status", ""); chat_type = chat.get("type", ""); chat_id = str(chat.get("id", "")); title = chat.get("title", "")
        # الاصلاح الرئيسي: اضافة تلقائية بدون زر
        if status in ("administrator", "member"):
            if chat_id not in CHANNEL_IDS:
                CHANNEL_IDS.append(chat_id)
                print(f"AUTO-ADDED {chat_type} {chat_id} {title}")
            if CHAT_ID:
                msg = f"✅ تم ربط القروب تلقائياً\nchat Id = {chat_id}\ntitle = {title}\nchat type = {chat_type}"
                send_msg(CHAT_ID, msg)
            # ارسل رسالة تأكيد داخل القروب نفسه
            send_msg(chat_id, "✅ تم ربط القروب، البوت جاهز يرسل التنبيهات هنا 📢")
        return True
    cb = data.get("callback_query")
    if cb:
        try: d = json.loads(cb.get("data", "{}"))
        except: d = {}
        cmd = d.get("command"); target_id = str(d.get("id", "")); from_id = str(cb.get("from", {}).get("id", ""))
        if CHAT_ID and from_id != str(CHAT_ID): return True
        if cmd == "add_channel":
            if target_id not in CHANNEL_IDS: CHANNEL_IDS.append(target_id)
            send_msg(CHAT_ID, "✅ تم إضافة القناة بنجاح")
        elif cmd == "add_group":
            if target_id not in CHANNEL_IDS: CHANNEL_IDS.append(target_id)
            send_msg(CHAT_ID, "✅ تم إضافة المجموعة بنجاح")
        elif cmd in ("del_channel", "del_group"):
            if target_id in CHANNEL_IDS: CHANNEL_IDS.remove(target_id); send_msg(CHAT_ID, "تم الحذف 👍")
        return True
    msg = data.get("message", {}); text = (msg.get("text") or "").strip(); chat_id = str(msg.get("chat", {}).get("id", ""))
    if text == "/start": send_msg(chat_id, "جاهز 🙂"); return True
    if text == "/id": send_msg(chat_id, f"chat Id = {chat_id}"); return True
    if text == "/settings":
        send_msg(chat_id, "القنوات: " + ",".join(CHANNEL_IDS) if CHANNEL_IDS else "لا يوجد - اضف البوت للقروب عشان يربط تلقائي")
        return True
    return True

@app.route("/webhook", methods=["POST"])
def webhook():
    global last_deal_text, last_deal_ids
    raw = request.get_data(as_text=True) or ""
    if '"update_id"' in raw or '"my_chat_member"' in raw or '"callback_query"' in raw or '"channel_post"' in raw:
        data = request.get_json(force=True, silent=True) or {}
        if "channel_post" in data or "edited_channel_post" in data: return jsonify({"ok": True})
        handle_telegram_update(data); return jsonify({"ok": True})
    text = raw.strip()
    if not text: return jsonify({"ok": True})
    deal_id = get_deal_id(text)
    if deal_id and is_update(text):
        entry_text = deal_texts.get(deal_id, last_deal_text)
        reply_map = deals.get(deal_id, last_deal_ids)
        report = build_report(deal_id, entry_text, text)
        send_to_all_channels(report, reply_to_map=reply_map)
    elif deal_id:
        last_deal_text = text
        last_deal_ids = send_to_all_channels(text)
        deals[deal_id] = last_deal_ids
        deal_texts[deal_id] = text
    else:
        send_to_all_channels(text)
    return jsonify({"ok": True})

@app.route("/", methods=["GET"])
def home(): return "Bot is running"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
