@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist venv (
    echo Virtual environment বানানো হচ্ছে...
    python -m venv venv
)

call venv\Scripts\activate
pip install -r requirements.txt -q

python bot.py
pause
