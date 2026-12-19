# Telegram AI Bot (Android APK)

Gemini দিয়ে চলা Telegram bot, যেটা সরাসরি আপনার Android ফোনে অ্যাপ হিসেবে চলে। GitHub Actions নিজে থেকে APK বানিয়ে দেয়।

## APK বানানোর নিয়ম

1. GitHub-এ একটা **নতুন repository** বানান (PC-র বটের repository-তে মেশাবেন না)।
2. এই ফোল্ডারের সব ফাইল আপলোড করুন, **`.github` ফোল্ডারসহ**।
   - ফোল্ডার টেনে ছেড়ে দিলে সাধারণত কাজ করে।
   - না হলে: Add file → Create new file, নামের ঘরে `.github/workflows/build.yml` লিখে `build.yml`-এর লেখা paste করুন।
3. Commit করুন। এরপর **Actions** ট্যাবে "Build APK" নিজে থেকে চালু হবে। প্রথমবার ২০-৪০ মিনিট লাগতে পারে।
4. সবুজ টিক এলে ওই run-এ ঢুকে নিচে **Artifacts** থেকে `telegram-ai-bot-apk` নামান। এটা zip, Extract করলে `.apk` ফাইল পাবেন।
5. ফোনে APK পাঠিয়ে ইনস্টল করুন। "Unknown sources" অনুমতি চাইলে দিন।

Actions চালু না হলে Actions ট্যাবে গিয়ে "I understand my workflows, go ahead and enable them" চাপুন। চাইলে নিজে হাতেও চালাতে পারবেন: Actions → Build APK → Run workflow।

## অ্যাপ ব্যবহার

1. অ্যাপ খুলে Telegram bot token (@BotFather থেকে) আর Gemini API key (aistudio.google.com/apikey থেকে) দিন।
2. **Start bot** চাপুন। "Bot is running" লেখা এলে Telegram-এ গিয়ে আপনার bot-কে `/start` পাঠান।
3. token আর key ফোনেই সেভ থাকে, পরের বার আবার দিতে হবে না। GitHub-এ কিছু যায় না।

## বট যেন বন্ধ না হয়

Android ব্যাকগ্রাউন্ড অ্যাপ বন্ধ করে দিতে পারে। তাই:

- ফোনের Settings → Apps → Telegram AI Bot → Battery-তে **Unrestricted** (বা "No restrictions") দিন।
- Recent apps থেকে অ্যাপটা সোয়াইপ করে বন্ধ করবেন না।

## বিল্ড ফেল করলে

Actions-এ লাল ক্রস এলে ওই run-এর লগের শেষের error লাইনগুলো কপি করে আমাকে পাঠান।
