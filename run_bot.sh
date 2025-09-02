#!/bin/bash

# Скрипт для запуска Telegram бота

echo "🚀 Запуск Telegram бота для Google Forms..."

# Проверяем наличие виртуального окружения
if [ ! -d "venv" ]; then
    echo "❌ Виртуальное окружение не найдено!"
    echo "📋 Создайте его командой: python -m venv venv"
    exit 1
fi

# Активируем виртуальное окружение
echo "🔧 Активация виртуального окружения..."
source venv/bin/activate

# Проверяем зависимости
echo "📦 Проверка зависимостей..."
pip install -r requirements.txt

# Проверяем наличие необходимых файлов
if [ ! -f "credentials.json" ]; then
    echo "❌ Файл credentials.json не найден!"
    echo "📥 Скачайте его из Google Cloud Console"
    exit 1
fi

if [ ! -f ".env" ]; then
    echo "⚠️ Файл .env не найден!"
    echo "📝 Создайте его с настройками бота"
    echo "Пример содержимого:"
    echo "TELEGRAM_BOT_TOKEN=your_token_here"
    echo "FORM_ID=your_form_id_here"
    echo "YOUR_TELEGRAM_ID=your_user_id_here"
    exit 1
fi

# Запускаем бота
echo "✅ Все проверки пройдены, запускаем бота..."
python telegram_bot.py
