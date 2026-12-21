import os, requests
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
TOKEN = os.getenv("BOT_TOKEN")
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Halo! Gue UFO AI")
async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if not text: return
    try:
        url = f"https://text.pollinations.ai/{requests.utils.quote(text)}?model=openai-fast"
        r = requests.get(url, timeout=30)
        reply = r.text.strip()[:4000] if r.text else "Coba lagi deh."
    except:
        reply = "Error bentar, coba lagi ya."
    await update.message.reply_text(reply)
app = Application.builder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))
app.run_polling()
