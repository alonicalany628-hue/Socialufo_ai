import os
import requests
import telebot

TOKEN = os.getenv("BOT_TOKEN")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")

bot = telebot.TeleBot(TOKEN, threaded=True)
BOT_USERNAME = "Socialufo_ai_bot"

# Cache model biar gak nanya terus ke Google
MODEL_CACHE = []

def ambil_model_hidup():
    global MODEL_CACHE
    if MODEL_CACHE:
        return MODEL_CACHE
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models?key={GEMINI_KEY}"
        r = requests.get(url, timeout=15).json()
        models = []
        for m in r.get("models", []):
            name = m["name"].replace("models/", "")
            # Cuma ambil yang bisa buat chat + yang flash / lite (yang gratis & cepet)
            if "generateContent" in m.get("supportedGenerationMethods", []):
                if "flash" in name.lower():
                    models.append(name)
        # Urutin: yang ada 3.5 dulu, baru 2.0, baru 1.5
        models.sort(reverse=True)
        print("MODEL HIDUP:", models)
        MODEL_CACHE = models if models else ["gemini-2.0-flash"]
        return MODEL_CACHE
    except Exception as e:
        print("GAGAL AMBIL MODEL:", e)
        return ["gemini-2.0-flash", "gemini-1.5-flash"]

def tanya_gemini(pesan):
    data = {"contents": [{"parts": [{"text": pesan}]}]}
    models = ambil_model_hidup()
    for model in models:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_KEY}"
            r = requests.post(url, json=data, timeout=30)
            res = r.json()
            if "error" in res:
                msg = res['error'].get('message', '')
                print(f"GAGAL {model}: {msg}")
                # Kalo model mati / penuh, coba model berikutnya
                # Kalo modelnya udah gak ada (404), hapus dari cache biar besok gak dipake lagi
                if "not found" in msg.lower() or "no longer" in msg.lower():
                    if model in MODEL_CACHE:
                        MODEL_CACHE.remove(model)
                continue
            return res["candidates"][0]["content"]["parts"][0]["text"]
        except:
            continue
    return "Maaf, Gemini lagi penuh semua nih, coba lagi 1 menit ya 🙏"

@bot.message_handler(commands=['start'])
def start(m):
    try:
        bot.reply_to(m, "Halo! Gue SocialUFO AI. Di grup, tag gue @Socialufo_ai_bot kalo mau nanya ya!")
    except:
        pass

@bot.message_handler(func=lambda m: True)
def jawab(m):
    try:
        if not GEMINI_KEY:
            return
        text = m.text or ""
        if m.chat.type in ["group", "supergroup"]:
            is_mentioned = f"@{BOT_USERNAME}" in text
            is_reply_to_bot = m.reply_to_message and m.reply_to_message.from_user.username == BOT_USERNAME
            if not is_mentioned and not is_reply_to_bot:
                return
            text = text.replace(f"@{BOT_USERNAME}", "").strip()
            if not text:
                bot.reply_to(m, "Ya, ada apa? Tanya aja!")
                return
        balasan = tanya_gemini(text)
        bot.reply_to(m, balasan)
    except Exception as e:
        print("ERROR JAWAB:", e)

print("Bot jalan...")
bot.infinity_polling()
