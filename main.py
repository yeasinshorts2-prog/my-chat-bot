import json
import os
import time

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.utils import platform

from bot_core import DEFAULT_MODEL, BotRunner

MAX_LOG_LINES = 200


def acquire_wakelock():
    """ফোনের স্ক্রিন বন্ধ হলেও যেন CPU চালু থাকে।"""
    if platform != "android":
        return None
    try:
        from jnius import autoclass

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Context = autoclass("android.content.Context")
        PowerManager = autoclass("android.os.PowerManager")
        pm = PythonActivity.mActivity.getSystemService(Context.POWER_SERVICE)
        lock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "tgaibot:wake")
        lock.acquire()
        return lock
    except Exception:
        return None


def release_wakelock(lock):
    try:
        if lock is not None and lock.isHeld():
            lock.release()
    except Exception:
        pass


class BotApp(App):
    title = "Telegram AI Bot"

    def build(self):
        Window.clearcolor = (0.07, 0.08, 0.10, 1)
        self.runner = None
        self.wakelock = None
        self.log_lines = []

        root = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))

        root.add_widget(
            Label(
                text="Telegram AI Bot (Gemini)",
                size_hint_y=None,
                height=dp(40),
                font_size="20sp",
                bold=True,
            )
        )

        self.token_in = TextInput(
            hint_text="Telegram bot token",
            multiline=False,
            password=True,
            write_tab=False,
            size_hint_y=None,
            height=dp(46),
        )
        self.key_in = TextInput(
            hint_text="Gemini API key",
            multiline=False,
            password=True,
            write_tab=False,
            size_hint_y=None,
            height=dp(46),
        )
        self.model_in = TextInput(
            text=DEFAULT_MODEL,
            hint_text="Gemini model",
            multiline=False,
            write_tab=False,
            size_hint_y=None,
            height=dp(46),
        )
        for w in (self.token_in, self.key_in, self.model_in):
            root.add_widget(w)

        self.btn = Button(text="Start bot", size_hint_y=None, height=dp(54))
        self.btn.bind(on_release=self.toggle)
        root.add_widget(self.btn)

        self.scroll = ScrollView()
        self.log_label = Label(
            text="",
            size_hint_y=None,
            halign="left",
            valign="top",
            font_size="13sp",
        )
        self.log_label.bind(
            width=lambda *_: setattr(
                self.log_label, "text_size", (self.log_label.width, None)
            ),
            texture_size=lambda *_: setattr(
                self.log_label, "height", self.log_label.texture_size[1]
            ),
        )
        self.scroll.add_widget(self.log_label)
        root.add_widget(self.scroll)

        self.load_config()
        self.log("Enter your Telegram token and Gemini key, then press Start.")
        return root

    # ---------- সেটিংস সেভ/লোড ----------
    @property
    def config_path(self):
        return os.path.join(self.user_data_dir, "config.json")

    def load_config(self):
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.token_in.text = data.get("token", "")
            self.key_in.text = data.get("gemini_key", "")
            self.model_in.text = data.get("model", DEFAULT_MODEL)
        except Exception:
            pass

    def save_config(self):
        try:
            os.makedirs(self.user_data_dir, exist_ok=True)
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "token": self.token_in.text.strip(),
                        "gemini_key": self.key_in.text.strip(),
                        "model": self.model_in.text.strip(),
                    },
                    f,
                )
        except Exception as e:
            self.log(f"Could not save settings: {e}")

    # ---------- লগ ----------
    def log(self, message):
        """যেকোনো থ্রেড থেকে ডাকা যাবে।"""
        stamp = time.strftime("%H:%M:%S")
        Clock.schedule_once(lambda dt: self._append_log(f"[{stamp}] {message}"))

    def _append_log(self, line):
        self.log_lines.append(line)
        del self.log_lines[:-MAX_LOG_LINES]
        self.log_label.text = "\n".join(self.log_lines)
        Clock.schedule_once(lambda dt: setattr(self.scroll, "scroll_y", 0), 0.1)

    # ---------- Start / Stop ----------
    def toggle(self, *_):
        if self.runner is not None and self.runner.running:
            self.runner.stop()
            self.btn.text = "Stopping..."
            self.btn.disabled = True
            self.log("Stopping... (can take up to 30 seconds)")
            return

        token = self.token_in.text.strip()
        key = self.key_in.text.strip()
        model = self.model_in.text.strip() or DEFAULT_MODEL
        if not token or not key:
            self.log("Please fill in both the Telegram token and the Gemini key.")
            return

        self.save_config()
        self.runner = BotRunner(
            token, key, model, log=self.log, on_stopped=self._on_stopped
        )
        self.wakelock = acquire_wakelock()
        self.runner.start()
        self.btn.text = "Stop bot"
        self.log("Starting...")

    def _on_stopped(self):
        def reset(dt):
            release_wakelock(self.wakelock)
            self.wakelock = None
            self.btn.text = "Start bot"
            self.btn.disabled = False

        Clock.schedule_once(reset)

    # ---------- Android লাইফসাইকেল ----------
    def on_pause(self):
        return True  # অ্যাপ ব্যাকগ্রাউন্ডে গেলেও বট চলতে থাকবে

    def on_resume(self):
        pass

    def on_stop(self):
        if self.runner is not None:
            self.runner.stop()


if __name__ == "__main__":
    BotApp().run()
