import vk_api
from config import Config


def check_group_settings():
    """Здесь проверка корректности настроек группы ВКонтакте для работы бота"""
    print("🔍 Проверка настроек группы...")

    try:
        # Здесь инициализация VK API с токеном группы
        vk = vk_api.VkApi(token=Config.VK_GROUP_TOKEN)
        api = vk.get_api()

        # Здесь получение информации о группе
        groups = api.groups.getById(fields='messages')
        group = groups[0]
        group_id = group['id']

        print(f"👥 Группа: {group['name']} (ID: {group_id})")

        # Здесь проверка основных настроек группы
        settings = api.groups.getSettings(group_id=group_id)
        print(f"📨 Сообщения: {'✅ ВКЛЮЧЕНЫ' if settings.get('messages') == 1 else '❌ ВЫКЛЮЧЕНЫ'}")
        print(f"🤖 Боты: {'✅ РАЗРЕШЕНЫ' if settings.get('bots_capabilities') == 1 else '❌ ЗАПРЕЩЕНЫ'}")

        # Здесь проверка настроек LongPoll (для получения сообщений в реальном времени. Это все в настройках вк-группы)
        try:
            longpoll_settings = api.groups.getLongPollSettings(group_id=group_id)
            print(f"🔔 LongPoll: {'✅ ВКЛЮЧЕН' if longpoll_settings.get('is_enabled') else '❌ ВЫКЛЮЧЕН'}")
        except Exception as e:
            print(f"❌ LongPoll: НЕ НАСТРОЕН ({e})")

        # Здесь рекомендации по настройке
        print("\n🎯 Рекомендации:")
        if settings.get('messages') != 1:
            print("• Включите 'Сообщения сообщества' в настройках группы")
        if settings.get('bots_capabilities') != 1:
            print("• Разрешите 'Возможности ботов' в настройках группы")

        print("\n✅ Проверка завершена!")

    except Exception as e:
        print(f"❌ Ошибка проверки: {e}")

# Тут запуск функции проверки настроек группы
if __name__ == '__main__':
    check_group_settings()