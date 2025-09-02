import asyncio
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Dict, Any

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow

import config

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Инициализация бота
bot = Bot(token=config.TELEGRAM_BOT_TOKEN)
dp = Dispatcher()

# Глобальная переменная для хранения последнего времени проверки
last_check_time = None

class GoogleFormsMonitor:
    def __init__(self):
        self.creds = None
        self.service = None
        self.form_id = config.FORM_ID
        
    def authenticate(self):
        """Аутентификация в Google API"""
        try:
            if os.path.exists(config.GOOGLE_CREDENTIALS_FILE):
                self.creds = Credentials.from_authorized_user_file(
                    config.GOOGLE_CREDENTIALS_FILE, config.SCOPES
                )
            
            if not self.creds or not self.creds.valid:
                if self.creds and self.creds.expired and self.creds.refresh_token:
                    self.creds.refresh(Request())
                else:
                    # Здесь нужно будет создать credentials.json файл
                    logger.error("Необходим файл credentials.json для аутентификации")
                    return False
                
                # Сохраняем обновленные credentials
                with open(config.GOOGLE_CREDENTIALS_FILE, 'w') as token:
                    token.write(self.creds.to_json())
            
            self.service = build('forms', 'v1', credentials=self.creds)
            return True
            
        except Exception as e:
            logger.error(f"Ошибка аутентификации: {e}")
            return False
    
    def get_form_info(self):
        """Получение информации о форме"""
        try:
            if not self.service:
                return None
                
            form = self.service.forms().get(formId=self.form_id).execute()
            return form
        except Exception as e:
            logger.error(f"Ошибка получения информации о форме: {e}")
            return None
    
    def get_new_responses(self, since_time=None):
        """Получение новых ответов на форму"""
        try:
            if not self.service:
                return []
                
            # Получаем все ответы
            responses = self.service.forms().responses().list(formId=self.form_id).execute()
            
            if not responses.get('responses'):
                return []
            
            new_responses = []
            
            # Создаем локальную копию since_time с timezone
            local_since_time = None
            if since_time:
                if since_time.tzinfo is None:
                    local_since_time = since_time.replace(tzinfo=timezone.utc)
                else:
                    local_since_time = since_time
            
            for response in responses['responses']:
                # Парсим время ответа и приводим к UTC
                response_time_str = response['lastSubmittedTime']
                if response_time_str.endswith('Z'):
                    response_time = datetime.fromisoformat(response_time_str.replace('Z', '+00:00'))
                else:
                    response_time = datetime.fromisoformat(response_time_str)
                
                # Приводим к UTC если нужно
                if response_time.tzinfo is None:
                    response_time = response_time.replace(tzinfo=timezone.utc)
                
                # Если указано время, фильтруем по нему
                if local_since_time and response_time <= local_since_time:
                    continue
                    
                new_responses.append(response)
            
            return new_responses
            
        except Exception as e:
            logger.error(f"Ошибка получения ответов: {e}")
            return []
    
    def format_response_message(self, response: Dict[str, Any], form_info: Dict[str, Any]) -> str:
        """Форматирование сообщения с ответом на форму"""
        try:
            # Получаем вопросы из формы с правильными ID
            questions = {}
            if 'items' in form_info:
                for item in form_info['items']:
                    if 'questionItem' in item and 'question' in item['questionItem']:
                        question_id = item['questionItem']['question']['questionId']
                        questions[question_id] = item.get('title', 'Без названия')
            
            # Собираем ответы
            answers = {}
            if 'answers' in response:
                for question_id, answer_data in response['answers'].items():
                    # Извлекаем текст ответа
                    if 'textAnswers' in answer_data:
                        answer_text = answer_data['textAnswers']['answers'][0]['value']
                    elif 'choiceAnswers' in answer_data:
                        answer_text = answer_data['choiceAnswers']['answers'][0]['value']
                    else:
                        answer_text = "Ответ не определен"
                    
                    answers[question_id] = answer_text
            
            # Форматируем сообщение
            message = "🚨 НОВАЯ ЗАЯВКА\n"
            message += "=" * 50 + "\n\n"
            
            # 1. Дата заявки
            response_time = response['lastSubmittedTime']
            if response_time.endswith('Z'):
                response_time = response_time.replace('Z', '+00:00')
            try:
                dt = datetime.fromisoformat(response_time)
                formatted_date = dt.strftime("%d.%m.%Y %H:%M")
                message += f"📅 Дата: {formatted_date}\n"
            except:
                message += f"📅 Дата: {response_time}\n"
            
            # 2. Основная информация (кабинет, ФИО, контакты)
            # Ищем по известным ID из анализа формы
            if '0dd7c074' in answers:  # Номер кабинета
                message += f"🏢 Кабинет: {answers['0dd7c074']}\n"
            
            if '50890e37' in answers:  # ФИО преподавателя
                message += f"👤 ФИО: {answers['50890e37']}\n"
            
            if '7e334b36' in answers:  # Контакт
                message += f"📞 Контакт: {answers['7e334b36']}\n"
            
            # 3. Тип проблемы
            if '2ad576f0' in answers:  # С чем связана проблема
                problem_type = answers['2ad576f0']
                message += f"\n🔧 Тип проблемы: {problem_type}\n"
                
                # Детали в зависимости от типа проблемы
                if 'принтер' in problem_type.lower():
                    if '3cfa9584' in answers:  # Модель принтера
                        message += f"📋 Модель: {answers['3cfa9584']}\n"
                    if '40ab89a4' in answers:  # Описание проблемы с принтером
                        message += f"📝 Описание: {answers['40ab89a4']}\n"
                
                elif 'компьютер' in problem_type.lower():
                    if '6676e66a' in answers:  # Неисправность компьютера
                        message += f"💻 Неисправность: {answers['6676e66a']}\n"
                    if '8a8b8c8d' in answers:  # Описание проблемы с компьютером (замените на реальный ID)
                        message += f"📝 Описание: {answers['8a8b8c8d']}\n"
                
                elif 'интернет' in problem_type.lower():
                    if '9a9b9c9d' in answers:  # Описание проблемы с интернетом (замените на реальный ID)
                        message += f"🌐 Описание: {answers['9a9b9c9d']}\n"
                
                else:
                    # Для других типов проблем
                    for question_id, answer_text in answers.items():
                        if question_id not in ['0dd7c074', '50890e37', '7e334b36', '2ad576f0']:
                            question_title = questions.get(question_id, f"Вопрос {question_id}")
                            if 'описание' in question_title.lower() or 'проблема' in question_title.lower():
                                message += f"📝 {question_title}: {answer_text}\n"
            
            # 4. Хронологический порядок действий (если есть)
            chronological_answers = []
            for question_id, answer_text in answers.items():
                question_title = questions.get(question_id, '')
                if 'хронологический' in question_title.lower() or 'порядок' in question_title.lower():
                    # Убираем дублирование с основным описанием
                    if answer_text not in [answers.get('40ab89a4', ''), answers.get('6676e66a', ''), answers.get('9a9b9c9d', '')]:
                        chronological_answers.append(answer_text)
            
            if chronological_answers:
                message += f"\n⏰ Хронологический порядок действий:\n"
                for i, answer in enumerate(chronological_answers, 1):
                    message += f"{i}. {answer}\n"
            
            message += "\n" + "=" * 50
            message += f"\n🆔 ID: {response['responseId'][:8]}..."
            
            return message
            
        except Exception as e:
            logger.error(f"Ошибка форматирования ответа: {e}")
            return f"📝 Новый ответ получен, но произошла ошибка при обработке: {e}"

