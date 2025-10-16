import logging
import sys
from bot import StoPudovDАdutBot

# Здесь настройка логирования (надо доработать)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('bot.log', encoding='utf-8')
    ]
)

logger = logging.getLogger(__name__)


def main():
    """Это главная функция запуска бота"""
    print("=" * 50)
    print("🏆 StoPudovDАdut - Бот для знакомств")
    print("=" * 50)

    try:
        bot = StoPudovDАdutBot()
        bot.run()

    except KeyboardInterrupt:
        logger.info("⏹️ Бот остановлен пользователем")
        sys.exit(0)

    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
        print(f"\n🔧 Для решения проблемы:")
        print("1. Проверьте настройки в .env файле")
        print("2. Убедитесь, что PostgreSQL запущен")
        print("3. Проверьте токены VK API")
        sys.exit(1)


if __name__ == '__main__':
    main()