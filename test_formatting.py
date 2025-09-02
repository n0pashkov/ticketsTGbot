#!/usr/bin/env python3
"""
Тестовый скрипт для демонстрации нового форматирования сообщений
"""

import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from datetime import datetime, timezone

# Scopes для Google Forms API
SCOPES = [
    'https://www.googleapis.com/auth/forms.body.readonly',
    'https://www.googleapis.com/auth/forms.responses.readonly'
]

def authenticate_google():
    """Аутентификация в Google API"""
    creds = None
    
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists('credentials.json'):
                print("❌ Файл credentials.json не найден!")
                return None
            
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    
    return creds

def test_new_formatting():
    """Тестирование нового форматирования"""
    try:
        # Аутентификация
        creds = authenticate_google()
        if not creds:
            print("❌ Аутентификация не удалась")
            return
        
        # Создаем сервис
        service = build('forms', 'v1', credentials=creds)
        
        # ID вашей формы
        form_id = '1guJPZ1OPsderQPJCFK3dbZG1EqrYv69c887je5CabKc'
        
        # Получаем информацию о форме
        form_info = service.forms().get(formId=form_id).execute()
        print(f"✅ Форма: {form_info.get('title', 'Без названия')}")
        
        # Получаем последние ответы
        responses = service.forms().responses().list(formId=form_id).execute()
        
        if not responses.get('responses'):
            print("📭 Ответов на форму нет")
            return
        
        print(f"\n📊 Найдено ответов: {len(responses['responses'])}")
        
        # Тестируем форматирование на последнем ответе
        latest_response = responses['responses'][0]
        print(f"\n🔍 Тестируем форматирование последнего ответа:")
        print(f"   Время: {latest_response['lastSubmittedTime']}")
        print(f"   ID: {latest_response['responseId']}")
        
        # Импортируем функцию форматирования
        import sys
        sys.path.append('.')
        from telegram_bot import GoogleFormsMonitor
        
        forms_monitor = GoogleFormsMonitor()
        forms_monitor.form_id = form_id
        forms_monitor.service = service
        
        # Форматируем сообщение
        formatted_message = forms_monitor.format_response_message(latest_response, form_info)
        
        print("\n📱 ОТФОРМАТИРОВАННОЕ СООБЩЕНИЕ:")
        print("=" * 50)
        print(formatted_message)
        print("=" * 50)
        
        # Показываем структуру ответа
        print(f"\n🔍 Структура ответа:")
        if 'answers' in latest_response:
            for question_id, answer_data in latest_response['answers'].items():
                if 'textAnswers' in answer_data:
                    answer_text = answer_data['textAnswers']['answers'][0]['value']
                elif 'choiceAnswers' in answer_data:
                    answer_text = answer_data['choiceAnswers']['answers'][0]['value']
                else:
                    answer_text = "Неизвестный тип ответа"
                
                print(f"  {question_id}: {answer_text}")
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("🚀 Тестирование нового форматирования сообщений")
    print("=" * 50)
    test_new_formatting()
