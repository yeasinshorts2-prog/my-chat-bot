# Telegram AI Chat Bot (Gemini)

Google Gemini দিয়ে চলা একটা Telegram chat bot। প্রতিটা চ্যাটের কথোপকথন মনে রাখে এবং যে ভাষায় লিখবেন (বাংলাসহ) সেই ভাষায় উত্তর দেয়।

## চালানোর নিয়ম

আগে Python (3.10 বা নতুন) ইনস্টল থাকতে হবে। ইনস্টলের সময় "Add Python to PATH" টিক দিন।

### Windows

`run.bat` ফাইলে ডাবল ক্লিক করুন। এটা নিজেই সব প্যাকেজ ইনস্টল করে বট চালু করবে।

### Linux / Mac

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python bot.py
```

### প্রথমবার চালালে

বট দুটো জিনিস চাইবে:

1. **Telegram bot token**: Telegram-এ @BotFather খুলে `/newbot` লিখলে পাবেন।
2. **Gemini API key**: https://aistudio.google.com/apikey থেকে ফ্রিতে নিতে পারবেন।

দুটো দিলে সেগুলো `.env` ফাইলে সেভ হয়ে যাবে। পরের বার আর চাইবে না। Key ঠিক না হলে বট নিজেই জানিয়ে আবার চাইবে।

"Bot চালু হয়েছে!" লেখা দেখলে Telegram-এ গিয়ে আপনার bot-কে `/start` পাঠান, তারপর চ্যাট শুরু করুন।

## কমান্ড

- `/start`: শুরু
- `/reset`: কথোপকথন মুছে নতুন করে শুরু

## GitHub-এ আপলোড

1. zip ফাইল Extract করুন।
2. GitHub-এ নতুন repository বানান।
3. **Add file → Upload files** চেপে ফোল্ডারের ভেতরের সব ফাইল (`.gitignore` সহ) টেনে ছেড়ে দিন, তারপর Commit করুন।

`.env` ফাইল `.gitignore`-এ আছে, তাই আপনার token ও API key GitHub-এ যাবে না।

## মডেল বদলানো

ডিফল্ট মডেল `gemini-2.5-flash`। অন্য মডেল চাইলে `.env` ফাইলে এই লাইন যোগ করুন:

```
MODEL=মডেলের_নাম
```

## সতর্কতা

- Token বা API key কাউকে দেবেন না, কোডেও সরাসরি লিখবেন না।
- Token ফাঁস হলে BotFather-এ `/revoke` দিয়ে নতুন token নিন।
