import os
import logging
from pathlib import Path

from dotenv import load_dotenv, set_key
from google import genai
from google.genai import types
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

ENV_PATH = Path(__file__).parent / ".env"

SYSTEM_PROMPT = (
    "You are a friendly, helpful AI assistant inside a Telegram chat. "
    "Reply in the same language the user writes in (Bangla if they write Bangla). "
    "Keep answers clear and reasonably short."
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


def ask_and_save(env_name: str, prompt: str) -> str:
    """ইউজারের কাছ থেকে মান চেয়ে .env ফাইলে সেভ করে।"""
    value = input(prompt).strip()
    if not value:
        raise SystemExit("কিছু দেওয়া হয়নি। আবার চালান।")
    ENV_PATH.touch(exist_ok=True)
    set_key(str(ENV_PATH), env_name, value)
    os.environ[env_name] = value
    return value


def key_works(api_key: str, model: str) -> bool:
    try:
        genai.Client(api_key=api_key).models.generate_content(
            model=model, contents="hi"
        )
        return True
    except Exception as e:
        print(f"\nএই API key দিয়ে কাজ হয়নি: {e}\n")
        return False


def setup_env() -> tuple[str, str, str]:
    """প্রথমবার চালালে token ও Gemini API key চাইবে, পরে .env থেকে নেবে।"""
    load_dotenv(ENV_PATH)
    model = os.getenv("MODEL", "gemini-2.5-flash")

    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        print("=== প্রথমবার সেটআপ ===")
        token = ask_and_save(
            "TELEGRAM_BOT_TOKEN", "Telegram bot token দিন (BotFather থেকে পাওয়া): "
        )

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("\nGemini API key এখানে পাবেন: https://aistudio.google.com/apikey")
        for _ in range(3):
            api_key = ask_and_save("GEMINI_API_KEY", "Gemini API key দিন: ")
            if key_works(api_key, model):
                print("API key ঠিক আছে!\n")
                break
        else:
            ENV_PATH.write_text(
                f"TELEGRAM_BOT_TOKEN={token}\n", encoding="utf-8"
            )
            raise SystemExit("তিনবার ভুল হয়েছে। ঠিক key নিয়ে আবার চালান।")

    return token, api_key, model


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "হ্যালো! আমি একটা AI বট। যা খুশি জিজ্ঞেস করুন।\n"
        "নতুন করে কথোপকথন শুরু করতে /reset লিখুন।"
    )


async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.bot_data["sessions"].pop(update.effective_chat.id, None)
    await update.message.reply_text("কথোপকথন রিসেট হয়েছে।")


async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    sessions = context.bot_data["sessions"]

    session = sessions.get(chat_id)
    if session is None:
        session = context.bot_data["client"].aio.chats.create(
            model=context.bot_data["model"],
            config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
        )
        sessions[chat_id] = session

    await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)

    try:
        response = await session.send_message(update.message.text)
        reply = response.text or "দুঃখিত, উত্তর তৈরি করতে পারলাম না।"
    except Exception:
        logger.exception("Gemini API error")
        await update.message.reply_text(
            "দুঃখিত, একটা সমস্যা হয়েছে। একটু পরে আবার চেষ্টা করুন।"
        )
        return

    # Telegram-এ এক মেসেজে সর্বোচ্চ ৪০৯৬ অক্ষর
    for i in range(0, len(reply), 4000):
        await update.message.reply_text(reply[i : i + 4000])


def main():
    token, api_key, model = setup_env()

    app = ApplicationBuilder().token(token).build()
    app.bot_data["client"] = genai.Client(api_key=api_key)
    app.bot_data["model"] = model
    app.bot_data["sessions"] = {}

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))

    print("Bot চালু হয়েছে! Telegram-এ গিয়ে /start পাঠান। বন্ধ করতে Ctrl+C চাপুন।")
    app.run_polling()


if __name__ == "__main__":
    main()
