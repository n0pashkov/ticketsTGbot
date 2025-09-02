import os
from dotenv import load_dotenv

# Загружаем переменные окружения из .env файла
load_dotenv()

# Telegram Bot Token
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', 'your_telegram_bot_token_here')

# Google API credentials
GOOGLE_CREDENTIALS_FILE = os.getenv('GOOGLE_CREDENTIALS_FILE', 'token.json')

# Google Form ID
FORM_ID = os.getenv('FORM_ID', 'your_google_form_id_here')

# Your Telegram User ID (where to send notifications)
YOUR_TELEGRAM_ID = os.getenv('YOUR_TELEGRAM_ID', 'your_telegram_user_id_here')

# Google API scopes
SCOPES = [
    'https://www.googleapis.com/auth/forms.body.readonly',
    'https://www.googleapis.com/auth/forms.responses.readonly'
]
