import os
import re
import time
import random
import threading
import requests
import telebot
from collections import defaultdict

TOKEN = os.getenv("BOT_TOKEN")

# === API KEY: bisa banyak, pisahin pakai koma di GEMINI_API_KEYS ===
_keys = os.getenv("GEMINI_API_KEYS", "")
GEMINI_KEYS = [k.strip() for k in _keys.split(",") if k.strip()]
if not GEMINI_KEYS and os.getenv("GEMINI_API_KEY"):
    GEMINI_KEYS = [os.getenv("GEMINI_API_KEY")]
print(f"Total API key: {len(GEMINI_KEYS)}")

bot = telebot.TeleBot(TOKEN, threaded=True)
BOT_USERNAME = "Socialufo_ai_bot"

# === CUMA GRUP INI YANG BOLEH PAKE ===
ALLOWED_GROUP_IDS = [-1004472412247]

MODEL_CACHE = []
COOLDOWN = {}
KEY_TERAKHIR = [0]
LOCK_KEY = threading.Lock()

# === MEMORI per orang per grup ===
RIWAYAT = defaultdict(list)
LOCK = threading.Lock()
MAKS_PESAN = 16

SYSTEM_PROMPT = (
    "Kamu SocialUFO AI, asisten di grup Telegram. "
    "Selalu nyambung sama konteks obrolan sebelumnya. "
    "Kalau pesan user pendek seperti 'ada garpu', 'iya', 'nggak ada', "
    "itu jawaban dari pertanyaanmu sebelumnya, bukan topik baru. "
    "Jawab santai pakai bahasa Indonesia gaul. "
    "ATURAN FORMAT WAJIB: dilarang pakai markdown sama sekali. "
    "Jangan pakai **, *, #, atau backtick. Tulis teks polos aja. "
    "Kalau mau bikin daftar, pakai nomor 1. 2. 3. atau tanda strip - di awal baris. "
    "Jawaban jangan kepanjangan, maksimal 150 kata kecuali diminta detail."
)

PRIORITAS = [
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-flash",
]

def bersihkan(teks):
    if not teks:
        return teks
    teks = re.sub(r"\*\*(.+?)\*\*", r"\1", teks, flags=re.DOTALL)
    teks = re.sub(r"(?<!\w)\*([^*\n]+)\*(?!\w)", r"\1", teks)
    teks = teks.replace("**", "").replace("*", "")
    teks = re.sub(r"^#{1,6}\s*", "", teks, flags=re.MULTILINE)
    teks = teks.replace("`", "")
    teks = re.sub(r"^\s{2,}(\S)", r"- \1", teks, flags=re.MULTILINE)
    teks = re.sub(r"\n{3,}", "\n\n", teks)
    return teks.strip()

def ambil_model_hidup():
    global MODEL_CACHE
    if MODEL_CACHE:
        return MODEL_CACHE
    for key in GEMINI_KEYS:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models?key={key}"
            r = requests.get(url, timeout=15).json()
            ketemu = []
            for m in r.get("models", []):
                name = m["name"].replace("models/", "")
                if "generateContent" not in m.get("supportedGenerationMethods", []):
                    continue
                n = name.lower()
                if any(x in n for x in ["image", "tts", "audio", "embedding", "live", "exp", "preview", "thinking"]):
                    continue
                if "flash" in n:
                    ketemu.append(name)
            urut = [p for p in PRIORITAS if p in ketemu]
            urut += [k for k in ketemu if k not in urut]
            if urut:
                print("MODEL HIDUP:", urut)
                MODEL_CACHE = urut
                return MODEL_CACHE
        except Exception as e:
            print("GAGAL AMBIL MODEL:", e)
            continue
    return PRIORITAS

