import os
from flask import Flask, request
import requests

BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_IDS = os.environ.get("CHAT_ID", "").split(",")
API = f"https://api.telegram.org/bot{BOT_TOKEN}"
app = Flask(__name__)

last_msgs = {}

def send_to_all(text, is_new=False):
    new_ids = {}
    for chat_id in CHAT_IDS:
        chat_id = chat_id.strip()
        if not chat_id:
            continue
        data = {"chat_id": chat_id, "text": text}
        if not is_new and chat_id in last_msgs:
            data["reply_to_message_id"] = last_msgs[chat_id]
        r = requests.post(API + "/sendMessage", json=data).json()
        if r.get("ok"):
            new_ids[chat_id] = r["result"]["message_id"]
    return new_ids

@app.route("/webhook", methods=["POST"])
def webhook():
    global last_msgs
    msg = request.data.decode("utf-8", errors="ignore")
    if "[NEW]" in msg:
        last_msgs = send_to_all(msg, is_new=True)
    elif "[TP1]" in msg or "[TP2]" in msg or "[TP3]" in msg or "[TP4]" in msg or "[STOP]" in msg:
        send_to_all(msg, is_new=False)
    elif "[REPORT]" in msg or "[NEWS]" in msg or "[DAILY]" in msg:
        send_to_all(msg, is_new=True)
    else:
        send_to_all(msg, is_new=True)
    return "ok", 200

@app.route("/", methods=["GET"])
def home():
    return "Bot is running - 3 groups", 200