# Создаем экземпляр монитора
forms_monitor = GoogleFormsMonitor()

@dp.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    await message.answer(
        "👋 Привет! Я бот для отслеживания ответов Google Forms.\n\n"
        "Команды:\n"
        "/start - Начать работу\n"
        "/check - Проверить новые ответы\n"
        "/status - Статус подключения к Google Forms"
    )

@dp.message(Command("check"))
async def cmd_check(message: Message):
    """Проверка новых ответов"""
    try:
        # Проверяем аутентификацию
        if not forms_monitor.authenticate():
            await message.answer("❌ Ошибка аутентификации в Google API")
            return
        
        # Получаем информацию о форме
        form_info = forms_monitor.get_form_info()
        if not form_info:
            await message.answer("❌ Не удалось получить информацию о форме")
            return
        
        # Получаем новые ответы
        global last_check_time
        new_responses = forms_monitor.get_new_responses(last_check_time)
        
        if not new_responses:
            await message.answer("📭 Новых ответов нет")
            return
        
        # Отправляем уведомления о новых ответах
        if len(new_responses) == 1:
            # Если один ответ, отправляем его сразу
            formatted_message = forms_monitor.format_response_message(new_responses[0], form_info)
            await message.answer(formatted_message)
        else:
            # Если несколько ответов, отправляем краткий список
            summary = f"📋 Найдено {len(new_responses)} новых ответов:\n\n"
            for i, response in enumerate(new_responses, 1):
                response_time = response['lastSubmittedTime']
                if response_time.endswith('Z'):
                    response_time = response_time.replace('Z', '+00:00')
                try:
                    dt = datetime.fromisoformat(response_time)
                    formatted_date = dt.strftime("%d.%m.%Y %H:%M")
                    summary += f"{i}. {formatted_date} - ID: {response['responseId'][:8]}...\n"
                except:
                    summary += f"{i}. {response_time} - ID: {response['responseId'][:8]}...\n"
            
            await message.answer(summary)
            
            # Отправляем детальную информацию по каждому ответу
            for response in new_responses:
                formatted_message = forms_monitor.format_response_message(response, form_info)
                await message.answer(formatted_message)
        
        # Обновляем время последней проверки
        last_check_time = datetime.now(timezone.utc)
        
        await message.answer(f"✅ Проверка завершена")
        
    except Exception as e:
        logger.error(f"Ошибка при проверке: {e}")
        await message.answer(f"❌ Произошла ошибка: {e}")