def tanya_gemini(riwayat):
    data = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": riwayat,
    }
    models = ambil_model_hidup()

    with LOCK_KEY:
        mulai = KEY_TERAKHIR[0] % len(GEMINI_KEYS)
        KEY_TERAKHIR[0] += 1
    urutan_key = list(range(mulai, len(GEMINI_KEYS))) + list(range(mulai))

    for putaran in range(2):
        for idx in urutan_key:
            key = GEMINI_KEYS[idx]
            for model in models:
                if COOLDOWN.get((idx, model), 0) > time.time():
                    continue
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
                    r = requests.post(url, json=data, timeout=30)

                    if r.status_code == 429:
                        print(f"FULL key#{idx+1} {model}, cooldown 60 detik")
                        COOLDOWN[(idx, model)] = time.time() + 60
                        continue

                    res = r.json()
                    if "error" in res:
                        msg = res['error'].get('message', '')
                        print(f"GAGAL key#{idx+1} {model}: {msg}")
                        if "not found" in msg.lower() or "no longer" in msg.lower():
                            if model in MODEL_CACHE:
                                MODEL_CACHE.remove(model)
                        elif "api key not valid" in msg.lower():
                            print(f"KEY#{idx+1} TIDAK VALID, cek lagi!")
                            for mo in models:
                                COOLDOWN[(idx, mo)] = time.time() + 3600
                            break
                        elif "quota" in msg.lower() or "rate" in msg.lower():
                            COOLDOWN[(idx, model)] = time.time() + 60
                        continue

                    print(f"OK key#{idx+1} pakai {model}")
                    return res["candidates"][0]["content"]["parts"][0]["text"]
                except Exception as e:
                    print(f"ERROR key#{idx+1} {model}: {e}")
                    continue

        if putaran == 0:
            tunggu = random.uniform(3, 6)
            print(f"Semua full, tunggu {tunggu:.0f} detik lalu coba lagi...")
            time.sleep(tunggu)
            COOLDOWN.clear()

    return None

@bot.message_handler(commands=['start'])
def start(m):
    if m.chat.type in ["group", "supergroup"] and m.chat.id not in ALLOWED_GROUP_IDS:
        return
    try:
        bot.reply_to(m, "Halo! Gue SocialUFO AI. Di grup, tag gue @Socialufo_ai_bot kalo mau nanya ya!")
    except:
        pass

@bot.message_handler(commands=['reset'])
def reset(m):
    if m.chat.id not in ALLOWED_GROUP_IDS:
        return
    with LOCK:
        RIWAYAT.pop((m.chat.id, m.from_user.id), None)
    bot.reply_to(m, "Oke, ingatan gue soal obrolan kita gue hapus. Mulai baru ya!")

@bot.message_handler(func=lambda m: True)
def jawab(m):
    try:
        if m.chat.type in ["group", "supergroup"]:
            if m.chat.id not in ALLOWED_GROUP_IDS:
                print(f"DITOLAK grup lain: {m.chat.id}")
                return

        if m.chat.type == "private":
            bot.reply_to(m, "Maaf, bot ini cuma bisa dipake di grup SocialUFO aja ya 🙏")
            return

        if not GEMINI_KEYS:
            return

        text = m.text or ""
        is_mentioned = f"@{BOT_USERNAME}" in text
        is_reply_to_bot = (
            m.reply_to_message
            and m.reply_to_message.from_user
            and m.reply_to_message.from_user.username == BOT_USERNAME
        )
        if not is_mentioned and not is_reply_to_bot:
            return

        text = text.replace(f"@{BOT_USERNAME}", "").strip()
        if not text:
            bot.reply_to(m, "Ya, ada apa? Tanya aja!")
            return

        kunci = (m.chat.id, m.from_user.id)

        with LOCK:
            riwayat = RIWAYAT[kunci]
            if not riwayat and is_reply_to_bot and m.reply_to_message.text:
                riwayat.append({
                    "role": "model",
                    "parts": [{"text": m.reply_to_message.text[:1000]}],
                })
            riwayat.append({"role": "user", "parts": [{"text": text}]})
            while riwayat and riwayat[0]["role"] != "user":
                riwayat.pop(0)
            del riwayat[:-MAKS_PESAN]
            kirim = list(riwayat)

        balasan = tanya_gemini(kirim)

        if balasan is None:
            with LOCK:
                if RIWAYAT[kunci] and RIWAYAT[kunci][-1]["role"] == "user":
                    RIWAYAT[kunci].pop()
            bot.reply_to(m, "Maaf, Gemini lagi penuh semua nih, coba lagi 1 menit ya 🙏")
            return

        balasan = bersihkan(balasan)

        with LOCK:
            RIWAYAT[kunci].append({"role": "model", "parts": [{"text": balasan}]})
            del RIWAYAT[kunci][:-MAKS_PESAN]

        bot.reply_to(m, balasan)
    except Exception as e:
        print("ERROR JAWAB:", e)

print("Bot jalan...")
bot.infinity_polling()
