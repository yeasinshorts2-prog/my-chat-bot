"""Telegram <-> Gemini বটের মূল অংশ।

শুধু Python-এর standard library (urllib) আর certifi ব্যবহার করা হয়েছে,
যাতে Android-এ APK বানানো সহজ হয়।
"""
import json
import os
import ssl
import threading
import urllib.error
import urllib.request

try:
    import certifi

    _SSL_CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    _SSL_CTX = ssl.create_default_context()

TELEGRAM_BASE = os.environ.get("TELEGRAM_API_BASE", "https://api.telegram.org")
GEMINI_BASE = os.environ.get(
    "GEMINI_API_BASE", "https://generativelanguage.googleapis.com"
)
DEFAULT_MODEL = "gemini-2.5-flash"
MAX_HISTORY = 20  # প্রতি চ্যাটে সর্বোচ্চ কতগুলো মেসেজ মনে রাখবে

SYSTEM_PROMPT = (
    "You are a friendly, helpful AI assistant inside a Telegram chat. "
    "Reply in the same language the user writes in (Bangla if they write Bangla). "
    "Keep answers clear and reasonably short."
)

WELCOME = (
    "হ্যালো! আমি একটা AI বট। যা খুশি জিজ্ঞেস করুন।\n"
    "নতুন করে কথোপকথন শুরু করতে /reset লিখুন।"
)


class ApiError(Exception):
    def __init__(self, code, message):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def _short_error(body):
    try:
        data = json.loads(body)
        err = data.get("error")
        if isinstance(err, dict):
            return err.get("message", body[:300])
        return data.get("description", body[:300])
    except Exception:
        return body[:300]


def _post_json(url, payload, headers=None, timeout=60):
    data = json.dumps(payload).encode("utf-8")
    all_headers = {"Content-Type": "application/json"}
    if headers:
        all_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=all_headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_SSL_CTX) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        raise ApiError(e.code, _short_error(body)) from None
    except urllib.error.URLError as e:
        raise ApiError(0, f"network error: {e.reason}") from None


class BotRunner:
    def __init__(self, token, gemini_key, model, log, on_stopped=None):
        self.token = token
        self.gemini_key = gemini_key
        self.model = model or DEFAULT_MODEL
        self.log = log
        self.on_stopped = on_stopped
        self.histories = {}
        self._stop = threading.Event()
        self._thread = None

    # ---------- নিয়ন্ত্রণ ----------
    @property
    def running(self):
        return self._thread is not None and self._thread.is_alive()

    def start(self):
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    # ---------- API কল ----------
    def _tg(self, method, payload, timeout=40):
        url = f"{TELEGRAM_BASE}/bot{self.token}/{method}"
        res = _post_json(url, payload, timeout=timeout)
        if not res.get("ok"):
            raise ApiError(res.get("error_code", 0), str(res.get("description", res)))
        return res["result"]

    def _gemini(self, contents):
        url = f"{GEMINI_BASE}/v1beta/models/{self.model}:generateContent"
        payload = {
            "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": contents,
        }
        res = _post_json(
            url, payload, headers={"x-goog-api-key": self.gemini_key}, timeout=90
        )
        candidates = res.get("candidates") or []
        if not candidates:
            return ""
        parts = (candidates[0].get("content") or {}).get("parts") or []
        return "".join(p.get("text", "") for p in parts).strip()

    def _ask(self, chat_id, text):
        history = self.histories.setdefault(chat_id, [])
        history.append({"role": "user", "parts": [{"text": text}]})
        try:
            reply = self._gemini(history)
        except Exception:
            history.pop()
            raise
        if not reply:
            history.pop()
            return "দুঃখিত, উত্তর তৈরি করতে পারলাম না। অন্যভাবে লিখে দেখুন।"
        history.append({"role": "model", "parts": [{"text": reply}]})
        while len(history) > MAX_HISTORY:
            del history[:2]
        return reply

    def _send(self, chat_id, text):
        # Telegram-এ এক মেসেজে সর্বোচ্চ ৪০৯৬ অক্ষর
        for i in range(0, len(text), 4000):
            self._tg("sendMessage", {"chat_id": chat_id, "text": text[i : i + 4000]})

    # ---------- মেসেজ সামলানো ----------
    def _handle(self, update):
        msg = update.get("message")
        if not msg:
            return
        chat_id = msg["chat"]["id"]
        text = (msg.get("text") or "").strip()
        if not text:
            self._send(chat_id, "আমি আপাতত শুধু লেখা মেসেজ বুঝি।")
            return

        if text.startswith("/start"):
            self._send(chat_id, WELCOME)
            return
        if text.startswith("/reset"):
            self.histories.pop(chat_id, None)
            self._send(chat_id, "কথোপকথন রিসেট হয়েছে।")
            return

        try:
            self._tg("sendChatAction", {"chat_id": chat_id, "action": "typing"}, timeout=10)
        except Exception:
            pass
        try:
            reply = self._ask(chat_id, text)
        except ApiError as e:
            self.log(f"Gemini error: {e.message}")
            reply = "দুঃখিত, একটা সমস্যা হয়েছে। একটু পরে আবার চেষ্টা করুন।"
        self._send(chat_id, reply)
        self.log(f"Replied to chat {chat_id}")

    # ---------- মূল লুপ ----------
    def _run(self):
        try:
            try:
                me = self._tg("getMe", {}, timeout=15)
                self.log(f"Telegram connected: @{me.get('username', '?')}")
            except ApiError as e:
                self.log(f"Telegram token problem: {e.message}")
                return
            try:
                self._gemini([{"role": "user", "parts": [{"text": "hi"}]}])
                self.log("Gemini key OK. Bot is running. Send /start to your bot.")
            except ApiError as e:
                self.log(f"Gemini key/model problem: {e.message}")
                return

            offset = None
            while not self._stop.is_set():
                try:
                    payload = {"timeout": 25, "allowed_updates": ["message"]}
                    if offset is not None:
                        payload["offset"] = offset
                    updates = self._tg("getUpdates", payload, timeout=40)
                    for update in updates:
                        offset = update["update_id"] + 1
                        if self._stop.is_set():
                            break
                        try:
                            self._handle(update)
                        except Exception as e:
                            self.log(f"Message error: {e}")
                except ApiError as e:
                    if e.code == 409:
                        self.log("Another copy of this bot is running somewhere. Retrying...")
                    else:
                        self.log(f"Telegram error: {e.message}")
                    self._stop.wait(5)
                except Exception as e:
                    self.log(f"Connection problem: {e}")
                    self._stop.wait(5)
        finally:
            self.log("Bot stopped.")
            if self.on_stopped:
                self.on_stopped()
