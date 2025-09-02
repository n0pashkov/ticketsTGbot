#!/usr/bin/env python3
"""
Тестовый скрипт для проверки подключения к Google Forms API
"""

import os
import json
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow

# Scopes для Google Forms API
SCOPES = [
    'https://www.googleapis.com/auth/forms.body.readonly',
    'https://www.googleapis.com/auth/forms.responses.readonly'
]

def authenticate_google():
    """Аутентификация в Google API"""
    creds = None
    
    # Проверяем существующий токен
    if os.path.exists('token.json'):
        print("📁 Найден существующий токен, загружаем...")
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    
    # Если нет валидных credentials, запрашиваем новые
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("🔄 Обновляем истекший токен...")
            creds.refresh(Request())
        else:
            print("🔑 Запрашиваем новые credentials...")
            if not os.path.exists('credentials.json'):
                print("❌ Файл credentials.json не найден!")
                print("📥 Скачайте его из Google Cloud Console")
                return None
            
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Сохраняем credentials для следующего использования
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
        print("✅ Токен сохранен в token.json")
    
    return creds

def test_forms_api(creds):
    """Тестирование Google Forms API"""
    try:
        # Создаем сервис
        service = build('forms', 'v1', credentials=creds)
        print("✅ Сервис Google Forms создан успешно")
        
        # Получаем список форм (если есть доступ)
        try:
            forms = service.forms().list().execute()
            if 'forms' in forms:
                print(f"📋 Найдено форм: {len(forms['forms'])}")
                for form in forms['forms'][:3]:  # Показываем первые 3
                    print(f"  • {form.get('title', 'Без названия')} (ID: {form['formId']})")
            else:
                print("📋 Формы не найдены или нет доступа")
        except Exception as e:
            print(f"⚠️ Не удалось получить список форм: {e}")
        
        return service
        
    except Exception as e:
        print(f"❌ Ошибка создания сервиса: {e}")
        return None

def test_specific_form(service, form_id):
    """Тестирование конкретной формы"""
    if not form_id or form_id == 'your_google_form_id_here':
        print("⚠️ FORM_ID не настроен, пропускаем тест формы")
        return
    
    try:
        print(f"\n🔍 Тестируем форму с ID: {form_id}")
        
        # Получаем информацию о форме
        form = service.forms().get(formId=form_id).execute()
        print(f"✅ Форма найдена: {form.get('title', 'Без названия')}")
        
        # Получаем структуру формы
        if 'items' in form:
            print(f"📝 Вопросов в форме: {len(form['items'])}")
            for i, item in enumerate(form['items'][:3]):  # Показываем первые 3 вопроса
                question_title = item.get('title', 'Без названия')
                print(f"  {i+1}. {question_title}")
        
        # Получаем ответы на форму
        responses = service.forms().responses().list(formId=form_id).execute()
        if 'responses' in responses:
            print(f"📊 Ответов на форму: {len(responses['responses'])}")
            if responses['responses']:
                latest_response = responses['responses'][0]
                print(f"  Последний ответ: {latest_response.get('lastSubmittedTime', 'Неизвестно')}")
        else:
            print("📊 Ответов на форму нет")
            
    except Exception as e:
        print(f"❌ Ошибка при тестировании формы: {e}")

def main():
    """Основная функция"""
    print("🚀 Тестирование Google Forms API")
    print("=" * 40)
    
    # Аутентификация
    creds = authenticate_google()
    if not creds:
        print("❌ Аутентификация не удалась")
        return
    
    print("✅ Аутентификация успешна!")
    
    # Тестирование API
    service = test_forms_api(creds)
    if not service:
        print("❌ Не удалось создать сервис")
        return
    
    # Тестирование конкретной формы (если указан ID)
    form_id = input("\n🔍 Введите ID формы для тестирования (или Enter для пропуска): ").strip()
    if form_id:
        test_specific_form(service, form_id)
    
    print("\n✅ Тестирование завершено!")
    print("\n📋 Следующие шаги:")
    print("1. Создайте Telegram бота через @BotFather")
    print("2. Создайте файл .env с настройками")
    print("3. Запустите telegram_bot.py")

if __name__ == "__main__":
    main()
