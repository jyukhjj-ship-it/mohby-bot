import os, re, json, requests
from flask import Flask, request, jsonify

app = Flask(__name__)
TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID", "")
CHANNEL_ID = os.environ.get("CHANNEL_ID", "")
CHANNEL_IDS = [c.strip() for c in CHANNEL_ID.split(",") if c.strip()]
URL = f"https://api.telegram.org/bot{TOKEN}/"

GROUP_IDS = []
CHAT_TITLES = {}
PRIVATE_ID = "7292655683"

deals = {}
deal_texts = {}
last_deal_text = ""
last_deal_ids = {}

def send_to_all_channels(text, reply_to_map=None):
    if not CHANNEL_IDS:
        print("ERROR: CHANNEL_IDS EMPTY")
        return {}
    ids = {}
    for ch in CHANNEL_IDS:
        payload = {"chat_id": ch, "text": text}
        if reply_to_map and ch in reply_to_map:
            payload["reply_to_message_id"] = reply_to_map[ch]
        try:
            r = requests.post(URL + "sendMessage", json=payload, timeout=10).json()
            if r.get("ok"):
                ids[ch] = r["result"]["message_id"]
        except: pass
    # يرسل لك بالخاص على رقمك الثابت
    target = PRIVATE_ID or CHAT_ID
    if target and str(target) not in CHANNEL_IDS:
        try:
            requests.post(URL + "sendMessage", json={"chat_id": str(target), "text": text}, timeout=10)
            print(f"SENT TO PRIVATE: {target}")
        except Exception as e:
            print(f"PRIVATE FAILED: {e}")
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
    t = text.lower().strip()
    if t in ["tp 1", "tp 2", "tp 3", "tp 4", "tp1", "tp2", "tp3", "tp4", "sl", "tp", "exit"]:
        return True
    if re.search(r"^(tp\s*\d|sl)$", t):
        return True
    if "ضرب الستوب" in text or "ضرب ستوب" in text:
        return True
    if re.search(r"tp\s*\d", t) and ("تحقق" in text or "بوم" in text or "boom" in t or "✅" in text):
        return True
    if re.search(r"tp\s*\d", t):
        return True
    return False

def get_symbol(deal_id):
    if "-" in deal_id:
        return deal_id.split("-", 1)[1]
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
        if title:
            CHAT_TITLES[chat_id] = title
        if status in ("administrator", "member") and CHAT_ID:
            msg = f"chat Id = {chat_id}\ntitle = {title}\nchat type = {chat_type}"
            if chat_type == "channel" and chat_id not in CHANNEL_IDS:
                send_msg(CHAT_ID, msg, build_add_btn("add_channel", chat_id, "إضغط هنا لإرسال التنبيهات للقناة 📢"))
            elif chat_type in ("group", "supergroup") and chat_id not in CHANNEL_IDS:
                send_msg(CHAT_ID, msg, build_add_btn("add_group", chat_id, "إضغط هنا لإرسال التنبيهات للمجموعة 📢"))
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
            if target_id not in GROUP_IDS: GROUP_IDS.append(target_id)
            send_msg(CHAT_ID, "✅ تم إضافة المجموعة بنجاح")
        elif cmd == "show_del_groups":
            if not GROUP_IDS:
                send_msg(CHAT_ID, "لا يوجد قروبات مربوطة")
            else:
                buttons = []
                for gid in GROUP_IDS:
                    name = CHAT_TITLES.get(gid, gid)
                    buttons.append([{"text": f"❌ {name} ({gid})", "callback_data": json.dumps({"command": "del_group", "id": gid})}])
                send_msg(CHAT_ID, "اختر المجموعة اللي تبي تحذفها:", {"inline_keyboard": buttons})
        elif cmd == "show_del_channels":
            channels_only = [c for c in CHANNEL_IDS if c not in GROUP_IDS]
            if not channels_only:
                send_msg(CHAT_ID, "لا يوجد قنوات مربوطة")
            else:
                buttons = []
                for cid in channels_only:
                    name = CHAT_TITLES.get(cid, cid)
                    buttons.append([{"text": f"❌ {name} ({cid})", "callback_data": json.dumps({"command": "del_channel", "id": cid})}])
                send_msg(CHAT_ID, "اختر القناة اللي تبي تحذفها:", {"inline_keyboard": buttons})
        elif cmd == "del_channel":
            if target_id in CHANNEL_IDS: CHANNEL_IDS.remove(target_id)
            send_msg(CHAT_ID, f"تم حذف القناة 👍\n{target_id}")
        elif cmd == "del_group":
            if target_id in CHANNEL_IDS: CHANNEL_IDS.remove(target_id)
            if target_id in GROUP_IDS: GROUP_IDS.remove(target_id)
            send_msg(CHAT_ID, f"تم حذف المجموعة 👍\n{target_id}")
        return True
    msg = data.get("message", {}); text = (msg.get("text") or "").strip(); chat_id = str(msg.get("chat", {}).get("id", ""))
    if text == "/start": send_msg(chat_id, "جاهز 🙂"); return True
    if text == "/id": send_msg(chat_id, f"chat Id = {chat_id}"); return True
    if text == "/settings":
        if str(chat_id) != str(CHAT_ID):
            return True
        kb = {"inline_keyboard": [
            [{"text": "❌ حذف معرف المجموعة", "callback_data": json.dumps({"command": "show_del_groups"})},
             {"text": "❌ حذف معرف القناة", "callback_data": json.dumps({"command": "show_del_channels"})}]
        ]}
        send_msg(chat_id, "إعدادات البوت ⚙️\nاختر اللي تبي تحذفه:", kb)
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
        reply_map = deals.get(deal_id)
        send_to_all_channels(text, reply_to_map=reply_map)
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
