import os
import requests
import telebot

TOKEN = os.getenv("BOT_TOKEN")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")

bot = telebot.TeleBot(TOKEN)

# Model terbaru Desember 2026, yang disuruh Google langsung
MODEL = "gemini-3.5-flash-lite"

def tanya_gemini(pesan):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={GEMINI_KEY}"
    data = {
        "contents": [
            {"parts": [{"text": pesan}]}
        ]
    }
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
    bot.reply_to(m, "Halo! Gue SocialUFO AI, udah pake Gemini. Tanya apa aja, gas!")

@bot.message_handler(func=lambda m: True)
def jawab(m):
    if not GEMINI_KEY:
        bot.reply_to(m, "GEMINI_API_KEY belum di setting di Railway!")
        return
    balasan = tanya_gemini(m.text)
    bot.reply_to(m, balasan)

print("Bot jalan...")
bot.infinity_polling()
