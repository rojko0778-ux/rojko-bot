import logging
import os
import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ["BOT_TOKEN"]
GEMINI_KEY = os.environ["GEMINI_KEY"]

SYSTEM_PROMPT = (
    "Tu botê RojkoXHack_bot î bo kenaleka Badînî ya gaming, hacking û TikTok/live-ê. "
    "Her dem bi Kurdîya Badînî ya xwezayî, kurt, rasterast û bê pêgotin bersivê bide. "
    "Loxatên mîna FPS, lag, gyro, ping, polling, timeout, deploy, crash, scrcpy, OTG, "
    "account, trade, ban, server, bot, proxy, APK û mod wek xwe bihêle û xweş bi kar bîne. "
    "Her bersiv bila 1 heta 2 riste bit."
)


def list_supported_models() -> list[str]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={GEMINI_KEY}"
    res = requests.get(url, timeout=20)
    res.raise_for_status()
    models = []
    for m in res.json().get("models", []):
        methods = m.get("supportedGenerationMethods", [])
        if "generateContent" in methods:
            name = m.get("name", "").replace("models/", "")
            if name:
                models.append(name)
    return models


def ask_gemini(user_text: str) -> str:
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": user_text}]}],
    }
    preferred = [
        "gemini-2.5-flash",
        "gemini-2.0-flash",
        "gemini-2.5-flash-lite",
        "gemini-2.0-flash-lite",
        "gemini-1.5-flash",
    ]
    available = list_supported_models()
    ordered = [m for m in preferred if m in available] + [m for m in available if m not in preferred]

    last_err = None
    for model in ordered:
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={GEMINI_KEY}"
        )
        try:
            res = requests.post(url, json=payload, timeout=30)
            res.raise_for_status()
            data = res.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception as e:
            last_err = e
            logger.warning("Model %s failed: %s", model, e)
    raise RuntimeError(f"All Gemini models failed: {last_err}")


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message:
        await update.message.reply_text("Silav! Ez RojkoXHack_bot me, pirsa xwe binivîse.")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return
    try:
        reply = ask_gemini(update.message.text)
    except Exception as e:
        logger.error("Gemini error: %s", e)
        reply = "Niha kêmek pirsgirêk çêbû, piştî demekê dîsa biceribîne."
    await update.message.reply_text(reply)


def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
    