@dp.message(Command("status"))
async def cmd_status(message: Message):
    """Проверка статуса подключения"""
    try:
        if forms_monitor.authenticate():
            form_info = forms_monitor.get_form_info()
            if form_info:
                await message.answer(
                    f"✅ Подключение к Google Forms активно\n"
                    f"📋 Форма: {form_info.get('title', 'Без названия')}\n"
                    f"🆔 ID формы: {config.FORM_ID}"
                )
            else:
                await message.answer("⚠️ Подключение активно, но не удается получить информацию о форме")
        else:
            await message.answer("❌ Ошибка подключения к Google API")
    except Exception as e:
        await message.answer(f"❌ Ошибка проверки статуса: {e}")

async def periodic_check():
    """Периодическая проверка новых ответов"""
    global last_check_time
    
    # Инициализируем время последней проверки текущим временем
    if last_check_time is None:
        last_check_time = datetime.now(timezone.utc)
        logger.info("Инициализация времени последней проверки")
    
    while True:
        try:
            # Проверяем каждые 5 минут
            await asyncio.sleep(300)
            
            # Проверяем аутентификацию
            if not forms_monitor.authenticate():
                continue
            
            # Получаем новые ответы
            new_responses = forms_monitor.get_new_responses(last_check_time)
            
            if new_responses:
                # Получаем информацию о форме для форматирования
                form_info = forms_monitor.get_form_info()
                
                # Отправляем уведомления
                for response in new_responses:
                    formatted_message = forms_monitor.format_response_message(response, form_info)
                    await bot.send_message(config.YOUR_TELEGRAM_ID, formatted_message)
                
                # Обновляем время последней проверки
                last_check_time = datetime.now(timezone.utc)
                logger.info(f"Отправлено {len(new_responses)} новых ответов")
                
        except Exception as e:
            logger.error(f"Ошибка в периодической проверке: {e}")

async def main():
    """Основная функция"""
    logger.info("Запуск Telegram бота...")
    
    # Запускаем периодическую проверку в фоне
    asyncio.create_task(periodic_check())
    
    # Запускаем бота
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
