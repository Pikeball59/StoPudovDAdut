import os
from dotenv import load_dotenv
from pathlib import Path

# Загрузка .env файла
env_path = Path('.') / '.env'
if env_path.exists():
    load_dotenv(env_path, override=True)  # override=True для перезаписи существующих переменных


class Config:
    """Конфигурация приложения StoPudovDadut"""

    # VK API Tokens
    VK_GROUP_TOKEN = os.getenv('VK_GROUP_TOKEN')
    VK_USER_TOKEN = os.getenv('VK_USER_TOKEN')
    VK_API_VERSION = os.getenv('VK_API_VERSION', '5.131')

    # Database PostgreSQL
    DB_CONFIG = {
        'host': os.getenv('DB_HOST', 'localhost'),
        'database': os.getenv('DB_NAME', 'stopudovdadut'),
        'user': os.getenv('DB_USER', 'postgres'),
        'password': os.getenv('DB_PASSWORD', ''),
        'port': int(os.getenv('DB_PORT', '5432'))  # Преобразование в int
    }

    # Настройки поиска
    SEARCH_COUNT = 50
    AGE_DIFF = 5
    MIN_AGE = 18
    MAX_AGE = 40

    @classmethod
    def validate(cls):
        """Проверка корректности конфигурации приложения"""
        errors = []

        # Проверка обязательных строковых параметров
        required_strings = {
            'VK_GROUP_TOKEN': cls.VK_GROUP_TOKEN,
            'VK_USER_TOKEN': cls.VK_USER_TOKEN,
            'DB_HOST': cls.DB_CONFIG['host'],
            'DB_NAME': cls.DB_CONFIG['database'], 
            'DB_USER': cls.DB_CONFIG['user'],
            'DB_PASSWORD': cls.DB_CONFIG['password']
        }
        
        for name, value in required_strings.items():
            if not value or not value.strip():
                errors.append(f"{name} не установлен или пустой")

        # Проверка числовых параметров
        if cls.SEARCH_COUNT <= 0 or cls.SEARCH_COUNT > 1000:
            errors.append("SEARCH_COUNT должен быть между 1 и 1000")
        if cls.MIN_AGE < 18:
            errors.append("MIN_AGE не может быть меньше 18")
        if cls.MAX_AGE <= cls.MIN_AGE:
            errors.append("MAX_AGE должен быть больше MIN_AGE")
        if cls.AGE_DIFF < 0:
            errors.append("AGE_DIFF не может быть отрицательным")

        if errors:
            raise ValueError("Ошибки конфигурации:\n• " + "\n• ".join(errors))

        return True

    @classmethod
    def get_db_connection_string(cls):
        """Формирование строки подключения к БД"""
        return (f"postgresql://{cls.DB_CONFIG['user']}:{cls.DB_CONFIG['password']}"
                f"@{cls.DB_CONFIG['host']}:{cls.DB_CONFIG['port']}/{cls.DB_CONFIG['database']}")
