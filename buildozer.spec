[app]
title = Telegram AI Bot
package.name = telegramaibot
package.domain = org.example

source.dir = .
source.include_exts = py
version = 0.1

requirements = python3,kivy==2.3.0,certifi

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,WAKE_LOCK
android.api = 33
android.minapi = 24
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.allow_backup = False

[buildozer]
log_level = 2
warn_on_root = 0
