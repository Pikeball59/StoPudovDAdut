import logging
import time
from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType
from database import Database
from vk_client import VKClient
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StoPudovDАdutBot:
    """Это основной класс бота для знакомств"""

    def __init__(self):
        self.vk = VKClient()
        self.db = Database()
        self.current_matches = {}
        self.setup_bot()

    def setup_bot(self):
        """Здесь настройки бота"""
        try:
            groups = self.vk.group_api.groups.getById()
            self.group_id = groups[0]['id']

            self.longpoll = VkBotLongPoll(self.vk.vk_group, self.group_id)
            logger.info(f"✅ Бот инициализирован для группы ID: {self.group_id}")

        except Exception as e:
            logger.error(f"❌ Ошибка инициализации бота: {e}")
            raise

    def run(self):
        """Настройки запуска основного цикла бота"""
        logger.info("🎯 Бот запущен! Ожидаю сообщения...")

        while True:
            try:
                for event in self.longpoll.listen():
                    if event.type == VkBotEventType.MESSAGE_NEW:
                        user_id = event.object.message['from_id']
                        message_text = event.object.message['text']

                        logger.info(f"💬 Сообщение от {user_id}: {message_text}")
                        self.handle_message(user_id, message_text)

            except Exception as e:
                logger.error(f"⚠️ Ошибка в основном цикле: {e}")
                time.sleep(5)

    def handle_message(self, user_id, message):
        """Здесь обрабатываем входящие сообщения"""
        message = message.lower().strip()

        handlers = {
            'начать': self.show_main_menu,
            'start': self.show_main_menu,
            'привет': self.show_main_menu,
            'меню': self.show_main_menu,
            'найти пару': self.start_search,
            'избранное': self.show_favorites,
            'следующий': self.show_next_match,
            'в избранное': self.add_to_favorites,
            'в черный список': self.add_to_blacklist,
            'помощь': self.show_help,
            'сбросить поиск': self.reset_search
        }

        handler = handlers.get(message, self.show_unknown_command)
        handler(user_id)

    def show_main_menu(self, user_id):
        """Здесь формируем-создаем главное меню"""
        keyboard = self._create_main_keyboard()
        message = (
            "🏆 Добро пожаловать в StoPudovDАdut!\n\n"
            "Я помогу найти интересных людей для общения 💖\n\n"
            "📋 Команды:\n"
            "• Найти пару - начать поиск\n"
            "• Избранное - ваши анкеты\n"
            "• Помощь - инструкция\n"
            "• Сбросить поиск - начать заново"
        )
        self.vk.send_message(user_id, message, keyboard)

    def show_help(self, user_id):
        """Здесь описываем справку"""
        message = (
            "📖 Помощь по StoPudovDАdut:\n\n"
            "1. 🎯 'Найти пару' - начать поиск\n"
            "2. 👀 Просматривайте анкеты с фото\n"
            "3. ❤️ 'В избранное' - сохранить\n"
            "4. ➡️ 'Следующий' - продолжить\n"
            "5. 🚫 'В черный список' - исключить\n"
            "6. 💾 'Избранное' - сохраненные\n"
            "7. 🔄 'Сбросить поиск' - заново\n\n"
            "Начните с 'Найти пару'! 🚀"
        )
        self.vk.send_message(user_id, message)

    def start_search(self, user_id):
        """Создаем кнопку Начать поиск"""
        self.vk.send_message(user_id, "🔍 Анализирую ваш профиль...")

        user_info = self.vk.get_user_info(user_id)
        if not user_info:
            self.vk.send_message(user_id, "❌ Не удалось получить информацию о профиле")
            return

        user_db = self.db.get_or_create_user(user_id, user_info)
        search_params = self._get_search_params(user_info)

        if not search_params:
            self.vk.send_message(user_id,
                                 "❌ Для поиска укажите в профиле ВК:\n"
                                 "• Город\n• Дату рождения\n• Пол\n\n"
                                 "После обновления напишите 'Найти пару' снова."
                                 )
            return

        self.vk.send_message(user_id,
                             f"🎯 Ищу в городе {search_params['city']}\n"
                             f"📅 Возраст: {search_params['age_from']}-{search_params['age_to']} лет"
                             )

        matches = self.vk.search_users(
            search_params['age_from'],
            search_params['age_to'],
            search_params['sex'],
            search_params['city']
        )

        # Фильтрация черного списка
        filtered_matches = [
            match for match in matches
            if not self.db.is_blacklisted(user_db['id'], match['id'])
        ]

        if not filtered_matches:
            self.vk.send_message(user_id, "😔 Не найдено подходящих людей")
            return

        self.db.save_search_session(user_db['id'], filtered_matches)
        self.vk.send_message(user_id, f"✅ Найдено {len(filtered_matches)} человек!")
        self.show_next_match(user_id)

    def show_next_match(self, user_id):
        """Создаем кнопку Показать следующего кандидата"""
        user_db = self.db.get_or_create_user(user_id, {})
        match = self.db.get_next_search_result(user_db['id'])

        if not match:
            self.vk.send_message(user_id,
                                 "🎉 Вы просмотрели всех!\n\n"
                                 "Что дальше?\n"
                                 "• 'Сбросить поиск' - начать заново\n"
                                 "• 'Избранное' - посмотреть сохраненные\n"
                                 "• 'Помощь' - инструкция"
                                 )
            return

        photos = self.vk.get_top_photos(match['id'])
        name = f"{match['first_name']} {match['last_name']}"
        profile_url = f"https://vk.com/{match.get('domain', 'id' + str(match['id']))}"
        city = match.get('city', {}).get('title', 'Город не указан')

        message = f"💖 НАЙДЕН КАНДИДАТ!\n\n"
        message += f"👤 {name}\n"
        message += f"🏙️ {city}\n"
        message += f"🔗 {profile_url}\n\n"
        message += f"📸 {len(photos)} лучших фото"

        attachments = None
        if photos:
            attachments = ','.join([f"photo{photo['owner_id']}_{photo['id']}" for photo in photos])

        keyboard = self._create_search_keyboard()
        self.vk.send_message(user_id, message, keyboard, attachments)
        self.current_matches[user_id] = match

    def add_to_favorites(self, user_id):
        """Создаем кнопку Добавить в избранное"""
        if user_id not in self.current_matches:
            self.vk.send_message(user_id, "❌ Сначала найдите пару командой 'Найти пару'")
            return

        match = self.current_matches[user_id]
        user_db = self.db.get_or_create_user(user_id, {})

        success = self.db.add_favorite(user_db['id'], match['id'], match)

        if success:
            self.vk.send_message(user_id, "✅ Добавлено в избранное! 💖")
        else:
            self.vk.send_message(user_id, "ℹ️ Уже в избранном")

    def add_to_blacklist(self, user_id):
        """Создаем кнопку Добавить в черный список"""
        if user_id not in self.current_matches:
            self.vk.send_message(user_id, "❌ Сначала найдите пару")
            return

        match = self.current_matches[user_id]
        user_db = self.db.get_or_create_user(user_id, {})

        self.db.add_blacklist(user_db['id'], match['id'])
        self.vk.send_message(user_id, "✅ Добавлено в черный список! 🚫")
        self.show_next_match(user_id)

    def show_favorites(self, user_id):
        """Создаем кнопку Показать избранных"""
        user_db = self.db.get_or_create_user(user_id, {})
        favorites = self.db.get_favorites(user_db['id'])

        if not favorites:
            self.vk.send_message(user_id,
                                 "💔 В избранном пока никого нет.\n\n"
                                 "Найдите людей командой 'Найти пару'! 💖"
                                 )
            return

        message = f"💖 ВАШИ ИЗБРАННЫЕ ({len(favorites)}):\n\n"

        for i, fav in enumerate(favorites, 1):
            name = f"{fav['first_name']} {fav['last_name']}"
            url = f"https://vk.com/id{fav['id']}"
            city = fav.get('city', {}).get('title', 'Город не указан')
            message += f"{i}. {name}\n   📍 {city}\n   🔗 {url}\n\n"

        self.vk.send_message(user_id, message)

    def reset_search(self, user_id):
        """Создаем кнопку Сбросить поиск"""
        user_db = self.db.get_or_create_user(user_id, {})
        self.db.reset_search_session(user_db['id'])

        if user_id in self.current_matches:
            del self.current_matches[user_id]

        self.vk.send_message(user_id, "🔄 Поиск сброшен! Начните новый поиск командой 'Найти пару'")

    def _get_search_params(self, user_info):
        """Параметры поиска"""
        city = user_info.get('city', {}).get('title')
        age = self.db._calculate_age(user_info.get('bdate'))
        sex = user_info.get('sex')

        if not city or not age or not sex:
            return None

        search_sex = 1 if sex == 2 else 2

        return {
            'city': city,
            'age_from': max(Config.MIN_AGE, age - Config.AGE_DIFF),
            'age_to': min(Config.MAX_AGE, age + Config.AGE_DIFF),
            'sex': search_sex
        }

    def show_unknown_command(self, user_id):
        """Создал на всякий - Неизвестная команда"""
        self.vk.send_message(user_id,
                             "🤔 Не понял команду. Используйте кнопки меню или напишите 'Помощь'"
                             )

    def _create_main_keyboard(self):
        """Главная клавиатура"""
        buttons = [
            [self._create_button('Найти пару', 'primary'), self._create_button('Избранное', 'secondary')],
            [self._create_button('Помощь', 'secondary'), self._create_button('Сбросить поиск', 'negative')]
        ]
        return self.vk.create_keyboard(buttons)

    def _create_search_keyboard(self):
        """Клавиатура поиска"""
        buttons = [
            [self._create_button('В избранное', 'positive'), self._create_button('Следующий', 'primary')],
            [self._create_button('В черный список', 'negative'), self._create_button('Помощь', 'secondary')]
        ]
        return self.vk.create_keyboard(buttons)

    def _create_button(self, label, color='primary'):
        """Создать кнопку"""
        return {
            "action": {"type": "text", "label": label},
            "color": color
        }