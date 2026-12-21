import os
import requests
import telebot

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("BOT_TOKEN")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
bot = telebot.TeleBot(TOKEN)

def ask_ai(text):
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_KEY}"
        data = {"contents": [{"parts": [{"text": f"Kamu adalah Social UFO AI, asisten ramah berbahasa Indonesia. Jawab singkat dan santai. Pertanyaan: {text}"}]}]}
        r = requests.post(url, json=data, timeout=30)
        j = r.json()
        return j["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        return f"Maaf, AI lagi error sebentar, coba lagi ya. ({e})"

@bot.message_handler(commands=['start'])
def start(m):
    bot.reply_to(m, "Halo! Gue Social UFO AI 👽\nChat aja bebas, gue bales pake AI.")

@bot.message_handler(func=lambda m: True)
def chat(m):
    bot.send_chat_action(m.chat.id, 'typing')
    bot.reply_to(m, ask_ai(m.text))

print("Bot jalan...")
bot.infinity_polling()
