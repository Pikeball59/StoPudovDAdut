import os
from dotenv import load_dotenv
from pathlib import Path

# Тихая загрузка .env файла с настройками (пока оставим так)
env_path = Path(__file__).parent / '.env'
if env_path.exists():
    load_dotenv(env_path)


class Config:
    """Здесь конфигурация приложения StoPudovDАdut"""

    # VK API Tokens - токены для работы с VK API
    VK_GROUP_TOKEN = os.getenv('VK_GROUP_TOKEN')  # Токен группы для получения сообщений
    VK_USER_TOKEN = os.getenv('VK_USER_TOKEN')    # Токен пользователя для поиска
    VK_API_VERSION = os.getenv('VK_API_VERSION', '5.131')  # Версия VK API

    # Database PostgreSQL - Здесь настройки подключения к базе данных
    DB_CONFIG = {
        'host': os.getenv('DB_HOST', 'localhost'),      # Хост базы данных
        'database': os.getenv('DB_NAME', 'stopudovdadut'),  # Название базы данных
        'user': os.getenv('DB_USER', 'postgres'),       # Пользователь PostgreSQL
        'password': os.getenv('DB_PASSWORD', ''),       # Пароль пользователя
        'port': os.getenv('DB_PORT', '5432')            # Порт подключения
    }

    # Здесь настройки поиска (можно тыкаться и менять)
    SEARCH_COUNT = 50   # Количество пользователей для поиска за один запрос к VK API
    AGE_DIFF = 5        # Допустимая разница в возрасте (±5 лет от возраста пользователя)
    MIN_AGE = 18        # Минимальный возраст для поиска (защита от несовершеннолетних)
    MAX_AGE = 40        # Максимальный возраст для поиска (разумный предел для знакомств)

    @classmethod
    def validate(cls):
        """Здесь проверка корректности конфигурации приложения"""
        errors = []

        if not cls.VK_GROUP_TOKEN:
            errors.append("VK_GROUP_TOKEN не установлен")
        if not cls.VK_USER_TOKEN:
            errors.append("VK_USER_TOKEN не установлен")
        if not cls.DB_CONFIG['password']:
            errors.append("DB_PASSWORD не установлен")

        if errors:
            raise ValueError("Ошибки конфигурации:\n• " + "\n• ".join(errors))

        return True