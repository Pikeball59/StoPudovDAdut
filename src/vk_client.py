import vk_api
import json
import logging
from vk_api.utils import get_random_id
from config import Config

logger = logging.getLogger(__name__)


class VKClient:
    """Создаем Клиента для работы с VK API"""

    def __init__(self):
        # Токены для работы с VK API
        self.group_token = Config.VK_GROUP_TOKEN  # Токен группы для отправки сообщений
        self.user_token = Config.VK_USER_TOKEN    # Токен пользователя для поиска и получения данных
        self.api_version = Config.VK_API_VERSION  # Версия VK API

        # Инициализируем API для работы с группой (то есть отправка сообщений)
        self.vk_group = vk_api.VkApi(token=self.group_token)
        self.group_api = self.vk_group.get_api()

        # Инициализируем API для работы от имени пользователя (поиск, фото)
        self.vk_user = vk_api.VkApi(token=self.user_token)
        self.user_api = self.vk_user.get_api()

        logger.info("✅ VK API клиент инициализирован")

    def get_user_info(self, user_id):
        """Здесь получаем информацию о пользователе ВКонтакте по его ID"""
        try:
            response = self.user_api.users.get(
                user_ids=user_id,
                fields='sex,bdate,city,photo_max_orig,domain',  # Запрашиваемые поля
                lang='ru',  # Язык ответа
                v=self.api_version
            )
            return response[0] if response else None  # Возвращаем первого пользователя из ответа
        except Exception as e:
            logger.error(f"❌ Ошибка получения информации о пользователе {user_id}: {e}")
            return None

    def search_users(self, age_from, age_to, sex, city):
        """Здесь осуществляем поиск пользователей ВКонтакте по заданным критериям"""
        try:
            # Получаем ID города для поиска
            city_id = self._get_city_id(city)
            if not city_id:
                logger.warning(f"❌ Город '{city}' не найден")
                return []

            # Здесь выполняем поиск пользователей через VK API
            response = self.user_api.users.search(
                count=Config.SEARCH_COUNT,           # Количество результатов
                age_from=age_from,                   # Минимальный возраст
                age_to=age_to,                       # Максимальный возраст
                sex=sex,                             # Пол (1-женский, 2-мужской)
                city=city_id,                        # ID города
                has_photo=1,                         # Только с фотографией
                fields='photo_max_orig,domain,city,sex,bdate,can_write_private_message',  # Запрашиваемые поля
                status=1,                            # Семейное положение: не женат/не замужем
                v=self.api_version
            )

            # Тут фильтруем результаты поиска - оставляем только подходящих пользователей
            valid_users = []
            for user in response['items']:
                if (not user['is_closed'] and                    # Профиль не закрыт
                        user.get('can_write_private_message', 0) == 1 and  # Можно писать в ЛС
                        user.get('city') and                    # Указан город
                        user.get('bdate') and len(user['bdate'].split('.')) == 3):  # Полная дата рождения
                    valid_users.append(user)

            logger.info(f"✅ Найдено {len(valid_users)} пользователей в городе {city}")
            return valid_users

        except Exception as e:
            logger.error(f"❌ Ошибка поиска пользователей: {e}")
            return []

    def _get_city_id(self, city_name):
        """Здесь получаем ID города ВКонтакте по его названию"""
        try:
            # Пробуем разные варианты написания города
            city_variants = [city_name, city_name.title(), city_name.lower()]

            for variant in city_variants:
                response = self.user_api.database.getCities(
                    country_id=1,  # Россия
                    q=variant,     # Название города для поиска
                    count=1,       # Только первый результат
                    v=self.api_version
                )
                if response['items']:
                    return response['items'][0]['id']  # Возвращаем ID найденного города

            # Если город не найден, пробуем найти в списке основных городов
            return self._get_major_city_id(city_name)

        except Exception as e:
            logger.error(f"❌ Ошибка получения ID города '{city_name}': {e}")
            return None

    """ здесь создаем словарь с разными названиями одних и тех же городов (Можно расширить список) """
    def _get_major_city_id(self, city_name):
        """Получить ID города из предустановленного списка основных городов России"""
        major_cities = {
            'москва': 1, 'moscow': 1,
            'санкт-петербург': 2, 'спб': 2, 'питер': 2,
            'новосибирск': 99, 'екатеринбург': 126,
            'нижний новгород': 123, 'казань': 149,
            'челябинск': 158, 'омск': 140,
            'самара': 151, 'ростов-на-дону': 152,
            'уфа': 172, 'красноярск': 114,
            'пермь': 145, 'воронеж': 95
        }

        city_lower = city_name.lower().strip()
        return major_cities.get(city_lower)  # Возвращаем ID города или None если не найден

    def get_top_photos(self, user_id):
        """Здесь получаем 3 самых популярных фотографии пользователя (по количеству лайков)"""
        try:
            photos = self.user_api.photos.get(
                owner_id=user_id,     # ID пользователя
                album_id='profile',   # Альбом профиля
                extended=1,           # Расширенная информация (лайки)
                count=100,            # Максимальное количество фото
                v=self.api_version
            )

            # Сортируем фотографии по количеству лайков (по убыванию)
            sorted_photos = sorted(
                photos['items'],
                key=lambda x: x['likes']['count'],
                reverse=True
            )

            # Возвращаем топ-3 фотографии с минимальной информацией
            return [{
                'id': photo['id'],           # ID фотографии
                'owner_id': photo['owner_id']  # ID владельца фотографии
            } for photo in sorted_photos[:3]]

        except Exception as e:
            logger.error(f"❌ Ошибка получения фотографий пользователя {user_id}: {e}")
            return []

    def send_message(self, user_id, message, keyboard=None, attachments=None):
        """Создам логику для возможности отправить сообщение пользователю через группу ВКонтакте"""
        try:
            params = {
                'user_id': user_id,           # ID получателя
                'message': message,           # Текст сообщения
                'random_id': get_random_id(), # Уникальный ID сообщения
                'v': self.api_version
            }

            if keyboard:
                params['keyboard'] = keyboard  # Клавиатура с кнопками
            if attachments:
                params['attachment'] = attachments  # Вложения (фотографии)

            self.group_api.messages.send(**params)
            logger.info(f"✅ Сообщение отправлено пользователю {user_id}")

        except Exception as e:
            logger.error(f"❌ Ошибка отправки сообщения пользователю {user_id}: {e}")

    def create_keyboard(self, buttons):
        """Создаем клавиатуру для сообщений ВКонтакте"""
        keyboard = {
            "one_time": False,    # Клавиатура не скрывается после нажатия
            "buttons": buttons,   # Массив кнопок
            "inline": False       # Обычная клавиатура (не inline)
        }
        return json.dumps(keyboard, ensure_ascii=False)  # Преобразуем в JSON строку