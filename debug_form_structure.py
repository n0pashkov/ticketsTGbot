#!/usr/bin/env python3
"""
Скрипт для детального анализа структуры Google Form
"""

import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
import json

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

def analyze_form_structure():
    """Анализ структуры формы"""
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
        
        # Анализируем структуру вопросов
        print(f"\n📝 СТРУКТУРА ВОПРОСОВ:")
        print("=" * 60)
        
        if 'items' in form_info:
            for i, item in enumerate(form_info['items']):
                question_id = item.get('questionId', 'Нет ID')
                title = item.get('title', 'Без названия')
                question_type = item.get('question', {}).get('questionType', 'Неизвестный тип')
                
                print(f"{i+1:2d}. ID: {question_id}")
                print(f"    Вопрос: {title}")
                print(f"    Тип: {question_type}")
                
                # Дополнительная информация о вопросе
                if 'question' in item:
                    q = item['question']
                    if 'textQuestion' in q:
                        print(f"    Подтип: Текстовый вопрос")
                    elif 'choiceQuestion' in q:
                        print(f"    Подтип: Вопрос с выбором")
                        choices = q['choiceQuestion'].get('choices', [])
                        if choices:
                            print(f"    Варианты ответов:")
                            for choice in choices[:3]:  # Показываем первые 3
                                print(f"      - {choice.get('value', 'Без значения')}")
                            if len(choices) > 3:
                                print(f"      ... и еще {len(choices) - 3}")
                
                print()
        
        # Получаем последние ответы
        responses = service.forms().responses().list(formId=form_id).execute()
        
        if not responses.get('responses'):
            print("📭 Ответов на форму нет")
            return
        
        print(f"\n📊 АНАЛИЗ ОТВЕТОВ:")
        print("=" * 60)
        
        # Анализируем первый ответ
        latest_response = responses['responses'][0]
        print(f"Последний ответ:")
        print(f"  Время: {latest_response['lastSubmittedTime']}")
        print(f"  ID: {latest_response['responseId']}")
        
        if 'answers' in latest_response:
            print(f"\n  Ответы:")
            for question_id, answer_data in latest_response['answers'].items():
                if 'textAnswers' in answer_data:
                    answer_text = answer_data['textAnswers']['answers'][0]['value']
                    print(f"    {question_id}: {answer_text}")
                elif 'choiceAnswers' in answer_data:
                    answer_text = answer_data['choiceAnswers']['answers'][0]['value']
                    print(f"    {question_id}: {answer_text}")
                else:
                    print(f"    {question_id}: Неизвестный тип ответа")
        
        # Сохраняем структуру формы в файл для анализа
        with open('form_structure.json', 'w', encoding='utf-8') as f:
            json.dump(form_info, f, ensure_ascii=False, indent=2)
        print(f"\n💾 Структура формы сохранена в form_structure.json")
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("🔍 Анализ структуры Google Form")
    print("=" * 60)
    analyze_form_structure()
