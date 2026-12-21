import os
import requests
import telebot

TOKEN = os.getenv("BOT_TOKEN")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")

bot = telebot.TeleBot(TOKEN)
MODEL = "gemini-3.5-flash-lite"

# Username bot lu, tanpa @
BOT_USERNAME = "Socialufo_ai_bot"

def tanya_gemini(pesan):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={GEMINI_KEY}"
    data = {"contents": [{"parts": [{"text": pesan}]}]}
    try:
        r = requests.post(url, json=data, timeout=30)
        res = r.json()
        print("GEMINI RESPONSE:", res)
        if "error" in res:
            return f"Error Gemini: {res['error'].get('message', res['error'])}"
        return res["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        print("ERROR:", e)
        return f"Maaf, AI lagi error sebentar, coba lagi ya. ({e})"

@bot.message_handler(commands=['start'])
def start(m):
    bot.reply_to(m, "Halo! Gue SocialUFO AI, udah pake Gemini. Di grup, tag gue @Socialufo_ai_bot kalo mau nanya ya!")

@bot.message_handler(func=lambda m: True)
def jawab(m):
    if not GEMINI_KEY:
        bot.reply_to(m, "GEMINI_API_KEY belum di setting!")
        return

    text = m.text or ""
    chat_type = m.chat.type  # private, group, supergroup

    # --- LOGIKA GRUP: DIEM KALO GAK DI-TAG ---
    if chat_type in ["group", "supergroup"]:
        # 1. Kalo di-tag @Socialufo_ai_bot
        is_mentioned = f"@{BOT_USERNAME}" in text
        # 2. Kalo nge-reply pesan bot
        is_reply_to_bot = m.reply_to_message and m.reply_to_message.from_user.username == BOT_USERNAME

        if not is_mentioned and not is_reply_to_bot:
            return  # DIEM, gak usah bales

        # Bersihin tag-nya biar Gemini gak bingung
        text = text.replace(f"@{BOT_USERNAME}", "").strip()
        if not text:
            bot.reply_to(m, "Ya, ada apa? Tanya aja!")
            return

    balasan = tanya_gemini(text)
    bot.reply_to(m, balasan)

print("Bot jalan...")
bot.infinity_polling()
